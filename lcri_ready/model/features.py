"""Feature building. Missing values stay NaN (the boosting model handles them natively).

Features per line:
  install_year, year_built   as recorded (NaN if blank)
  street_rate                smoothed lead rate among VERIFIED lines on the same street
                             (out-of-fold for training rows so a line never sees its own label)
  street_n                   how many verified lines that street rate rests on

The school flag is deliberately NOT a feature: it does not make a pipe more likely to be lead,
it raises the consequence of a miss. Exposure-based prioritisation belongs to the engine/UI.
"""

from __future__ import annotations

import numpy as np

from ..schemas import Material, ServiceLine
from .config import cfg

FEATURES = ["install_year", "year_built", "street_rate", "street_n"]
SMOOTHING = cfg().training.street_smoothing.value  # pseudo-count pulling a thin street toward the overall rate
N_FOLDS = cfg().training.street_folds.value

StreetStats = dict[str, tuple[int, int]]  # street -> (n_lead, n_verified)


def street_of(address: str) -> str:
    """'123 Maple St' -> 'maple st'. Falls back to the whole lowercased address."""
    parts = address.strip().lower().split()
    if len(parts) > 1 and parts[0].isdigit():
        parts = parts[1:]
    return " ".join(parts)


def label_of(line: ServiceLine) -> int | None:
    """1 if either side is lead or galvanized-requiring-replacement, 0 if both known non-lead,
    None if not verified or material unknown (not usable as a label)."""
    if not line.verified:
        return None
    sides = {line.utility_side, line.customer_side}
    if Material.UNKNOWN in sides:
        return None
    return int(bool(sides & {Material.LEAD, Material.GRR}))


def is_unknown(line: ServiceLine) -> bool:
    return Material.UNKNOWN in (line.utility_side, line.customer_side)


def street_stats(lines: list[ServiceLine], y: np.ndarray) -> StreetStats:
    stats: dict[str, list[int]] = {}
    for line, yi in zip(lines, y):
        s = stats.setdefault(street_of(line.address), [0, 0])
        s[0] += int(yi)
        s[1] += 1
    return {k: (v[0], v[1]) for k, v in stats.items()}


def _rate(stats: StreetStats, street: str, prior: float) -> tuple[float, int]:
    pos, n = stats.get(street, (0, 0))
    return (pos + SMOOTHING * prior) / (n + SMOOTHING), n


def build_matrix(lines: list[ServiceLine], stats: StreetStats, prior: float) -> np.ndarray:
    X = np.full((len(lines), len(FEATURES)), np.nan)
    for i, ln in enumerate(lines):
        X[i, 0] = ln.install_year if ln.install_year is not None else np.nan
        X[i, 1] = ln.year_built if ln.year_built is not None else np.nan
        X[i, 2], X[i, 3] = _rate(stats, street_of(ln.address), prior)
    return X


def build_train_matrix(lines: list[ServiceLine], y: np.ndarray, seed: int) -> np.ndarray:
    """Training matrix with out-of-fold street features (leak-free target encoding)."""
    rng = np.random.default_rng(seed)
    folds = rng.integers(0, N_FOLDS, len(lines))
    X = np.full((len(lines), len(FEATURES)), np.nan)
    for f in range(N_FOLDS):
        tr, te = folds != f, folds == f
        tr_lines = [ln for ln, m in zip(lines, tr) if m]
        stats = street_stats(tr_lines, y[tr])
        prior = float(y[tr].mean())
        X[te] = build_matrix([ln for ln, m in zip(lines, te) if m], stats, prior)
    return X


def missing_inputs(line: ServiceLine) -> list[str]:
    """Which of the primary inputs are blank for this line (drives interval widening)."""
    out = []
    if line.install_year is None:
        out.append("install_year")
    if line.year_built is None:
        out.append("year_built")
    return out
