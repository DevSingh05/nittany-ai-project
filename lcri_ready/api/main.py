"""FastAPI app for LCRI-Ready.

Privacy: inventories are processed in memory for the length of one request. Nothing is written to disk
or stored between requests, and request bodies are never logged. Query strings are cut from the access log
(api/privacy_log.py). GET /api/lcri/data-practices lists what the backend does, with the file that proves each fact.

Endpoints
    GET  /api/lcri/health
    GET  /api/lcri/sample?n=200&seed=7      synthetic Inventory 
    GET  /api/lcri/template.csv             CSV template with the documented columns
    POST /api/lcri/inventory/validate       body: raw CSV (Content-Type text/csv) OR Inventory JSON.
                                            Returns {ok, inventory, summary, problems[]}. Bad rows are
                                            reported in `problems`, valid rows are kept.
    POST /api/lcri/risk                     body: Inventory JSON -> {scores[]}
    POST /api/lcri/compliance               body: {inventory, as_of?} or Inventory JSON -> {report}
    POST /api/lcri/export/risk.csv          body: Inventory JSON -> CSV ranking
    POST /api/lcri/export/findings.csv      body: {inventory, as_of?} -> CSV checklist
    POST /api/lcri/whatif                   body: {line, context?} -> {score, sweep, basis, ...}
    GET  /api/lcri/rules                    the loaded rule table (ids, titles, citations, dates, notes)
    GET  /api/lcri/pa/violations?days=365   PA lead and copper violations by county (EPA Envirofacts)
    GET  /api/lcri/pa/counties              PA county outlines as GeoJSON (US Census TIGERweb)
    GET  /api/lcri/pa/headline?days=365     headline figures: computed live or published, each with its source
    GET  /api/lcri/evaluation               risk model against recorded Norfolk materials (computed once, cached)
    GET  /api/lcri/fairness                 unknown share and top tier share by north-south and west-east band (cached)
    GET  /api/lcri/lookup?dataset=norfolk&q=125+West+Belvedere&lang=en   service line records by street address (not cached, not logged)
    POST /api/lcri/letter                   body: {address, utility_name?, requester_role, lang} -> {subject, body, cites}
    GET  /api/lcri/data-practices           verified facts about storage, logging, caching, hosts, cookies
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
from pydantic import BaseModel, Field, ValidationError

from ..schemas import Inventory, Material, Provenance, ServiceLine, WaterSystem
from ..data import datasets as real_datasets
from ..data import systems as real_systems
from ..data import headline as real_headline
from ..data import pa_counties, pa_violations
from ..data.http import SourceUnreachable
from . import adapters, csv_io, lookup, practices, privacy_log
from ..engine import rules as engine_rules
from .. import settings

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(title="LCRI-Ready", description=__doc__)
privacy_log.install()
app.include_router(lookup.router)


@app.exception_handler(adapters.AdapterError)
async def _adapter_error(_: Request, exc: adapters.AdapterError) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status_code=exc.status)


async def _read_body(request: Request) -> bytes:
    limit = settings.max_upload_bytes()
    too_big = HTTPException(413, f"Upload too large. The limit is {limit // (1024 * 1024)} MB.")
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise too_big
    chunks, size = [], 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > limit:
            raise too_big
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
        return settings.default_as_of()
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


def _banner(inv: Inventory) -> dict[str, Any]:
    return {"provenance": inv.system.provenance.value,
            "show_synthetic_banner": inv.system.provenance == Provenance.SYNTHETIC}


@app.get("/api/lcri/health")
def health() -> dict:
    return {"ok": True, "stores_data": False}


@app.get("/api/lcri/sample")
def sample(n: int = 200, seed: int = 7) -> dict:
    lo, hi = settings.sample_limits()
    if not lo <= n <= hi:
        raise HTTPException(422, f"n must be between {lo} and {hi}.")
    inv = adapters.get_sample(n, seed)
    return {"inventory": inv.model_dump(mode="json"), "provenance_detail": provenance_detail(inv), **_banner(inv)}


def model_basis(inv: Inventory) -> dict[str, str]:
    """Which model scores this inventory, in words. The Norfolk model is used only for the Norfolk public record."""
    from ..model import real_train
    if real_train.applies(inv):
        return {"model": "norfolk_real_labels", "model_basis": real_train.BASIS}
    return {"model": "synthetic", "model_basis": "Model trained on SYNTHETIC data only. Treat as untested on this system."}


def provenance_detail(inv: Inventory) -> dict[str, Any]:
    """Say plainly which parts of an inventory are real and which are not."""
    p = inv.system.provenance
    if p == Provenance.PUBLIC_RECORD:
        from ..model import real_train
        if real_train.applies(inv):
            return {"overall": "public_record",
                    "system_name_county_population": "real, from EPA Envirofacts SDWIS (public record)",
                    "line_materials_and_install_years": "real, from the published dataset named in each line's `source`",
                    "risk_scores": real_train.BASIS + " Evaluated on held-out Norfolk streets only (see /api/lcri/evaluation).",
                    "synthetic_fields": []}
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
        "provenance_detail": provenance_detail(inv),
        **_banner(inv),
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
    report = adapters.run_evaluate(inv, as_of or settings.default_as_of())
    shown = inv.model_copy(update={"lines": inv.lines[:limit]})
    return {**loaded, "inventory": shown.model_dump(mode="json"), "inventory_truncated": len(inv.lines) > limit,
            "total_lines": len(inv.lines), "summary": summarize(inv),
            "report": report.model_dump(mode="json"), "provenance_detail": provenance_detail(inv),
            **_banner(inv)}


@app.post("/api/lcri/risk")
async def risk(request: Request) -> dict:
    inv = _inventory_from_json(_json(await _read_body(request)))
    scores = adapters.run_score(inv)
    return {"scores": [s.model_dump(mode="json") for s in scores], **model_basis(inv), **_banner(inv)}


@app.post("/api/lcri/compliance")
async def compliance(request: Request) -> dict:
    data = _json(await _read_body(request))
    inv = _inventory_from_json(data)
    report = adapters.run_evaluate(inv, _as_of(data))
    return {"report": report.model_dump(mode="json"), **_banner(inv)}


@app.post("/api/lcri/export/risk.csv")
async def export_risk(request: Request) -> Response:
    inv = _inventory_from_json(_json(await _read_body(request)))
    scores = adapters.run_score(inv)
    return PlainTextResponse(csv_io.risk_to_csv(scores, inv), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="inspection_priority.csv"'})


@app.post("/api/lcri/export/findings.csv")
async def export_findings(request: Request) -> Response:
    data = _json(await _read_body(request))
    inv = _inventory_from_json(data)
    report = adapters.run_evaluate(inv, _as_of(data))
    return PlainTextResponse(csv_io.findings_to_csv(report), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="compliance_checklist.csv"'})


class WhatIfContext(BaseModel):
    street: str | None = None  # street name as in the data, for example "Maple St". Used when the line has no address
    street_rate: float | None = Field(default=None, ge=0, le=1)  # lead rate among verified lines on the street
    street_n: int | None = Field(default=None, ge=0, le=100000)  # how many verified lines that rate rests on


@app.post("/api/lcri/whatif")
async def whatif(request: Request) -> dict:
    """Score one hypothetical line with the real model and sweep each model input. Nothing is stored."""
    data = _json(await _read_body(request))
    if not isinstance(data, dict):
        raise HTTPException(422, "Send an object like {\"line\": {...}, \"context\": {...}}.")
    raw = dict(data.get("line") or {})
    try:
        ctx = WhatIfContext.model_validate(data.get("context") or {})
    except ValidationError as e:
        raise HTTPException(422, "context is not valid: " + "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors()[:5])) from None
    raw.setdefault("line_id", "whatif")
    raw.setdefault("address", f"1 {ctx.street}" if ctx.street else "1 Hypothetical St")
    try:
        line = ServiceLine.model_validate(raw)
    except ValidationError as e:
        raise HTTPException(422, "line is not valid: " + "; ".join(
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in e.errors()[:5])) from None
    for col in ("install_year", "year_built"):
        y = getattr(line, col)
        if y is not None and not 1700 <= y <= 2100:
            raise HTTPException(422, f"{col} must be between 1700 and 2100.")
    return adapters.run_whatif(line, ctx.street_rate, ctx.street_n)


@app.get("/api/lcri/rules")
def rules() -> dict:
    """The loaded rule table, so a UI never hardcodes rule text. Verified rules were read from a primary source."""
    return engine_rules.rule_table()


@app.get("/api/lcri/evaluation")
def evaluation(refresh: bool = False):
    """Evaluation on real recorded Norfolk materials (model/realeval.py and model/real_train.py).

    Results are cached in memory and on disk with the cache TTL. If a background computation is running and no fresh
    result exists, this answers 202 with a status field instead of holding the request for a minute or two.
    """
    from ..model import realeval
    if not refresh:
        got = realeval.peek()
        if got is not None:
            return {**got, "evaluation_status": "ready"}
        st = realeval.status()
        if st["status"] == "computing":
            return JSONResponse(status_code=202, content={"evaluation_status": "computing", "started_at": st["started_at"],
                                                          "note": "Computing on recorded Norfolk data. Ask again shortly."})
    return {**_upstream(lambda: realeval.cached(refresh)), "evaluation_status": "ready"}


@app.on_event("startup")
def _warm_evaluation() -> None:
    """Opt in with LCRI_EVAL_WARMUP=1. Starts the evaluation in a background thread so the first request is not slow."""
    import os
    if os.environ.get("LCRI_EVAL_WARMUP") == "1":
        from ..model import realeval
        realeval.start_background()


@app.get("/api/lcri/fairness")
def fairness(refresh: bool = False) -> dict:
    """Area fairness check on the real Norfolk inventory (model/fairness.py). Computed once, then cached in memory.
    It says plainly that demographic fairness could not be tested. The first call can take about half a minute."""
    from ..model import fairness as fair
    return _upstream(lambda: fair.cached(refresh))


def _upstream(call):
    try:
        return call()
    except SourceUnreachable as e:
        raise HTTPException(502, f"Source unreachable. Nothing was substituted. {e}") from None


@app.get("/api/lcri/pa/violations")
def pa_violations_route(days: int = Query(365, ge=1, le=pa_violations.MAX_DAYS)) -> dict:
    """Lead and Copper Rule violations in the last `days` days for Pennsylvania systems, by county and by item."""
    return _upstream(lambda: pa_violations.build(days, settings.default_as_of()))


@app.get("/api/lcri/pa/counties")
def pa_counties_route() -> dict:
    return _upstream(pa_counties.load)


@app.get("/api/lcri/pa/headline")
def pa_headline(days: int = Query(365, ge=1, le=pa_violations.MAX_DAYS)) -> dict:
    """Home page figures. A figure that cannot be fetched is omitted and listed in `unavailable`."""
    return real_headline.build(days, settings.default_as_of())


@app.get("/api/lcri/data-practices")
def data_practices() -> dict:
    return practices.facts()


# Static UI last so /api routes win.
if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
