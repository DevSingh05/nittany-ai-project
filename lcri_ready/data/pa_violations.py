"""Pennsylvania Lead and Copper Rule violations from EPA Envirofacts SDWIS, grouped by county.

Tables read, all through the cached http layer (data/http.py):
  VIOLATION         pwsid beginning PA, contaminant_code 5000 (Lead and Copper Rule), compl_per_begin_date in the window.
                    Date filter syntax checked live: COMPL_PER_BEGIN_DATE/>/YYYY-MM-DD.
  REF_CODE_VALUE    plain labels. VALUE_TYPE VIOLATION_CODE gives for example 66 = Lead Consumer Notice and
                    52 = Follow-up Or Routine LCR Tap M/R. VALUE_TYPE COMPLIANCE_STATUS_CODE gives Open and so on.
  WATER_SYSTEM and GEOGRAPHIC_AREA   system name and county, through data/systems.py.

A violation is a reported monitoring or compliance record. It is not a measurement of water in any home.
"""
from __future__ import annotations

import json
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from typing import Any

from . import http, systems

BASE = systems.BASE
CONTAMINANT_LCR = "5000"
PAGE = 500
MAX_PAGES = 40
MAX_DAYS = 1825
NO_COUNTY = "County not reported"
SOURCE = "EPA Envirofacts SDWIS (VIOLATION, REF_CODE_VALUE, WATER_SYSTEM, GEOGRAPHIC_AREA)"
CAVEAT = (
    "These are violations reported to EPA: monitoring, reporting and compliance records for lead and copper. "
    "They are not measurements of the water in any home, and they are not a count of illness or deaths. "
    "A system's population is the whole population it serves, not the people affected by a violation."
)


def violation_url(start: date, first: int, last: int) -> str:
    after = (start - timedelta(days=1)).isoformat()  # the service filter is strictly greater than
    return "/".join([BASE, "VIOLATION", "PWSID", "BEGINNING", "PA", "CONTAMINANT_CODE", CONTAMINANT_LCR,
                     "COMPL_PER_BEGIN_DATE", urllib.parse.quote(">", safe=""), after, "rows", f"{first}:{last}", "JSON"])


def _json_list(url: str) -> tuple[list[dict[str, Any]], float]:
    body, fetched, _ = http.fetch_text(url)
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise http.SourceUnreachable(f"{url} did not return JSON.") from None
    if not isinstance(data, list):
        raise http.SourceUnreachable(f"{url} returned an error: {str(data)[:200]}")
    return data, fetched


def fetch_violations(start: date) -> tuple[list[dict[str, Any]], float]:
    rows: dict[str, dict[str, Any]] = {}
    fetched = 0.0
    for page in range(MAX_PAGES):
        batch, fetched_p = _json_list(violation_url(start, page * PAGE, page * PAGE + PAGE - 1))
        fetched = fetched_p if page == 0 else fetched
        for r in batch:
            rows[str(r.get("violation_id"))] = r
        if len(batch) < PAGE:
            return list(rows.values()), fetched
    raise http.SourceUnreachable(f"More than {MAX_PAGES * PAGE} violations in the window. Narrow the window.")


def ref_labels(value_type: str) -> dict[str, str]:
    url = "/".join([BASE, "REF_CODE_VALUE", "VALUE_TYPE", value_type, "rows", "0:999", "JSON"])
    rows, _ = _json_list(url)
    return {str(r["value_code"]): r["value_description"] for r in rows if r.get("value_code") is not None}


def _system(pwsid: str) -> dict[str, Any] | None:
    try:
        return systems.get_system(pwsid)
    except (http.SourceUnreachable, KeyError, ValueError):
        return None


def build(days: int, today: date) -> dict[str, Any]:
    if not 1 <= days <= MAX_DAYS:
        raise ValueError(f"days must be between 1 and {MAX_DAYS}.")
    start = today - timedelta(days=days)
    raw, fetched = fetch_violations(start)
    raw = [r for r in raw if (r.get("compl_per_begin_date") or "")[:10] >= start.isoformat()]
    codes, statuses = ref_labels("VIOLATION_CODE"), ref_labels("COMPLIANCE_STATUS_CODE")
    pwsids = sorted({r["pwsid"] for r in raw})
    with ThreadPoolExecutor(max_workers=8) as ex:
        info = dict(zip(pwsids, ex.map(_system, pwsids)))

    items = []
    for r in raw:
        s = info.get(r["pwsid"]) or {}
        code = str(r.get("violation_code"))
        items.append({
            "pwsid": r["pwsid"], "name": s.get("name"), "county": s.get("county"),
            "population_served": r.get("population_served_count"),
            "violation_code": code, "violation_label": codes.get(code, f"Code {code} (no label in the source table)"),
            "violation_category": r.get("violation_category_code"),
            "is_health_based": r.get("is_health_based_ind") == "Y",
            "begin_date": (r.get("compl_per_begin_date") or "")[:10] or None,
            "end_date": (r.get("compl_per_end_date") or "")[:10] or None,
            "status": statuses.get(str(r.get("compliance_status_code")), r.get("compliance_status_code")),
            "status_code": r.get("compliance_status_code"),
        })
    items.sort(key=lambda i: (i["begin_date"] or "", i["pwsid"], i["violation_code"]), reverse=True)

    by_county: dict[str, dict[str, Any]] = {}
    pop_seen: dict[str, set[str]] = {}
    for i in items:
        name = i["county"] or NO_COUNTY
        c = by_county.setdefault(name, {"county": name, "systems": 0, "violations": 0, "health_based": 0,
                                        "population_served": 0})
        c["violations"] += 1
        c["health_based"] += int(i["is_health_based"])
        if i["pwsid"] not in pop_seen.setdefault(name, set()):
            pop_seen[name].add(i["pwsid"])
            c["systems"] += 1
            c["population_served"] += i["population_served"] or 0
    counties = sorted(by_county.values(), key=lambda c: (-c["violations"], c["county"]))

    system_pop: dict[str, int] = {}
    for i in items:
        system_pop[i["pwsid"]] = i["population_served"] or 0
    return {
        "window_start": start.isoformat(), "window_end": today.isoformat(), "days": days,
        "source": SOURCE, "source_url": violation_url(start, 0, PAGE - 1),
        "fetched_at": systems.iso(fetched), "caveat": CAVEAT,
        "totals": {"systems": len(system_pop), "violations": len(items),
                   "health_based_violations": sum(i["is_health_based"] for i in items),
                   "health_based_systems": len({i["pwsid"] for i in items if i["is_health_based"]}),
                   "population_served": sum(system_pop.values())},
        "counties": counties, "items": items,
    }
