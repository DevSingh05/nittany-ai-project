"""What-if scoring: one hypothetical line, scored by the real trained model, plus one sweep per model input.

Nothing here is a formula of our own. The point score and every sweep point come from `score_matrix`, the same
function that scores a real inventory, on feature rows that differ from the base row in exactly one column.
A sweep answers "if only this input were different, how would the model's ranking score move?". It is a view
into the model, not a causal claim about pipes. The model is trained on SYNTHETIC data only.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from ..schemas import Material, RiskScore, ServiceLine
from . import features as F
from .config import cfg

BASIS = (
    "This score comes from a model trained on SYNTHETIC data with a known answer, not on any real water system. "
    "It ranks lines for inspection and is not a finding about this line. "
    "Only a physical inspection can establish what a service line is made of."
)
DEFAULT_ADDRESS = "1 Hypothetical St"
YEAR_STEP = 4  # 1880 to 2024 in steps of 4 covers the trained range exactly
STREET_RATE_POINTS = [round(i / 10, 1) for i in range(11)]
STREET_N_POINTS = [0, 1, 2, 3, 5, 10, 20, 50]
SWEEP_LABELS = {
    "install_year": "install year",
    "year_built": "year built",
    "street_rate": "lead rate among verified lines on the street",
    "street_n": "number of verified lines on the street",
}


def sweep_values() -> dict[str, list[float]]:
    lo, hi = cfg().generator.year_clip.value
    years = list(range(lo, hi + 1, YEAR_STEP))
    if years[-1] != hi:
        years.append(hi)
    return {"install_year": years, "year_built": years, "street_rate": STREET_RATE_POINTS,
            "street_n": STREET_N_POINTS}


def _point(value: float, s: RiskScore) -> dict[str, Any]:
    return {"value": value, "p_lead": round(s.p_lead, 4), "p_low": round(s.p_low, 4), "p_high": round(s.p_high, 4)}


def run_whatif(line: ServiceLine, street_rate: float | None = None, street_n: int | None = None,
               model_path: str | None = None) -> dict[str, Any]:
    """Score `line` as if its material were unknown, then sweep each numeric model input.

    street_rate and street_n normally come from the street in the address (what verified lines on that
    street in the training data say). Passing them overrides that, which lets a UI ask "what if my street
    had a higher lead rate among verified lines".
    """
    from . import _load, score_matrix  # late import: the package imports this module's siblings

    bundle = _load(model_path)
    base = line.model_copy(update={"utility_side": Material.UNKNOWN, "customer_side": Material.UNKNOWN,
                                   "verified": False, "line_id": "whatif"})
    X0 = F.build_matrix([base], bundle.stats, bundle.prior)
    street_known = X0[0, 3] >= 1
    if street_rate is not None:
        X0[0, 2] = street_rate
    if street_n is not None:
        X0[0, 3] = street_n
    main = score_matrix([base], X0, bundle)[0]

    sweep: dict[str, list[dict[str, Any]]] = {}
    for j, name in enumerate(F.FEATURES):
        values = sweep_values()[name]
        rows = np.repeat(X0, len(values), axis=0)
        rows[:, j] = values
        lines = []
        for k, v in enumerate(values):
            update: dict[str, Any] = {"line_id": f"sweep-{k}"}
            if name in ("install_year", "year_built"):
                update[name] = int(v)  # a swept year is a present input, so the interval is not widened for it
            lines.append(base.model_copy(update=update))
        by_id = {s.line_id: s for s in score_matrix(lines, rows, bundle, explain=False)}
        sweep[name] = [_point(float(v), by_id[f"sweep-{k}"]) for k, v in enumerate(values)]

    used = {name: (None if np.isnan(X0[0, j]) else float(X0[0, j])) for j, name in enumerate(F.FEATURES)}
    return {
        "score": main.model_dump(mode="json") | {"line_id": "whatif"},
        "sweep": sweep,
        "sweep_labels": SWEEP_LABELS,
        "inputs_used": used,
        "street_known_to_model": bool(street_known),
        "basis": BASIS,
        "note": ("The line is scored as if its material were unknown, whatever was entered. Each sweep changes one input and holds the others at the values in inputs_used. "
                 "The curve describes the model, not the pipes. Blank years are not guessed, "
                 "they widen the interval."),
    }
