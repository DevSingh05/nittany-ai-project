"""Map rows of a Socrata service line dataset to our Inventory. Pure functions, no network."""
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
        try:
            lines.append(ServiceLine(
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
