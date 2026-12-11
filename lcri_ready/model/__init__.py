"""Risk model (owner: model agent). Ranks UNKNOWN lines for inspection priority.

    train_and_save(path) -> metrics dict
    score(inventory, budget=None) -> list[RiskScore]   # only lines whose material is unknown
    make_synthetic_inventory(n, seed) -> (Inventory, truth)   # known answer kept separately

This module only ranks. It never classifies a line and never says "safe". The shipped model is
trained on SYNTHETIC data only (see docs/model-card.md); it says nothing about a real utility.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import os

import joblib
import numpy as np

from ..schemas import Factor, Inventory, RiskScore, RiskTier
from . import features as F
from .synthetic import make_synthetic_inventory
from .. import settings
from .train import DEFAULT_PATH, Bundle, fit_bundle, train_and_save

__all__ = ["score", "train_and_save", "make_synthetic_inventory", "TIER1_P", "TIER2_P"]

# Tier thresholds on the CALIBRATED probability (inspection priority, not a classification).
TIER1_P = 0.50
TIER2_P = 0.20
# A probability is never reported as exactly 0 or 1: an inventory model is never certain.
P_FLOOR, P_CEIL = 0.01, 0.99
# Interval widening (probability points, each side) when inputs are blank. The model does not
# guess the missing value; it admits it knows less. These are ASSUMED widths, not fitted.
WIDEN = {"install_year": 0.10, "year_built": 0.05}
WIDEN_BOTH_YEARS_BLANK_EXTRA = 0.10
WIDEN_UNSEEN_STREET = 0.10
CAVEAT = (
    "A ranking for inspection, not a finding. Verify by physical inspection. "
    "Trained on SYNTHETIC data only."
)
FACTOR_LABELS = {
    "install_year": "install year",
    "year_built": "year built",
    "street_rate": "lead rate among verified lines on this street",
    "street_n": "number of verified lines on this street",
}


@lru_cache(maxsize=4)
def _load(path: str | None) -> Bundle:
    configured = os.environ.get("LCRI_MODEL_PATH")
    p = Path(path) if path else settings.model_path()
    if p.exists():
        return joblib.load(p)
    if path or configured:  # an explicitly chosen model file must exist. Do not silently swap models.
        raise FileNotFoundError(f"Risk model file not found: {p}")
    # No saved model: train in memory on the synthetic set (not written to disk).
    inv, truth = make_synthetic_inventory(4000, 0)
    idx = [i for i, ln in enumerate(inv.lines) if F.label_of(ln) is not None]
    y = np.array([F.label_of(inv.lines[i]) for i in idx])
    return fit_bundle([inv.lines[i] for i in idx], y, 0)


def _contributions(bundle: Bundle, X: np.ndarray, p: np.ndarray) -> np.ndarray:
    """Per-line, per-feature occlusion contribution in probability points.

    contribution_j = p(x) - mean_b p(x with feature j replaced by background row b's value),
    where the background is a sample of verified training lines. Positive = this line's value
    pushes its probability up relative to a typical verified line. One-feature-at-a-time and
    not exactly additive (interactions are ignored). This is NOT SHAP.
    """
    bg = bundle.background
    n, d = X.shape
    out = np.zeros((n, d))
    for j in range(d):
        rep = np.repeat(X, len(bg), axis=0)
        rep[:, j] = np.tile(bg[:, j], n)
        p_rep = bundle.predict(rep)[0].reshape(n, len(bg)).mean(axis=1)
        out[:, j] = p - p_rep
    return out


def score(inventory: Inventory, budget: int | None = None, model_path: str | None = None) -> list[RiskScore]:
    """Score lines whose material is unknown, highest priority first.

    budget: if given, the `budget` highest-probability lines are tier 1 (inspection crew capacity);
    otherwise tier 1 means calibrated p >= TIER1_P. Tier 2 means p >= TIER2_P. Everything else is
    tier 3, "standard monitoring", which is a lower inspection priority, never "safe".
    """
    lines = [ln for ln in inventory.lines if F.is_unknown(ln)]
    if not lines:
        return []
    bundle = _load(model_path)
    X = F.build_matrix(lines, bundle.stats, bundle.prior)
    p, lo, hi = bundle.predict(X)
    contrib = _contributions(bundle, X, p)
    raw = bundle.raw_mean(X)

    p = np.clip(p, P_FLOOR, P_CEIL)
    lo = np.clip(np.minimum(lo, p), P_FLOOR, P_CEIL)
    hi = np.clip(np.maximum(hi, p), P_FLOOR, P_CEIL)

    order = sorted(range(len(lines)), key=lambda i: (-round(float(p[i]), 6), -float(raw[i]), lines[i].line_id))
    top = set(order[:budget]) if budget is not None else None

    results: list[RiskScore] = []
    for i in order:
        ln = lines[i]
        notes: list[Factor] = []
        widen = 0.0
        miss = F.missing_inputs(ln)
        for m in miss:
            widen += WIDEN[m]
            notes.append(Factor(
                feature=m, contribution=0.0,
                note=f"{FACTOR_LABELS[m]} is blank. The model did not guess it; "
                     f"interval widened by +/-{WIDEN[m]:.2f}."))
        if len(miss) == 2:
            widen += WIDEN_BOTH_YEARS_BLANK_EXTRA
            notes.append(Factor(feature="install_year+year_built", contribution=0.0,
                                note=f"Both years blank; interval widened a further "
                                     f"+/-{WIDEN_BOTH_YEARS_BLANK_EXTRA:.2f}. Treat this score as weak."))
        if X[i, 3] < 1:  # street_n == 0 (rows with zero verified neighbours)
            widen += WIDEN_UNSEEN_STREET
            notes.append(Factor(feature="street_n", contribution=0.0,
                                note=f"No verified lines on this street; street signal is the overall "
                                     f"prior. Interval widened by +/-{WIDEN_UNSEEN_STREET:.2f}."))
        lo_i = float(max(0.0, lo[i] - widen))
        hi_i = float(min(1.0, hi[i] + widen))

        ranked = sorted(range(len(F.FEATURES)), key=lambda j: -abs(contrib[i, j]))
        factors = []
        for j in ranked[:3]:
            name = F.FEATURES[j]
            if np.isnan(X[i, j]) or abs(contrib[i, j]) < 0.005:
                continue
            val = f"{X[i, j]:.0f}" if name != "street_rate" else f"{X[i, j]:.2f}"
            direction = "raises" if contrib[i, j] > 0 else "lowers"
            factors.append(Factor(
                feature=name, contribution=round(float(contrib[i, j]), 4),
                note=f"{FACTOR_LABELS[name]} = {val} {direction} priority by "
                     f"{abs(contrib[i, j]) * 100:.0f} points vs a typical verified line "
                     "(occlusion estimate, not SHAP)."))
        pi = float(p[i])
        if top is not None:
            tier = RiskTier.TIER_1 if i in top else (RiskTier.TIER_2 if pi >= TIER2_P else RiskTier.TIER_3)
        else:
            tier = RiskTier.TIER_1 if pi >= TIER1_P else (RiskTier.TIER_2 if pi >= TIER2_P else RiskTier.TIER_3)
        results.append(RiskScore(
            line_id=ln.line_id, p_lead=pi, p_low=min(lo_i, pi), p_high=max(hi_i, pi),
            tier=tier, top_factors=factors + notes, caveat=CAVEAT))
    return results
