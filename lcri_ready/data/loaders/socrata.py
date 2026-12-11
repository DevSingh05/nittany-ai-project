"""Map rows of a Socrata service line dataset to our Inventory. Pure functions, no network.

Dataset registered in data/datasets.json: City of Norfolk, Virginia LCRI inventory (id norfolk-va-lcri-inventory).
  Portal: https://data.norfolk.gov/d/62wx-9fci. API: https://data.norfolk.gov/resource/62wx-9fci.json.
  Schema read from https://data.norfolk.gov/api/views/62wx-9fci. 71,279 rows when verified on 2026-12-11.
  Publisher: City of Norfolk Department of Utilities. Attribute the City of Norfolk.
  License: the dataset metadata states none (licenseId is null). Confirm terms with the City before redistributing.
  This is a Virginia system. No Pennsylvania per-line bulk file was found. Philadelphia publishes a map lookup only.

Column mapping (our field from source column):
  line_id from inventoryid (required, duplicates rejected). address from address.
  utility_side from utilmaterial and customer_side from custmaterial. Lead, Galvanized Requiring Replacement,
  Non-Lead and Unknown are mapped. Any other value rejects the row.
  install_year from the year of utilinstalldate, else custinstalldate.
  verified is true only when utilverified and custverified are both true.
  source records the dataset id plus utilsource and custsource, so each side's basis stays visible.
  lon from x and lat from y. The dataset's x and y columns hold WGS84 longitude and latitude (checked against
  the live schema and sample rows: x about -76.2 and y about 36.9 for Norfolk). A row with a missing or
  out of range pair keeps no position. Nothing is geocoded or guessed.
  year_built and is_school_or_childcare have no source column. They stay empty and false, never guessed.

Many Norfolk classifications come from a predictive model or an installation date after the lead ban.
The load response reports the count of each determination source in `determined_by`.
To pre-fill the local cache run: python -m lcri_ready.data.loaders.download norfolk-va-lcri-inventory
Cached downloads live under data/cache/ and are never committed.
"""
from __future__ import annotations

from collections import Counter
from typing import Any

from pydantic import ValidationError

from ...schemas import Material, ServiceLine


def _year(value: Any) -> int | None:
    if not value:
        return None
    try:
        y = int(str(value)[:4])
    except ValueError:
        return None
    return y if 1700 <= y <= 2100 else None


def _coord(value: Any, lo: float, hi: float) -> float | None:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if lo <= v <= hi else None


def map_rows(rows: list[dict[str, Any]], ds: dict[str, Any]) -> tuple[list[ServiceLine], list[dict[str, Any]], dict[str, Any]]:
    """Return (lines, unmapped, stats). A row with a missing id or an unrecognised material is reported, never defaulted."""
    m = ds["mapping"]
    mat_map = {k: Material(v) for k, v in ds["material_map"].items()}
    year_cols = m["install_year"]
    lines: list[ServiceLine] = []
    unmapped: list[dict[str, Any]] = []
    util_src: Counter[str] = Counter()
    cust_src: Counter[str] = Counter()
    seen: set[str] = set()
    for i, r in enumerate(rows):
        rid = r.get(m["line_id"])
        if not rid:
            unmapped.append({"row": i, "line_id": None, "reason": f"missing {m['line_id']}"})
            continue
        if rid in seen:
            unmapped.append({"row": i, "line_id": rid, "reason": "duplicate id"})
            continue
        u, c = r.get(m["utility_side"]), r.get(m["customer_side"])
        if u not in mat_map or c not in mat_map:
            unmapped.append({"row": i, "line_id": rid,
                             "reason": f"unrecognised material (utility={u!r}, customer={c!r})"})
            continue
        us, cs = r.get("utilsource") or "not stated", r.get("custsource") or "not stated"
        lat = _coord(r.get(m["lat"]), -90, 90) if m.get("lat") else None
        lon = _coord(r.get(m["lon"]), -180, 180) if m.get("lon") else None
        if lat is None or lon is None:
            lat = lon = None
        try:
            lines.append(ServiceLine(
                lat=lat, lon=lon,
                line_id=str(rid),
                address=str(r.get(m["address"]) or "address not stated"),
                utility_side=mat_map[u], customer_side=mat_map[c],
                install_year=next((y for y in (_year(r.get(col)) for col in year_cols) if y), None),
                verified=r.get("utilverified") is True and r.get("custverified") is True,
                source=f"{ds['id']} (utility side: {us}. customer side: {cs})",
            ))
        except ValidationError as e:
            unmapped.append({"row": i, "line_id": rid, "reason": str(e.errors()[0]["msg"])})
            continue
        seen.add(rid)
        util_src[us] += 1
        cust_src[cs] += 1
    stats = {"utility_side_determined_by": dict(util_src), "customer_side_determined_by": dict(cust_src)}
    return lines, unmapped, stats
