"""Evaluation of the risk model on REAL recorded materials (City of Norfolk VA LCRI inventory, Socrata 62wx-9fci).

Design. Take lines whose material is recorded on both sides. The label is 1 when either side is lead or
galvanized requiring replacement (the engine's worst-of-two-sides rule), else 0. Hide the material and rank
the lines using only what the model sees: install year, year built (blank in this dataset) and the street
context features. Compare with an oldest-first baseline and a seeded random baseline.

Scopes
  all_known            every line with a recorded material on both sides
  independent_basis    the subset where neither side was set by "Predictive Model" or by "Installation date
                       after lead ban". Those two bases are circular for this test: the first is itself a
                       model and the second is a rule on install year, which is a feature here.

Models
  synthetic_transfer   the shipped model, trained on synthetic data only, applied unchanged to real lines
  retrained_real       a model refit on a street-grouped TRAIN split of real lines and scored on the held-out
                       streets (no street appears on both sides of the split)

Uncertainty: 95 percent percentile intervals from a bootstrap that resamples whole streets (lines on one street
are not independent). Everything is seeded. Run: python -m lcri_ready.model.realeval
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path
from datetime import date
from typing import Any

import numpy as np
from sklearn.metrics import roc_auc_score

from ..schemas import Material, ServiceLine
from . import features as F
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression

from .config import cfg
from .train import Bundle, baseline_year

DATASET_ID = "norfolk-va-lcri-inventory"
SEED = 20261211
N_BOOT = 400
TOP_FRACTIONS = (0.10, 0.20)
HOLDOUT_FRACTION = 0.30
CIRCULAR_BASES = {"Predictive Model", "Installation date after lead ban"}
MIN_TRAIN = 200  # below this a retrained model is not attempted

BASIS = (
    "Recorded materials in the City of Norfolk LCRI inventory (data.norfolk.gov 62wx-9fci). "
    "Material is hidden and the model ranks lines from install year and street context only."
)
CAVEATS = [
    "The label is an inventory record, not a verified test. No line here was confirmed by this evaluation.",
    "The known subset is not a random sample of all lines. Records were made where evidence existed.",
    "Many records were set by a predictive model or by a rule on install date after the lead ban. "
    "Those are circular against an install-year feature, so the independent_basis scope drops them.",
    "Norfolk does not publish year built, so that input is blank for every line here.",
    "One city only. Nothing here shows the model transfers to another utility.",
    "Intervals resample whole streets and reflect sampling noise only, not label error.",
]

_SRC = re.compile(r"utility side: (.*?)\. customer side: (.*?)\)$")


def _bases(line: ServiceLine) -> tuple[str, str]:
    m = _SRC.search(line.source or "")
    return (m.group(1), m.group(2)) if m else ("not stated", "not stated")


def label(line: ServiceLine) -> int | None:
    """1 if either side is lead or GRR, 0 if both sides recorded non-lead, None if either side unknown."""
    sides = {line.utility_side, line.customer_side}
    if Material.UNKNOWN in sides:
        return None
    return int(bool(sides & {Material.LEAD, Material.GRR}))


def is_independent(line: ServiceLine) -> bool:
    return not (set(_bases(line)) & CIRCULAR_BASES)


def _hidden(line: ServiceLine) -> ServiceLine:
    return line.model_copy(update={"utility_side": Material.UNKNOWN, "customer_side": Material.UNKNOWN})


# ---- metrics ----------------------------------------------------------------------------------

def _metrics(y: np.ndarray, s: np.ndarray, tie: np.ndarray) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    out["auc"] = float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else None
    order = np.lexsort((tie, -s))  # primary: score descending, secondary: seeded random tie-break
    for f in TOP_FRACTIONS:
        k = max(1, int(f * len(y)))
        out[f"precision_top_{int(f * 100)}"] = float(y[order[:k]].mean())
    return out


def _ci(streets: np.ndarray, y: np.ndarray, scores: dict[str, np.ndarray], tie: np.ndarray, rng) -> dict:
    uniq, inv = np.unique(streets, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(uniq))]
    keys = list(_metrics(y, scores[next(iter(scores))], tie))
    draws: dict[str, dict[str, list[float]]] = {n: {k: [] for k in keys} for n in scores}
    for _ in range(N_BOOT):
        pick = rng.integers(0, len(groups), len(groups))
        idx = np.concatenate([groups[g] for g in pick])
        yb = y[idx]
        if not 0 < yb.sum() < len(yb):
            continue
        for n, s in scores.items():
            for k, v in _metrics(yb, s[idx], tie[idx]).items():
                if v is not None:
                    draws[n][k].append(v)
    return {n: {k: ([round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)] if v else None)
                for k, v in d.items()} for n, d in draws.items()}


def _round(m: dict) -> dict:
    return {k: (None if v is None else round(v, 4)) for k, v in m.items()}


# ---- retraining on real lines -----------------------------------------------------------------

class _Cols:
    """Fits a member on the columns that carry any value. Norfolk has no year built, so that column is all blank
    and the boosting model cannot bin it. The wrapper drops blank columns for fit and predict and nothing else."""

    def __init__(self, inner, cols):
        self.inner, self.cols = inner, cols

    def predict_proba(self, X):
        return self.inner.predict_proba(X[:, self.cols])


def fit_real(lines: list[ServiceLine], y: np.ndarray, seed: int) -> Bundle:
    """Same recipe as train.fit_bundle (bootstrap ensemble, isotonic calibration on a held-back part) with blank
    feature columns dropped."""
    T = cfg().training
    rng = np.random.default_rng(seed)
    is_cal = rng.random(len(lines)) < T.calibration_fraction.value
    fit_l = [ln for ln, c in zip(lines, is_cal) if not c]
    cal_l = [ln for ln, c in zip(lines, is_cal) if c]
    y_fit, y_cal = y[~is_cal], y[is_cal]
    X_fit = F.build_train_matrix(fit_l, y_fit, seed)
    stats, prior = F.street_stats(fit_l, y_fit), float(y_fit.mean())
    cols = [j for j in range(X_fit.shape[1]) if not np.isnan(X_fit[:, j]).all()]
    members = []
    for b in range(T.n_members.value):
        idx = rng.integers(0, len(fit_l), len(fit_l))
        m = HistGradientBoostingClassifier(max_iter=T.max_iter.value, max_depth=T.max_depth.value,
                                           learning_rate=T.learning_rate.value, random_state=seed + b)
        members.append(_Cols(m.fit(X_fit[idx][:, cols], y_fit[idx]), cols))
    X_cal = F.build_matrix(cal_l, stats, prior)
    raw_cal = np.mean([m.predict_proba(X_cal)[:, 1] for m in members], axis=0)
    cal = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(raw_cal, y_cal)
    bg = X_fit[rng.choice(len(fit_l), size=min(T.background_size.value, len(fit_l)), replace=False)]
    return Bundle(members, cal, stats, prior, bg, notice="Retrained on real Norfolk lines for evaluation only.")


# ---- split and score --------------------------------------------------------------------------

def _street_holdout(streets: list[str], rng: np.random.Generator) -> np.ndarray:
    uniq = sorted(set(streets))
    chosen = set(rng.permutation(uniq)[: max(1, int(HOLDOUT_FRACTION * len(uniq)))].tolist())
    return np.array([s in chosen for s in streets])


def _model_scores(bundle: Bundle, lines: list[ServiceLine]) -> np.ndarray:
    from . import score_matrix  # local import: the package __init__ owns score_matrix
    hidden = [_hidden(ln) for ln in lines]
    X = F.build_matrix(hidden, bundle.stats, bundle.prior)
    res = {r.line_id: r.p_lead for r in score_matrix(hidden, X, bundle, explain=False)}
    return np.array([res[ln.line_id] for ln in lines])


def evaluate_lines(lines: list[ServiceLine], seed: int = SEED, shipped: Bundle | None = None) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    known = [ln for ln in lines if label(ln) is not None]
    out: dict[str, Any] = {"n_lines": len(lines), "n_known": len(known)}
    if len(known) < 4:
        return {**out, "splits": {}, "metrics": {}, "ci": {}, "note": "Too few known lines to evaluate."}
    if shipped is None:
        from . import _load
        shipped = _load(None)

    y = np.array([label(ln) for ln in known])
    streets = np.array([F.street_of(ln.address) for ln in known])
    indep = np.array([is_independent(ln) for ln in known])
    held = _street_holdout(list(streets), rng)
    tie = rng.random(len(known))
    base = -baseline_year(known)
    rand = rng.random(len(known))
    transfer = _model_scores(shipped, known)

    retrained: np.ndarray | None = None
    retrain_note = None
    tr = ~held
    if tr.sum() >= MIN_TRAIN and len(set(y[tr].tolist())) == 2:
        tr_lines = [ln for ln, m in zip(known, tr) if m]
        b = fit_real(tr_lines, y[tr], seed)
        retrained = _model_scores(b, known)  # only held-out rows are ever reported
    else:
        retrain_note = f"Not retrained: fewer than {MIN_TRAIN} training lines or one class only."

    scopes = {
        "all_known_street_holdout": held,
        "independent_basis_street_holdout": held & indep,
        "all_known_full": np.ones(len(known), bool),
        "independent_basis_full": indep,
    }
    splits: dict[str, Any] = {}
    metrics: dict[str, Any] = {"model": {"synthetic_transfer": {}, "retrained_real": {}}, "oldest_first": {}, "random": {}}
    ci: dict[str, Any] = {"model": {"synthetic_transfer": {}, "retrained_real": {}}, "oldest_first": {}, "random": {}}
    for name, m in scopes.items():
        if m.sum() < 4 or not 0 < y[m].sum() < m.sum():
            splits[name] = {"n_test": int(m.sum()), "note": "Too few lines or one class only. Not scored."}
            continue
        is_holdout = name.endswith("street_holdout")
        splits[name] = {
            "n_test": int(m.sum()), "n_lead_or_grr": int(y[m].sum()), "prevalence": round(float(y[m].mean()), 4),
            "n_streets": int(len(set(streets[m].tolist()))),
            "description": ("held-out streets, none seen in training by the retrained model" if is_holdout
                            else "all such lines. The shipped model never trained on any of them")
            + (", independent evidence only" if "independent" in name else ""),
        }
        sc = {"synthetic_transfer": transfer[m], "oldest_first": base[m], "random": rand[m]}
        if retrained is not None and is_holdout:
            sc["retrained_real"] = retrained[m]
        ym, tm = y[m], tie[m]
        boot = _ci(streets[m], ym, sc, tm, np.random.default_rng(seed + 1))
        for n, s in sc.items():
            mm, cc = _round(_metrics(ym, s, tm)), boot[n]
            if n in ("synthetic_transfer", "retrained_real"):
                metrics["model"][n][name], ci["model"][n][name] = mm, cc
            else:
                metrics[n][name], ci[n][name] = mm, cc
    if retrain_note:
        metrics["model"]["retrained_real"] = {"note": retrain_note}
    out.update(splits=splits, metrics=metrics, ci=ci, n_train_retrained=int(tr.sum()),
               ci_method=f"{N_BOOT} street-level bootstrap draws, 95 percent percentile interval", seed=seed)
    return out


# ---- entry points -----------------------------------------------------------------------------

def compute(rows: list[dict[str, Any]] | None = None, as_of: date | None = None, seed: int = SEED) -> dict[str, Any]:
    """Evaluate on the cached Norfolk rows (or on rows passed in). Raises SourceUnreachable with no cache and no network."""
    from ..data import datasets
    from ..data.loaders.socrata import map_rows
    ds = datasets.get_dataset(DATASET_ID)
    if rows is None:
        rows, _, _, _ = datasets.download_rows(ds)
    lines, unmapped, _ = map_rows(rows, ds)
    res = evaluate_lines(lines, seed)
    from . import real_train
    try:
        tuned = real_train.run(lines, seed)
    except Exception as e:  # never hide the older results because the new model failed
        tuned = {"note": f"The tuned real-data model could not be evaluated: {type(e).__name__}: {e}"}
    res["tuned_real_model"] = tuned
    return {"basis": BASIS, "dataset": DATASET_ID, "rows_unmapped": len(unmapped), **res,
            "caveats": CAVEATS, "as_of": (as_of or date.today()).isoformat()}


_LOCK = threading.Lock()
_CACHE: dict[str, Any] = {}
_STATE: dict[str, Any] = {"status": "idle", "started_at": None, "error": None}
CACHE_FILE = "lcri_evaluation.json"


def _disk_path() -> Path:
    from .. import settings
    return settings.cache_dir() / CACHE_FILE


def _disk_read() -> dict[str, Any] | None:
    """The saved result if it is younger than the cache TTL. Anything unreadable counts as absent."""
    from .. import settings
    try:
        doc = json.loads(_disk_path().read_text(encoding="utf-8"))
        if time.time() - float(doc["computed_at"]) > settings.cache_ttl_seconds():
            return None
        return doc["result"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def _disk_write(result: dict[str, Any]) -> None:
    try:
        p = _disk_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"computed_at": time.time(), "result": result}), encoding="utf-8")
    except OSError:
        pass  # a failed cache write only costs a recompute


def peek() -> dict[str, Any] | None:
    """The result if memory or the disk cache has a fresh one. Never computes."""
    with _LOCK:
        if "v" in _CACHE:
            return _CACHE["v"]
    got = _disk_read()
    if got is not None:
        with _LOCK:
            _CACHE["v"] = got
    return got


def status() -> dict[str, Any]:
    with _LOCK:
        return dict(_STATE)


def _compute_and_store() -> dict[str, Any]:
    res = compute()
    with _LOCK:
        _CACHE["v"] = res
    _disk_write(res)
    return res


def cached(refresh: bool = False) -> dict[str, Any]:
    if not refresh:
        got = peek()
        if got is not None:
            return got
    with _LOCK:
        _STATE.update(status="computing", started_at=time.time(), error=None)
    try:
        res = _compute_and_store()
    except Exception as e:
        with _LOCK:
            _STATE.update(status="failed", error=f"{type(e).__name__}: {e}")
        raise
    with _LOCK:
        _STATE.update(status="ready")
    return res


def start_background() -> bool:
    """Compute in a daemon thread unless a fresh result exists or one is already running. True if a thread started."""
    if peek() is not None:
        with _LOCK:
            _STATE.update(status="ready")
        return False
    with _LOCK:
        if _STATE["status"] == "computing":
            return False
        _STATE.update(status="computing", started_at=time.time(), error=None)

    def work() -> None:
        try:
            _compute_and_store()
            with _LOCK:
                _STATE.update(status="ready")
        except Exception as e:  # reported through status(), the next request will retry
            with _LOCK:
                _STATE.update(status="failed", error=f"{type(e).__name__}: {e}")

    threading.Thread(target=work, name="lcri-eval", daemon=True).start()
    return True


if __name__ == "__main__":
    import sys
    sys.stdout.write(json.dumps(compute(), indent=2) + "\n")
