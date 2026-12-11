"""Registry of real public service line datasets (data/datasets.json) and the loader that maps one to an Inventory."""
from __future__ import annotations

import json
import urllib.parse
from pathlib import Path
from typing import Any

from ..schemas import Inventory, Provenance, WaterSystem
from . import http, systems
from .loaders.socrata import map_rows

REGISTRY = Path(__file__).resolve().parent / "datasets.json"
MAX_DOWNLOAD_ROWS = 500_000


def _registry() -> list[dict[str, Any]]:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))["datasets"]


def get_dataset(dataset_id: str) -> dict[str, Any]:
    """Look up by id or by a short alias such as "norfolk". Raises KeyError."""
    for d in _registry():
        if d["id"] == dataset_id or dataset_id in d.get("aliases", []):
            return d
    raise KeyError(dataset_id)


def _row_count(ds: dict[str, Any]) -> tuple[int, float]:
    url = ds["api_url"] + "?" + urllib.parse.urlencode({"$select": "count(*)"})
    body, fetched, _ = http.fetch_text(url)
    try:
        return int(json.loads(body)[0]["count"]), fetched
    except (ValueError, KeyError, IndexError, TypeError):
        raise http.SourceUnreachable(f"{url} did not return a row count.") from None


def describe(ds: dict[str, Any]) -> dict[str, Any]:
    """Public description. row_count is live from the source, or null with row_count_error if unreachable."""
    out = {k: ds[k] for k in ("id", "title", "publisher", "state", "pws_id", "license", "note", "verified_live")}
    out.update({"source_url": ds["portal_url"], "api_url": ds["api_url"], "provenance": Provenance.PUBLIC_RECORD.value,
                "column_mapping": ds["mapping"], "unmapped_columns": ds["unmapped_columns"]})
    try:
        count, fetched = _row_count(ds)
        out.update({"row_count": count, "row_count_fetched_at": systems.iso(fetched)})
    except http.SourceUnreachable as e:
        out.update({"row_count": None, "row_count_error": str(e)})
    return out


def list_datasets() -> list[dict[str, Any]]:
    return [describe(d) for d in _registry()]


def download_rows(ds: dict[str, Any]) -> tuple[list[dict[str, Any]], int, float, bool]:
    """Return (rows, source_row_count, fetched_at, from_cache). Raises SourceUnreachable on any failure."""
    count, _ = _row_count(ds)
    if count > MAX_DOWNLOAD_ROWS:
        raise http.SourceUnreachable(f"Source has {count} rows, above the {MAX_DOWNLOAD_ROWS} row download cap.")
    q = urllib.parse.urlencode({"$select": ",".join(ds["select"]), "$order": ds["mapping"]["line_id"],
                                "$limit": str(max(count, 1))})
    body, fetched, cached = http.fetch_text(ds["api_url"] + "?" + q)
    try:
        rows = json.loads(body)
    except json.JSONDecodeError:
        raise http.SourceUnreachable("The dataset response was not valid JSON.") from None
    if not isinstance(rows, list):
        raise http.SourceUnreachable(f"The dataset service returned an error: {str(rows)[:200]}")
    return rows, count, fetched, cached


def load_dataset(dataset_id: str, rows: list[dict[str, Any]] | None = None, source_count: int | None = None,
                 fetched_at: float | None = None, from_cache: bool = False) -> dict[str, Any]:
    """Download (cached), map to an Inventory with provenance=public_record, and report unmapped rows.

    The water system name, county and population come from EPA Envirofacts for the dataset's PWSID.
    If Envirofacts is unreachable the load fails. Nothing is substituted.
    """
    ds = get_dataset(dataset_id)
    if rows is None:
        rows, source_count, fetched_at, from_cache = download_rows(ds)
    sys_info = systems.get_system(ds["pws_id"], ds.get("system_name_hint"))
    lines, unmapped, stats = map_rows(rows, ds)
    inv = Inventory(
        system=WaterSystem(pws_id=sys_info["pws_id"], name=sys_info["name"], county=sys_info["county"],
                           population_served=sys_info["population_served"] or 0,
                           provenance=Provenance.PUBLIC_RECORD),
        lines=lines)
    return {
        "inventory": inv,
        "dataset": describe_light(ds),
        "rows_downloaded": len(rows),
        "source_row_count": source_count,
        "rows_mapped": len(lines),
        "rows_unmapped": len(unmapped),
        "unmapped": unmapped[:100],
        "unmapped_truncated": len(unmapped) > 100,
        "determined_by": stats,
        "fetched_at": systems.iso(fetched_at) if fetched_at else None,
        "from_cache": from_cache,
        "system_info": sys_info,
    }


def describe_light(ds: dict[str, Any]) -> dict[str, Any]:
    """Description without the live row count call, for use inside a load response."""
    return {"id": ds["id"], "title": ds["title"], "publisher": ds["publisher"], "source_url": ds["portal_url"],
            "api_url": ds["api_url"], "license": ds["license"], "provenance": Provenance.PUBLIC_RECORD.value}
