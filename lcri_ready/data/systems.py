"""Look up real public water systems in EPA Envirofacts (SDWIS water_system and geographic_area tables).

Endpoint pattern verified live on 2026-12-11:
  https://data.epa.gov/efservice/water_system/primacy_agency_code/PA/pws_name/CONTAINING/BOROUGH/pws_activity_code/A/rows/0:24/JSON
  https://data.epa.gov/efservice/geographic_area/pwsid/PA1510001/JSON   (field county_served, area_type_code CN)
Fields used are exactly those the service returns: pwsid, pws_name, pws_type_code, population_served_count,
pws_activity_code, service_connections_count, city_name, state_code, county_served.
"""
from __future__ import annotations

import json
import re
import urllib.parse
from datetime import datetime, timezone
from typing import Any

from . import http

BASE = "https://data.epa.gov/efservice"
DOCS_URL = "https://www.epa.gov/enviro/envirofacts-data-service-api"
# Standard SDWIS system type codes.
TYPE_LABELS = {
    "CWS": "Community water system",
    "NTNCWS": "Non-transient non-community water system",
    "TNCWS": "Transient non-community water system",
}
MAX_RESULTS = 25
STATE_RE = re.compile(r"^[A-Za-z]{2}$")
PWSID_RE = re.compile(r"^[A-Za-z0-9]{9}$")


def iso(epoch: float) -> str:
    return datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat(timespec="seconds")


def _get_json(url: str) -> tuple[list[dict[str, Any]], float, bool]:
    body, fetched, cached = http.fetch_text(url)
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise http.SourceUnreachable(f"{url} did not return JSON.") from None
    if not isinstance(data, list):  # the service answers {"error": ...} for bad queries
        raise http.SourceUnreachable(f"{url} returned an error: {str(data)[:200]}")
    return data, fetched, cached


def _county(pwsid: str) -> tuple[str | None, str]:
    url = f"{BASE}/geographic_area/pwsid/{urllib.parse.quote(pwsid)}/JSON"
    try:
        rows, _, _ = _get_json(url)
    except http.SourceUnreachable:
        return None, url
    for r in rows:
        if r.get("area_type_code") == "CN" and r.get("county_served"):
            return r["county_served"], url
    return None, url


def _shape(row: dict[str, Any], county: str | None, fetched: float, url: str, county_url: str) -> dict[str, Any]:
    code = row.get("pws_type_code")
    return {
        "pws_id": row["pwsid"],
        "name": row.get("pws_name"),
        "county": county,
        "population_served": row.get("population_served_count"),
        "service_connections": row.get("service_connections_count"),
        "system_type_code": code,
        "system_type": TYPE_LABELS.get(code, code),
        "active": row.get("pws_activity_code") == "A",
        "city": row.get("city_name"),
        "state": row.get("state_code"),
        "source": "EPA Envirofacts SDWIS (water_system, geographic_area)",
        "source_url": url,
        "county_source_url": county_url,
        "fetched_at": iso(fetched),
    }


def search_systems(q: str, state: str = "PA", active_only: bool = True) -> list[dict[str, Any]]:
    """Real systems whose name contains q. ValueError on bad input, SourceUnreachable on upstream failure."""
    q = q.strip()
    if len(q) < 3:
        raise ValueError("Search text must be at least 3 characters.")
    if not STATE_RE.match(state):
        raise ValueError("state must be a two-letter code such as PA.")
    parts = [BASE, "water_system", "primacy_agency_code", state.upper(), "pws_name", "CONTAINING",
             urllib.parse.quote(q.upper(), safe="")]
    if active_only:
        parts += ["pws_activity_code", "A"]
    parts += ["rows", f"0:{MAX_RESULTS - 1}", "JSON"]
    url = "/".join(parts)
    rows, fetched, _ = _get_json(url)
    return [_one(row, fetched, url) for row in rows]


def _one(row: dict[str, Any], fetched: float, url: str) -> dict[str, Any]:
    county, county_url = _county(row["pwsid"])
    return _shape(row, county, fetched, url, county_url)


def get_system(pwsid: str, name_hint: str | None = None) -> dict[str, Any]:
    """One real system by PWSID. KeyError if it does not exist.

    Verified live 2026-12-11: the direct PWSID filter answers HTTP 500 "Query failed" for some systems
    (VA3710100 for example) although the same row is returned by a name search. When the direct query fails and
    `name_hint` is given, fall back to a name search in the PWSID's state and pick the exact PWSID match.
    """
    if not PWSID_RE.match(pwsid):
        raise ValueError("PWSID must be 9 letters or digits.")
    pwsid = pwsid.upper()
    url = f"{BASE}/water_system/pwsid/{urllib.parse.quote(pwsid)}/JSON"
    try:
        rows, fetched, _ = _get_json(url)
    except http.SourceUnreachable:
        if not name_hint:
            raise
        found = [s for s in search_systems(name_hint, pwsid[:2], active_only=False) if s["pws_id"] == pwsid]
        if not found:
            raise
        return found[0]
    if not rows:
        raise KeyError(pwsid)
    return _one(rows[0], fetched, url)
