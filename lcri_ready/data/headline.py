"""Headline figures for the home page. Every number is computed from a live fetch or read from a published source.

computed_live  Pennsylvania Lead and Copper Rule violation figures (EPA Envirofacts) and the Norfolk unknown share
               (Norfolk open data, one aggregate query, classified with the same worst-of-two-sides rule as the engine).
published      data/published_figures.json. Each entry records the document, page and exact definition it was read from.
A figure that cannot be fetched is left out and listed in `unavailable` with the reason. Nothing is estimated.
"""
from __future__ import annotations

import json
import urllib.parse
from datetime import date
from pathlib import Path
from typing import Any

from ..engine import classify_line
from ..schemas import Material, ServiceLine
from . import datasets, http, pa_violations, systems

PUBLISHED = Path(__file__).resolve().parent / "published_figures.json"
NORFOLK_ID = "norfolk-va-lcri-inventory"
VIOLATION_CAVEAT = pa_violations.CAVEAT


def published() -> list[dict[str, Any]]:
    out = []
    for f in json.loads(PUBLISHED.read_text(encoding="utf-8"))["figures"]:
        out.append({**f, "kind": "published"})
    return out


def pa_live(report: dict[str, Any], today: date, days: int) -> list[dict[str, Any]]:
    t = report["totals"]
    base = {"source": report["source"], "source_url": report["source_url"], "as_of": today.isoformat(),
            "kind": "computed_live", "caveat": VIOLATION_CAVEAT}
    win = f"in the last {days} days"
    return [
        {"id": "pa_lcr_population_served", "value": t["population_served"],
         "unit": "people served by those systems",
         "label": f"People served by Pennsylvania water systems with a lead and copper violation {win}", **base,
         "caveat": VIOLATION_CAVEAT + " Each system is counted once, at its full population served."},
        {"id": "pa_lcr_systems", "value": t["systems"], "unit": "water systems",
         "label": f"Pennsylvania water systems with a lead and copper violation {win}", **base},
        {"id": "pa_lcr_health_based_systems", "value": t["health_based_systems"], "unit": "water systems",
         "label": f"Of those, systems with a violation flagged health based by EPA {win}", **base},
    ]


def norfolk_unknown_share(today: date) -> dict[str, Any]:
    ds = datasets.get_dataset(NORFOLK_ID)
    q = urllib.parse.urlencode({"$select": "utilmaterial,custmaterial,count(*) as n",
                                "$group": "utilmaterial,custmaterial"})
    url = ds["api_url"] + "?" + q
    body, fetched, _ = http.fetch_text(url)
    try:
        groups = json.loads(body)
        mats = {k: Material(v) for k, v in ds["material_map"].items()}
        total = unknown = 0
        for g in groups:
            n = int(g["n"])
            line = ServiceLine(line_id="x", address="x", utility_side=mats[g["utilmaterial"]],
                               customer_side=mats[g["custmaterial"]])
            total += n
            unknown += n if classify_line(line) == Material.UNKNOWN else 0
    except (ValueError, KeyError, TypeError):
        raise http.SourceUnreachable("The Norfolk aggregate query returned an unexpected shape.") from None
    if not total:
        raise http.SourceUnreachable("The Norfolk aggregate query returned no lines.")
    return {"id": "norfolk_unknown_share", "value": round(100 * unknown / total, 1), "unit": "percent of lines",
            "label": f"{unknown:,} of {total:,} service lines in Norfolk, Virginia are still classed unknown",
            "source": ds["title"] + " (" + ds["publisher"] + "), as loaded on " + systems.iso(fetched)[:10],
            "source_url": ds["portal_url"], "as_of": today.isoformat(), "kind": "computed_live",
            "caveat": "Norfolk is in Virginia, not Pennsylvania, and is the only per-line public inventory we could "
                      "verify. A line is unknown when a side is unknown and neither side is lead or galvanized "
                      "requiring replacement. Many Norfolk lines are classed by a predictive model, not by inspection.",
            "unknown_lines": unknown, "total_lines": total}


def build(days: int, today: date) -> dict[str, Any]:
    figures: list[dict[str, Any]] = []
    unavailable: list[dict[str, str]] = []
    try:
        figures += pa_live(pa_violations.build(days, today), today, days)
    except http.SourceUnreachable as e:
        unavailable.append({"id": "pa_lcr_*", "reason": f"EPA Envirofacts could not be read. {e}"})
    try:
        figures.append(norfolk_unknown_share(today))
    except http.SourceUnreachable as e:
        unavailable.append({"id": "norfolk_unknown_share", "reason": f"Norfolk open data could not be read. {e}"})
    figures += published()
    return {"figures": figures, "unavailable": unavailable, "days": days}
