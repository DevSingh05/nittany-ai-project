"""Area fairness check on the real City of Norfolk inventory (data.norfolk.gov 62wx-9fci).

The dataset has no demographic fields, so fairness across people cannot be tested here. What can be checked is whether
the share of lines whose material is not known, and the share of those lines the shipped model puts in its top tier
(inspect first), differ across parts of the city. Parts are bands cut from the coordinates: three north to south bands and
three west to east bands, each holding about a third of the lines that have coordinates. A band is a place, not a group
of people. A difference between bands is a prompt to look closer, not proof of bias, because pipe age differs by place.

Everything is computed from the rows, nothing is typed in. Run: python -m lcri_ready.model.fairness
"""
from __future__ import annotations

import math
import threading
from datetime import date
from typing import Any

import numpy as np

from ..schemas import Inventory, Material, Provenance, ServiceLine, WaterSystem

DATASET_ID = "norfolk-va-lcri-inventory"
N_BANDS = 3
MIN_BAND_LINES = 200  # a band with fewer lines is not reported
FLAG_RATIO = 1.25  # highest band share divided by lowest band share. Above this the check says the bands differ
TOP_TIER = "tier_1_inspect_first"
Z95 = 1.96

NOT_TESTED = (
    "Fairness across people was not tested. This inventory has no fields about residents such as income, race or "
    "language, so any statement about demographic groups would be a guess. The check below compares places only."
)
READING = (
    "A gap between bands is a prompt to look closer. It is not proof of bias, because pipe age and building stock differ by "
    "place. A small gap is not proof of fairness either."
)
MISUSE_PLAN = [
    "A ranking is only an order for inspection. It must never be used to skip inspecting a line that ranks low.",
    "No line is ever called safe by this tool. A record of not lead can be wrong, and only a physical inspection or a "
    "lab test can show what a pipe is made of or what is in the water.",
    "Do not use a band, a street or a ranking to decide who gets a replacement, a notice or a service. The rule sets the "
    "duties and the model only orders the inspections.",
    "Check the order against the records every time a utility loads its own inventory, and keep the order only as long as it "
    "helps find lead faster than inspecting oldest lines first.",
]


def wilson(k: int, n: int) -> list[float] | None:
    """95 percent Wilson interval for a share, as [low, high], or None with no lines."""
    if n <= 0:
        return None
    p = k / n
    d = 1 + Z95 ** 2 / n
    centre = (p + Z95 ** 2 / (2 * n)) / d
    half = Z95 * math.sqrt(p * (1 - p) / n + Z95 ** 2 / (4 * n ** 2)) / d
    return [round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)]


def _share(k: int, n: int) -> float | None:
    return round(k / n, 4) if n else None


def _bands(values: np.ndarray, names: list[str]) -> np.ndarray:
    """Band index 0..N_BANDS-1 by quantile of the values (equal counts, ties go to the lower band)."""
    cuts = np.quantile(values, [i / N_BANDS for i in range(1, N_BANDS)])
    return np.searchsorted(cuts, values, side="right")


def _axis(name: str, labels: list[str], band: np.ndarray, unknown: np.ndarray, top: np.ndarray, known_hit: np.ndarray,
          known: np.ndarray, coord: np.ndarray) -> dict[str, Any]:
    rows = []
    for i, lab in enumerate(labels):
        m = band == i
        n, u = int(m.sum()), int((m & unknown).sum())
        t = int((m & top).sum())
        kn, kh = int((m & known).sum()), int((m & known_hit).sum())
        row = {
            "band": lab, "range": [round(float(coord[m].min()), 4), round(float(coord[m].max()), 4)] if n else None,
            "n_lines": n, "n_unknown": u, "unknown_share": _share(u, n), "unknown_share_ci": wilson(u, n),
            "n_top_tier": t, "top_tier_share_of_unknown": _share(t, u), "top_tier_share_ci": wilson(t, u),
            "n_recorded_lead_or_galvanized": kh, "recorded_lead_share_of_known": _share(kh, kn),
            "reported": n >= MIN_BAND_LINES,
        }
        rows.append(row)
    return {"axis": name, "bands": rows, "gaps": {
        "unknown_share": _gap(rows, "unknown_share", "unknown_share_ci"),
        "top_tier_share_of_unknown": _gap(rows, "top_tier_share_of_unknown", "top_tier_share_ci"),
    }}


def _gap(rows: list[dict], key: str, ci_key: str) -> dict[str, Any]:
    ok = [r for r in rows if r["reported"] and r[key] is not None]
    if len(ok) < 2:
        return {"ratio": None, "differs": None, "note": "Fewer than two bands had enough lines."}
    hi, lo = max(ok, key=lambda r: r[key]), min(ok, key=lambda r: r[key])
    ratio = round(hi[key] / lo[key], 2) if lo[key] else None
    overlap = hi[ci_key][0] <= lo[ci_key][1]
    return {"highest_band": hi["band"], "lowest_band": lo["band"], "ratio": ratio,
            "intervals_overlap": overlap,
            "differs": bool(ratio is None or (ratio > FLAG_RATIO and not overlap))}


def evaluate_lines(lines: list[ServiceLine], scores: dict[str, str]) -> dict[str, Any]:
    """`scores` maps line_id to a tier value for the lines that were scored (the unknown ones)."""
    from ..engine import classify_line
    pts = [ln for ln in lines if ln.lat is not None and ln.lon is not None]
    out: dict[str, Any] = {"n_lines": len(lines), "n_with_coordinates": len(pts)}
    if len(pts) < MIN_BAND_LINES * N_BANDS:
        return {**out, "axes": [], "note": "Too few lines with coordinates to form bands."}
    cls = [classify_line(ln) for ln in pts]
    unknown = np.array([c == Material.UNKNOWN for c in cls])
    known = ~unknown
    known_hit = np.array([c in (Material.LEAD, Material.GRR) for c in cls])
    top = np.array([scores.get(ln.line_id) == TOP_TIER for ln in pts])
    lat = np.array([ln.lat for ln in pts], float)
    lon = np.array([ln.lon for ln in pts], float)
    axes = [
        _axis("north to south", ["south", "middle", "north"], _bands(lat, []), unknown, top, known_hit, known, lat),
        _axis("west to east", ["west", "middle", "east"], _bands(lon, []), unknown, top, known_hit, known, lon),
    ]
    flagged = [f"{a['axis']}: {k}" for a in axes for k, g in a["gaps"].items() if g.get("differs")]
    return {**out, "axes": axes, "flagged": flagged}


def _score_unknown(lines: list[ServiceLine]) -> dict[str, str]:
    from ..api import adapters
    from ..engine import classify_line
    unk = [ln for ln in lines if classify_line(ln) == Material.UNKNOWN]
    if not unk:
        return {}
    inv = Inventory(system=WaterSystem(pws_id="NORFOLK", name="City of Norfolk", population_served=0,
                                       provenance=Provenance.PUBLIC_RECORD), lines=unk)
    return {s.line_id: s.tier.value for s in adapters.run_score(inv)}


def compute(rows: list[dict[str, Any]] | None = None, as_of: date | None = None) -> dict[str, Any]:
    from ..data import datasets
    from ..data.loaders.socrata import map_rows
    ds = datasets.get_dataset(DATASET_ID)
    if rows is None:
        rows, _, _, _ = datasets.download_rows(ds)
    lines, unmapped, _ = map_rows(rows, ds)
    res = evaluate_lines(lines, _score_unknown(lines))
    return {
        "dataset": DATASET_ID, "dataset_title": ds["title"], "source_url": ds["portal_url"], "as_of": (as_of or date.today()).isoformat(),
        "rows_unmapped": len(unmapped), "method": "Bands are thirds of the lines by latitude and by longitude. The top tier is "
        "the shipped model's inspect first tier, scored only on lines whose material is not known.",
        "flag_rule": f"Bands are said to differ when the highest share is more than {FLAG_RATIO} times the lowest and their "
                     "95 percent intervals do not overlap.",
        "demographic_fairness": {"tested": False, "reason": NOT_TESTED},
        "reading": READING, "misuse_plan": MISUSE_PLAN, **res,
    }


_LOCK = threading.Lock()
_CACHE: dict[str, Any] = {}


def cached(refresh: bool = False) -> dict[str, Any]:
    with _LOCK:
        if refresh or "v" not in _CACHE:
            _CACHE["v"] = compute()
        return _CACHE["v"]


if __name__ == "__main__":
    import json
    import sys
    sys.stdout.write(json.dumps(compute(), indent=2) + "\n")
