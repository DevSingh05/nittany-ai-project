"""CSV <-> Inventory, and CSV export of results.

Column spec for an uploaded inventory (header row required, order free, extra columns ignored):

  line_id                 required, unique text
  address                 required, text
  utility_side            lead | galvanized_requiring_replacement | non_lead | unknown   (blank = unknown)
  customer_side           same values                                                   (blank = unknown)
  year_built              optional integer 1700-2100 (year the building was built)
  install_year            optional integer 1700-2100 (year the service line was installed)
  verified                optional yes/no/true/false/1/0 (physically verified, blank = no)
  is_school_or_childcare  optional yes/no/true/false/1/0 (blank = no)
  source                  optional text (where the record came from)
  lat, lon                optional WGS84 decimal degrees, given together (blank = no map position)

Friendly synonyms accepted for materials: "galvanized", "grr", "copper", "plastic", "pvc", "pex",
"unk", "?" etc. Bad rows are reported, never raised, and never abort the other rows.
"""
from __future__ import annotations

import csv
import io
from typing import Any

from ..schemas import ComplianceReport, Inventory, Material, RiskScore, ServiceLine

COLUMNS = [
    "line_id", "address", "utility_side", "customer_side", "year_built",
    "install_year", "verified", "is_school_or_childcare", "source", "lat", "lon",
]
MAX_ROWS = 20000

_MATERIAL_ALIASES = {
    "lead": Material.LEAD, "pb": Material.LEAD,
    "galvanized_requiring_replacement": Material.GRR, "galvanized": Material.GRR, "grr": Material.GRR,
    "non_lead": Material.NON_LEAD, "non-lead": Material.NON_LEAD, "nonlead": Material.NON_LEAD,
    "copper": Material.NON_LEAD, "plastic": Material.NON_LEAD, "pvc": Material.NON_LEAD,
    "pex": Material.NON_LEAD, "hdpe": Material.NON_LEAD, "cpvc": Material.NON_LEAD,
    "unknown": Material.UNKNOWN, "unk": Material.UNKNOWN, "?": Material.UNKNOWN, "": Material.UNKNOWN,
}
_TRUE = {"yes", "y", "true", "t", "1"}
_FALSE = {"no", "n", "false", "f", "0", ""}

TEMPLATE_EXAMPLE = [
    ["L-0001", "12 Main St", "lead", "unknown", "1925", "", "yes", "no", "2019 records review", "", ""],
    ["L-0002", "14 Main St", "unknown", "unknown", "1948", "", "no", "no", "", "", ""],
    ["L-0003", "Elm Elementary, 1 Elm St", "unknown", "non_lead", "1962", "1990", "no", "yes", "tap card", "", ""],
]


def template_csv() -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(COLUMNS)
    w.writerows(TEMPLATE_EXAMPLE)
    return buf.getvalue()


def _material(raw: str, col: str) -> Material:
    key = (raw or "").strip().lower()
    if key not in _MATERIAL_ALIASES:
        raise ValueError(
            f"{col}: '{raw}' is not a recognized material "
            "(use lead, galvanized_requiring_replacement, non_lead or unknown)"
        )
    return _MATERIAL_ALIASES[key]


def _bool(raw: str, col: str) -> bool:
    key = (raw or "").strip().lower()
    if key in _TRUE:
        return True
    if key in _FALSE:
        return False
    raise ValueError(f"{col}: '{raw}' is not yes/no")


def _year(raw: str, col: str) -> int | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        y = int(float(s))
    except ValueError:
        raise ValueError(f"{col}: '{raw}' is not a year") from None
    if not 1700 <= y <= 2100:
        raise ValueError(f"{col}: {y} is outside 1700-2100")
    return y


def _coord(raw: str, col: str, limit: float) -> float | None:
    s = (raw or "").strip()
    if not s:
        return None
    try:
        v = float(s)
    except ValueError:
        raise ValueError(f"{col}: '{raw}' is not a number") from None
    if not -limit <= v <= limit:
        raise ValueError(f"{col}: {v} is outside -{limit:g} to {limit:g}")
    return v


def parse_csv(text: str) -> tuple[list[ServiceLine], list[dict[str, Any]]]:
    """Return (valid lines, problems). Each problem: {row, line_id, message}. Row 1 is the header."""
    problems: list[dict[str, Any]] = []
    lines: list[ServiceLine] = []
    text = text.lstrip("﻿")
    try:
        reader = csv.DictReader(io.StringIO(text))
        header = [h.strip().lower() for h in (reader.fieldnames or [])]
    except csv.Error as e:
        return [], [{"row": 1, "line_id": None, "message": f"Could not read the file as CSV: {e}"}]
    missing = [c for c in ("line_id", "address") if c not in header]
    if missing:
        return [], [{
            "row": 1, "line_id": None,
            "message": f"Missing required column(s): {', '.join(missing)}. "
                       "Download the template to see the expected columns.",
        }]
    seen: set[str] = set()
    try:
        for i, raw in enumerate(reader, start=2):
            if i - 1 > MAX_ROWS:
                problems.append({"row": i, "line_id": None,
                                 "message": f"Too many rows; only the first {MAX_ROWS} were read."})
                break
            row = {(k or "").strip().lower(): (v if isinstance(v, str) else "")
                   for k, v in raw.items() if k is not None}
            if not any(v.strip() for v in row.values()):
                continue
            lid = row.get("line_id", "").strip()
            try:
                if not lid:
                    raise ValueError("line_id: required")
                if lid in seen:
                    raise ValueError(f"line_id: '{lid}' appears more than once")
                if not row.get("address", "").strip():
                    raise ValueError("address: required")
                lat = _coord(row.get("lat", ""), "lat", 90)
                lon = _coord(row.get("lon", ""), "lon", 180)
                if (lat is None) != (lon is None):
                    raise ValueError("lat and lon must be given together")
                line = ServiceLine(
                    line_id=lid, lat=lat, lon=lon,
                    address=row["address"].strip(),
                    utility_side=_material(row.get("utility_side", ""), "utility_side"),
                    customer_side=_material(row.get("customer_side", ""), "customer_side"),
                    year_built=_year(row.get("year_built", ""), "year_built"),
                    install_year=_year(row.get("install_year", ""), "install_year"),
                    verified=_bool(row.get("verified", ""), "verified"),
                    is_school_or_childcare=_bool(row.get("is_school_or_childcare", ""), "is_school_or_childcare"),
                    source=row.get("source", "").strip() or None,
                )
            except ValueError as e:
                problems.append({"row": i, "line_id": lid or None, "message": str(e)})
                continue
            seen.add(lid)
            lines.append(line)
    except csv.Error as e:
        problems.append({"row": None, "line_id": None, "message": f"Stopped reading at a malformed CSV row: {e}"})
    return lines, problems


def _safe_cell(v: Any) -> Any:
    """Neutralise spreadsheet formula injection in exported text."""
    if isinstance(v, str) and v[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + v
    return v


def _to_csv(header: list[str], rows: list[list[Any]]) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    for r in rows:
        w.writerow([_safe_cell(c) for c in r])
    return buf.getvalue()


def inventory_to_csv(inv: Inventory) -> str:
    return _to_csv(COLUMNS, [[
        ln.line_id, ln.address, ln.utility_side.value, ln.customer_side.value,
        ln.year_built or "", ln.install_year or "", "yes" if ln.verified else "no",
        "yes" if ln.is_school_or_childcare else "no", ln.source or "",
        "" if ln.lat is None else ln.lat, "" if ln.lon is None else ln.lon,
    ] for ln in inv.lines])


def risk_to_csv(scores: list[RiskScore], inv: Inventory | None = None) -> str:
    addr = {ln.line_id: ln.address for ln in inv.lines} if inv else {}
    ordered = sorted(scores, key=lambda s: -s.p_lead)
    return _to_csv(
        ["rank", "line_id", "address", "inspection_priority", "p_lead", "p_low", "p_high", "top_factors", "note"],
        [[n, s.line_id, addr.get(s.line_id, ""), s.tier.value, f"{s.p_lead:.3f}", f"{s.p_low:.3f}", f"{s.p_high:.3f}",
          "; ".join(f"{f.feature} ({f.contribution:+.2f})" for f in s.top_factors), s.caveat]
         for n, s in enumerate(ordered, start=1)],
    )


def findings_to_csv(report: ComplianceReport) -> str:
    return _to_csv(
        ["rule_id", "title", "status", "due_date", "detail", "action", "citation", "source_url", "rule_text_verified"],
        [[f.rule_id, f.title, f.status.value, f.due_date.isoformat() if f.due_date else "", f.detail,
          f.action or "", f.citation, f.source_url or "", "yes" if f.verified else "no"] for f in report.findings],
    )
