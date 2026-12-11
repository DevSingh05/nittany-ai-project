"""FastAPI app for LCRI-Ready.

Privacy: inventories are processed in memory for the length of one request. Nothing is written to disk,
stored between requests, or logged (request bodies are never logged). The browser keeps the data on the page.

Endpoints
    GET  /api/lcri/health
    GET  /api/lcri/sample?n=200&seed=7      synthetic Inventory (+ "stub": true if the generator is a demo stub)
    GET  /api/lcri/template.csv             CSV template with the documented columns
    POST /api/lcri/inventory/validate       body: raw CSV (Content-Type text/csv) OR Inventory JSON.
                                            Returns {ok, inventory, summary, problems[], stub:false}. Bad rows are
                                            reported in `problems`, valid rows are kept.
    POST /api/lcri/risk                     body: Inventory JSON -> {scores[], stub}
    POST /api/lcri/compliance               body: {inventory, as_of?} or Inventory JSON -> {report, stub}
    POST /api/lcri/export/risk.csv          body: Inventory JSON -> CSV ranking
    POST /api/lcri/export/findings.csv      body: {inventory, as_of?} -> CSV checklist
Static UI is served from lcri_ready/web/ at /.

CSV metadata for uploads can be given as query parameters: pws_id, name, county, population_served.
Uploads are marked provenance=system_supplied.
"""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from ..schemas import Inventory, Material, Provenance, WaterSystem
from ..data import datasets as real_datasets
from ..data import systems as real_systems
from ..data.http import SourceUnreachable
from . import adapters, csv_io

MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB, roughly 20,000 lines
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="LCRI-Ready", description=__doc__)


async def _read_body(request: Request) -> bytes:
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Upload too large. The limit is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_UPLOAD_BYTES:
            raise HTTPException(413, f"Upload too large. The limit is {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.")
        chunks.append(chunk)
    return b"".join(chunks)


def _json(body: bytes) -> Any:
    try:
        return json.loads(body.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise HTTPException(400, "The request body is not valid JSON.") from None


def _inventory_from_json(data: Any) -> Inventory:
    if isinstance(data, dict) and "inventory" in data:
        data = data["inventory"]
    try:
        return Inventory.model_validate(data)
    except ValidationError as e:
        raise HTTPException(422, "Inventory JSON is not valid: " + "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors()[:5])) from None


def _as_of(data: Any) -> date:
    raw = data.get("as_of") if isinstance(data, dict) else None
    if not raw:
        return date.today()
    try:
        return date.fromisoformat(str(raw))
    except ValueError:
        raise HTTPException(422, "as_of must be a date like 2026-12-11.") from None


def summarize(inv: Inventory) -> dict[str, Any]:
    counts = {"lead": 0, "grr": 0, "non_lead": 0, "unknown": 0, "total": len(inv.lines)}
    for ln in inv.lines:
        sides = {ln.utility_side, ln.customer_side}
        if Material.LEAD in sides:
            counts["lead"] += 1
        elif Material.GRR in sides:
            counts["grr"] += 1
        elif Material.UNKNOWN in sides:
            counts["unknown"] += 1
        else:
            counts["non_lead"] += 1
    pct = round(100 * counts["unknown"] / counts["total"], 1) if counts["total"] else 0.0
    return {"counts": counts, "percent_unknown": pct}


def _banner(inv: Inventory, stub: bool) -> dict[str, Any]:
    return {"provenance": inv.system.provenance.value, "stub": stub,
            "show_synthetic_banner": stub or inv.system.provenance == Provenance.SYNTHETIC}


@app.get("/api/lcri/health")
def health() -> dict:
    return {"ok": True, "stores_data": False}


@app.get("/api/lcri/sample")
def sample(n: int = Query(200, ge=10, le=2000), seed: int = 7) -> dict:
    inv, stub = adapters.get_sample(n, seed)
    return {"inventory": inv.model_dump(mode="json"), "stub": stub, "provenance_detail": provenance_detail(inv),
            **_banner(inv, stub)}


def provenance_detail(inv: Inventory) -> dict[str, Any]:
    """Say plainly which parts of an inventory are real and which are not."""
    p = inv.system.provenance
    if p == Provenance.PUBLIC_RECORD:
        return {"overall": "public_record",
                "system_name_county_population": "real, from EPA Envirofacts SDWIS (public record)",
                "line_materials_and_install_years": "real, from the published dataset named in each line's `source`",
                "risk_scores": "model trained on synthetic data only, not on this system. Treat as untested",
                "synthetic_fields": []}
    if p == Provenance.SYSTEM_SUPPLIED:
        return {"overall": "system_supplied", "system_name_county_population": "as typed by the uploader",
                "line_materials_and_install_years": "as uploaded, not independently checked",
                "risk_scores": "model trained on synthetic data only. Treat as untested",
                "synthetic_fields": []}
    return {"overall": "synthetic", "system_name_county_population": "synthetic, not a real system",
            "line_materials_and_install_years": "synthetic, generated with a known answer",
            "risk_scores": "model trained on synthetic data only",
            "synthetic_fields": ["system", "lines", "scores"]}


@app.get("/api/lcri/template.csv")
def template() -> Response:
    return PlainTextResponse(csv_io.template_csv(), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="lcri_inventory_template.csv"'})


@app.post("/api/lcri/inventory/validate")
async def validate(
    request: Request,
    pws_id: str = "UPLOAD",
    name: str = "Uploaded water system",
    county: str | None = None,
    population_served: int = Query(0, ge=0),
) -> JSONResponse:
    """Validate a CSV or Inventory JSON. Never raises on bad rows; returns them in `problems`."""
    body = await _read_body(request)
    ctype = request.headers.get("content-type", "").lower()
    if "json" in ctype:
        inv = _inventory_from_json(_json(body))
        problems: list[dict] = []
    else:
        text = body.decode("utf-8-sig", errors="replace")
        lines, problems = csv_io.parse_csv(text)
        inv = Inventory(
            system=WaterSystem(pws_id=pws_id, name=name, county=county, population_served=population_served,
                               provenance=Provenance.SYSTEM_SUPPLIED),
            lines=lines)
    return JSONResponse({
        "ok": not problems and bool(inv.lines),
        "inventory": inv.model_dump(mode="json"),
        "summary": summarize(inv),
        "problems": problems,
        "rows_read": len(inv.lines),
        "rows_rejected": len(problems),
        "stub": False,
        "provenance_detail": provenance_detail(inv),
        **_banner(inv, False),
    })


@app.get("/api/lcri/systems")
def systems(q: str = Query(..., min_length=3), state: str = "PA") -> dict:
    """Search real public water systems (EPA Envirofacts SDWIS)."""
    try:
        found = real_systems.search_systems(q, state)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    except SourceUnreachable as e:
        raise HTTPException(502, f"Source unreachable. EPA Envirofacts could not be read, so no systems are shown. {e}") from None
    return {"query": q, "state": state.upper(), "count": len(found), "systems": found,
            "source": "EPA Envirofacts SDWIS", "source_url": real_systems.DOCS_URL,
            "fetched_at": found[0]["fetched_at"] if found else None,
            "note": "At most 25 active systems. Real public records, not synthetic."}


@app.get("/api/lcri/datasets")
def list_datasets() -> dict:
    return {"datasets": real_datasets.list_datasets()}


@app.post("/api/lcri/datasets/{dataset_id}/load")
def load_dataset(dataset_id: str, as_of: date | None = None, limit: int = Query(2000, ge=0, le=20000)) -> dict:
    """Download (cached) a real public dataset, map it, and run the engine on ALL its lines.

    `inventory` holds only the first `limit` lines (the full set can be 70,000+). The report uses every line.
    """
    try:
        loaded = real_datasets.load_dataset(dataset_id)
    except KeyError:
        raise HTTPException(404, f"Unknown dataset {dataset_id!r}.") from None
    except SourceUnreachable as e:
        raise HTTPException(502, f"Source unreachable. The dataset could not be loaded and nothing was substituted. {e}") from None
    inv: Inventory = loaded.pop("inventory")
    report, stub = adapters.run_evaluate(inv, as_of or date.today())
    shown = inv.model_copy(update={"lines": inv.lines[:limit]})
    return {**loaded, "inventory": shown.model_dump(mode="json"), "inventory_truncated": len(inv.lines) > limit,
            "total_lines": len(inv.lines), "summary": summarize(inv),
            "report": report.model_dump(mode="json"), "stub": stub, "provenance_detail": provenance_detail(inv),
            **_banner(inv, stub)}


@app.post("/api/lcri/risk")
async def risk(request: Request) -> dict:
    inv = _inventory_from_json(_json(await _read_body(request)))
    scores, stub = adapters.run_score(inv)
    return {"scores": [s.model_dump(mode="json") for s in scores], "stub": stub, **_banner(inv, stub)}


@app.post("/api/lcri/compliance")
async def compliance(request: Request) -> dict:
    data = _json(await _read_body(request))
    inv = _inventory_from_json(data)
    report, stub = adapters.run_evaluate(inv, _as_of(data))
    return {"report": report.model_dump(mode="json"), "stub": stub, **_banner(inv, stub)}


@app.post("/api/lcri/export/risk.csv")
async def export_risk(request: Request) -> Response:
    inv = _inventory_from_json(_json(await _read_body(request)))
    scores, _ = adapters.run_score(inv)
    return PlainTextResponse(csv_io.risk_to_csv(scores, inv), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="inspection_priority.csv"'})


@app.post("/api/lcri/export/findings.csv")
async def export_findings(request: Request) -> Response:
    data = _json(await _read_body(request))
    inv = _inventory_from_json(data)
    report, _ = adapters.run_evaluate(inv, _as_of(data))
    return PlainTextResponse(csv_io.findings_to_csv(report), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="compliance_checklist.csv"'})


# Static UI last so /api routes win.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
