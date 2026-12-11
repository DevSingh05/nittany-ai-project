"""Training and honest evaluation on SYNTHETIC data.

Reproduce every number in docs/model-card.md with:

    python -m lcri_ready.model [output_path]

Model: a bootstrap ensemble of histogram gradient boosting classifiers (scikit-learn), averaged,
then calibrated with isotonic regression on a held-out calibration split. The ensemble spread
(10th to 90th percentile of members, pushed through the same calibration map) is the uncertainty
interval. It captures model variance only; it does NOT capture selection bias (see the
experiment below), and the interval is widened further for lines with blank inputs in score().
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.metrics import brier_score_loss, roc_auc_score

from ..schemas import Inventory, ServiceLine
from . import features as F
from .config import cfg
from .synthetic import make_synthetic_inventory

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "data" / "risk_model.joblib"
_T = cfg().training  # all training choices live in model/config.json
N_MEMBERS = _T.n_members.value
INTERVAL_QUANTILES = tuple(_T.interval_quantiles.value)
TOP_FRACTION = _T.top_fraction.value  # "precision at top-k": k is this share of the evaluated lines
BASELINE_RULE_YEAR = _T.baseline_rule_year.value  # baseline: "everything installed before this year is lead"
BASELINE_MISSING_YEAR = _T.baseline_missing_year.value  # baseline's guess when both years are blank
SYNTHETIC_NOTICE = "SYNTHETIC DATA with a known answer. Not evidence about any real utility."


@dataclass
class Bundle:
    members: list
    calibrator: IsotonicRegression
    stats: F.StreetStats
    prior: float
    background: np.ndarray  # reference rows used for per-line factor attribution
    notice: str = SYNTHETIC_NOTICE

    def raw_mean(self, X: np.ndarray) -> np.ndarray:
        """Uncalibrated ensemble mean. Used only to break ties on isotonic plateaus when ranking."""
        return np.mean([m.predict_proba(X)[:, 1] for m in self.members], axis=0)

    def predict(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Calibrated (mean, low, high) probability of lead."""
        raw = np.stack([m.predict_proba(X)[:, 1] for m in self.members])
        cal = lambda a: self.calibrator.predict(a)  # noqa: E731
        lo, hi = np.percentile(raw, INTERVAL_QUANTILES, axis=0)
        return cal(raw.mean(axis=0)), cal(lo), cal(hi)


def fit_bundle(lines: list[ServiceLine], y: np.ndarray, seed: int) -> Bundle:
    """Fit on labelled lines (75% fit, 25% calibration)."""
    rng = np.random.default_rng(seed)
    is_cal = rng.random(len(lines)) < _T.calibration_fraction.value
    fit_l = [ln for ln, c in zip(lines, is_cal) if not c]
    cal_l = [ln for ln, c in zip(lines, is_cal) if c]
    y_fit, y_cal = y[~is_cal], y[is_cal]

    X_fit = F.build_train_matrix(fit_l, y_fit, seed)
    stats = F.street_stats(fit_l, y_fit)
    prior = float(y_fit.mean())
    members = []
    for b in range(N_MEMBERS):
        idx = rng.integers(0, len(fit_l), len(fit_l))  # bootstrap resample
        m = HistGradientBoostingClassifier(max_iter=_T.max_iter.value, max_depth=_T.max_depth.value,
                                           learning_rate=_T.learning_rate.value,
                                           random_state=seed + b)
        members.append(m.fit(X_fit[idx], y_fit[idx]))
    X_cal = F.build_matrix(cal_l, stats, prior)
    raw_cal = np.mean([m.predict_proba(X_cal)[:, 1] for m in members], axis=0)
    calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(raw_cal, y_cal)
    background = X_fit[rng.choice(len(fit_l), size=min(_T.background_size.value, len(fit_l)), replace=False)]
    return Bundle(members, calibrator, stats, prior, background)


# ---- metrics -------------------------------------------------------------------------------

def baseline_year(lines: list[ServiceLine]) -> np.ndarray:
    out = []
    for ln in lines:
        y = ln.install_year if ln.install_year is not None else ln.year_built
        out.append(BASELINE_MISSING_YEAR if y is None else y)
    return np.array(out, dtype=float)


def precision_at_k(y: np.ndarray, score: np.ndarray, k: int) -> float:
    return float(y[np.argsort(-score, kind="stable")[:k]].mean())


def ece(y: np.ndarray, p: np.ndarray, bins: int = _T.ece_bins.value) -> float:
    """Expected calibration error with equal-width bins."""
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    total = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            total += m.mean() * abs(y[m].mean() - p[m].mean())
    return float(total)


def _auc(y: np.ndarray, s: np.ndarray) -> float | None:
    """AUC, or None when only one class is present (undefined, reported honestly)."""
    return round(float(roc_auc_score(y, s)), 4) if len(set(y.tolist())) == 2 else None


def evaluate(bundle: Bundle, lines: list[ServiceLine], y: np.ndarray) -> dict:
    X = F.build_matrix(lines, bundle.stats, bundle.prior)
    p, lo, hi = bundle.predict(X)
    k = max(1, int(TOP_FRACTION * len(lines)))
    base = -baseline_year(lines)  # older => higher score
    rule = (baseline_year(lines) < BASELINE_RULE_YEAR).astype(int)
    tp = int((rule & y).sum())
    return {
        "n": len(lines),
        "lead_rate": round(float(y.mean()), 4),
        "mean_predicted": round(float(p.mean()), 4),
        "auc": _auc(y, p),
        "auc_baseline_oldest_first": _auc(y, base),
        "k": k,
        "precision_at_k": round(precision_at_k(y, p, k), 4),
        "precision_at_k_baseline": round(precision_at_k(y, base, k), 4),
        "precision_at_k_random": round(float(y.mean()), 4),
        "ece": round(ece(y, p), 4),
        "brier": round(float(brier_score_loss(y, p)), 4),
        "baseline_rule_pre1950_precision": round(tp / max(1, int(rule.sum())), 4),
        "baseline_rule_pre1950_recall": round(tp / max(1, int(y.sum())), 4),
        "mean_interval_width": round(float((hi - lo).mean()), 4),
    }


def selection_bias_experiment(inv: Inventory, truth: dict[str, bool], seed: int) -> dict:
    """Train on the biased 'verified' subset, test on the unverified remainder (truth known only
    because the data is synthetic). Compare with a model trained on a RANDOM sample of the same
    size, and with the in-distribution held-out verified score."""
    lines = inv.lines
    y_all = np.array([int(truth[ln.line_id]) for ln in lines])
    ver = np.array([ln.verified for ln in lines])
    rng = np.random.default_rng(seed + 101)

    ver_idx = np.flatnonzero(ver)
    held = rng.random(len(ver_idx)) < _T.held_out_fraction.value
    train_idx, test_idx = ver_idx[~held], ver_idx[held]
    sel = lambda idx: [lines[i] for i in idx]  # noqa: E731

    biased = fit_bundle(sel(train_idx), y_all[train_idx], seed)
    rand_idx = rng.choice(len(lines), size=len(train_idx), replace=False)
    random_b = fit_bundle(sel(rand_idx), y_all[rand_idx], seed)

    unver = np.setdiff1d(np.flatnonzero(~ver), rand_idx)  # unverified and not in random sample
    in_dist = evaluate(biased, sel(test_idx), y_all[test_idx])
    on_unver = evaluate(biased, sel(unver), y_all[unver])
    rand_on_unver = evaluate(random_b, sel(unver), y_all[unver])
    # Mechanism: streets with no verified training line at all (the crew never went there).
    cold = np.array([biased.stats.get(F.street_of(lines[i].address), (0, 0))[1] == 0 for i in unver])
    cold_eval = evaluate(biased, sel(unver[cold]), y_all[unver[cold]]) if cold.sum() > 30 else None
    warm_eval = evaluate(biased, sel(unver[~cold]), y_all[unver[~cold]])
    return {
        "unverified_on_streets_with_no_verified_lines": cold_eval,
        "unverified_on_streets_with_verified_lines": warm_eval,
        "train_lines_biased_verified": int(len(train_idx)),
        "unverified_eval_lines": int(len(unver)),
        "verified_lead_rate": round(float(y_all[ver_idx].mean()), 4),
        "unverified_lead_rate": round(float(y_all[~ver].mean()), 4),
        "biased_model_on_held_out_verified": in_dist,
        "biased_model_on_unverified": on_unver,
        "random_sample_model_on_unverified": rand_on_unver,
        "auc_gap_verified_minus_unverified": round(in_dist["auc"] - on_unver["auc"], 4),
        "auc_cost_of_bias_random_minus_biased_on_unverified": round(
            rand_on_unver["auc"] - on_unver["auc"], 4),
        "precision_at_k_cost_of_bias_random_minus_biased": round(
            rand_on_unver["precision_at_k"] - on_unver["precision_at_k"], 4),
        "precision_at_k_gap": round(in_dist["precision_at_k"] - on_unver["precision_at_k"], 4),
        "ece_gap_unverified_minus_verified": round(on_unver["ece"] - in_dist["ece"], 4),
        "mean_prediction_error_on_unverified": round(
            on_unver["mean_predicted"] - on_unver["lead_rate"], 4),
        "note": "Gaps are measured only because synthetic truth exists. Real utilities cannot "
                "measure them without excavating the unverified lines.",
    }


def train_and_save(path: str | Path = DEFAULT_PATH, n: int = _T.default_n_lines.value, seed: int = _T.default_seed.value) -> dict:
    """Train on the verified lines of a synthetic inventory, save the model, return metrics."""
    inv, truth = make_synthetic_inventory(n, seed)
    lines = inv.lines
    ver_idx = [i for i, ln in enumerate(lines) if F.label_of(ln) is not None]
    y_ver = np.array([F.label_of(lines[i]) for i in ver_idx])
    rng = np.random.default_rng(seed + 7)
    held = rng.random(len(ver_idx)) < _T.held_out_fraction.value
    fit_lines = [lines[i] for i, h in zip(ver_idx, held) if not h]
    test_lines = [lines[i] for i, h in zip(ver_idx, held) if h]
    bundle = fit_bundle(fit_lines, y_ver[~held], seed)
    metrics = {
        "data": SYNTHETIC_NOTICE,
        "seed": seed,
        "n_lines": n,
        "n_verified": len(ver_idx),
        "n_unknown": sum(F.is_unknown(ln) for ln in lines),
        "held_out_verified": evaluate(bundle, test_lines, y_ver[held]),
        "selection_bias": selection_bias_experiment(inv, truth, seed),
    }
    # Final saved model: refit on all verified lines (same recipe), so scoring uses all labels.
    final = fit_bundle([lines[i] for i in ver_idx], y_ver, seed)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(final, path, compress=3)
    metrics["model_path"] = str(path.name)
    metrics["model_bytes"] = path.stat().st_size
    return metrics

