"""Risk model trained on RECORDED Norfolk VA labels. Norfolk specific. Ranks unknown lines, never classifies one.

Label: 1 when either side is lead or galvanized requiring replacement, else 0 (the engine's worst-of-two-sides rule).
Materials are hidden. Only inputs that exist for an UNKNOWN line are used: install year, position (lat, lon),
house number and parity, and neighbourhood statistics taken from labelled TRAINING lines on OTHER streets.

Training labels are the independent basis only (labels not set by "Predictive Model" and not by the install date
after the ban rule), because those two are circular against an install year feature.

No-leak rules
  * the test split is a set of whole streets, drawn first with its own seed, and never read while tuning
  * a neighbourhood feature never uses the row's own label and never uses any line on the row's own street. For a
    training row that is the same condition a test row faces (the test street is absent from the reference set)
  * model choice and calibration choice use grouped (by street) cross validation on TRAIN streets only. The
    neighbourhood features are rebuilt inside each fold from that fold's training part
  * the test split is scored exactly once, by `run`

Run: python -m lcri_ready.model.real_train   (downloads or reads the cached Norfolk file, trains, saves the bundle)
"""
from __future__ import annotations

import json
import re
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from scipy.spatial import cKDTree
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

from .. import settings
from ..schemas import ServiceLine
from . import features as F
from .realeval import is_independent, label

SPLIT_SEED = 20261240  # drawn before anything else. A fresh split: an earlier exploratory split was looked at once and retired
SEED = 20261211
TEST_FRACTION = 0.30
N_FOLDS = 5
N_BOOT = 400
KS = (8, 25)
QUERY = 200
RADIUS_KM = 0.5
LEAD_Q = 60
SMOOTH = 5.0
KM_LAT = 111.19
MODEL_FILE = "risk_model_norfolk.joblib"
FEATURES = ["install_year", "lat", "lon", "house_no", "parity", "rate_k8", "rate_k25", "dist_k25", "nn_lead_km",
            "rate_r500m", "nbr_year_k25"]
BASIS = ("Model trained on recorded City of Norfolk VA service line materials (independent evidence only). "
         "It is Norfolk specific and says nothing about any other utility. It ranks lines for inspection "
         "and is not a finding about any line.")
_NUM = re.compile(r"^\s*(\d+)")


def model_path() -> Path:
    return settings.model_path().parent / MODEL_FILE


def year_of(ln: ServiceLine) -> float:
    return float(ln.install_year) if ln.install_year is not None else np.nan


def house_no(ln: ServiceLine) -> float:
    m = _NUM.match(ln.address or "")
    return float(m.group(1)) if m else np.nan


@dataclass
class Ref:
    """Labelled reference lines the neighbourhood features look up. Only TRAIN lines ever go in."""
    xy: np.ndarray
    street: np.ndarray
    y: np.ndarray
    year: np.ndarray
    lat0: float
    prior: float
    _tree: Any = field(default=None, repr=False)
    _lead_tree: Any = field(default=None, repr=False)
    _lead_street: Any = field(default=None, repr=False)

    def trees(self):
        if self._tree is None:
            self._tree = cKDTree(self.xy)
            lead = self.y == 1
            self._lead_tree = cKDTree(self.xy[lead]) if lead.any() else None
            self._lead_street = self.street[lead]
        return self._tree, self._lead_tree, self._lead_street

    def __getstate__(self):
        d = dict(self.__dict__)
        d["_tree"] = d["_lead_tree"] = None
        return d


def _xy(lat: np.ndarray, lon: np.ndarray, lat0: float) -> np.ndarray:
    return np.column_stack([lat * KM_LAT, lon * KM_LAT * np.cos(np.radians(lat0))])


def make_ref(lines: list[ServiceLine], y: np.ndarray) -> Ref:
    lat = np.array([ln.lat for ln in lines], float)
    lon = np.array([ln.lon for ln in lines], float)
    lat0 = float(np.mean(lat))
    return Ref(_xy(lat, lon, lat0), np.array([F.street_of(ln.address) for ln in lines]), np.asarray(y, int),
               np.array([year_of(ln) for ln in lines]), lat0, float(np.mean(y)))


def build(lines: list[ServiceLine], ref: Ref) -> np.ndarray:
    """Feature matrix for `lines`. Neighbour statistics come from `ref` and skip any ref line on the row's own street."""
    n = len(lines)
    X = np.full((n, len(FEATURES)), np.nan)
    hn = np.array([house_no(ln) for ln in lines])
    X[:, 0] = [year_of(ln) for ln in lines]
    X[:, 3] = hn
    X[:, 4] = np.where(np.isnan(hn), np.nan, hn % 2)
    ok = np.array([ln.lat is not None and ln.lon is not None for ln in lines])
    if not ok.any() or len(ref.y) == 0:
        return X
    lat = np.array([ln.lat if o else np.nan for ln, o in zip(lines, ok)], float)
    lon = np.array([ln.lon if o else np.nan for ln, o in zip(lines, ok)], float)
    X[:, 1], X[:, 2] = lat, lon
    xy = _xy(lat[ok], lon[ok], ref.lat0)
    own = np.array([F.street_of(ln.address) for ln, o in zip(lines, ok) if o])
    tree, lead_tree, lead_street = ref.trees()
    q = min(QUERY, len(ref.y))
    d, idx = tree.query(xy, k=q)
    d, idx = d.reshape(len(xy), q), idx.reshape(len(xy), q)
    valid = ref.street[idx] != own[:, None]
    cum = valid.cumsum(axis=1)
    cols = np.full((len(xy), len(FEATURES) - 5), np.nan)
    yy, yr = ref.y[idx], ref.year[idx]
    for c, k in zip((0, 1), KS):
        sel = valid & (cum <= k)
        cnt = sel.sum(1)
        cols[:, c] = (np.where(sel, yy, 0).sum(1) + SMOOTH * ref.prior) / (cnt + SMOOTH)
    sel = valid & (cum <= KS[1])
    cnt = sel.sum(1)
    cols[:, 2] = np.where(cnt > 0, np.where(sel, d, 0).sum(1) / np.maximum(cnt, 1), np.nan)
    if lead_tree is not None:
        ql = min(LEAD_Q, lead_tree.n)
        dl, il = lead_tree.query(xy, k=ql)
        dl, il = dl.reshape(len(xy), ql), il.reshape(len(xy), ql)
        v = lead_street[il] != own[:, None]
        first = np.where(v.any(1), np.argmax(v, axis=1), -1)
        cols[:, 3] = np.where(first >= 0, dl[np.arange(len(xy)), np.maximum(first, 0)], np.nan)
    balls = tree.query_ball_point(xy, r=RADIUS_KM)
    own_ix = own
    for r_i, b in enumerate(balls):
        b = np.asarray(b, int)
        b = b[ref.street[b] != own_ix[r_i]] if len(b) else b
        cols[r_i, 4] = (ref.y[b].sum() + SMOOTH * ref.prior) / (len(b) + SMOOTH)
    sy = np.where(sel & ~np.isnan(yr), yr, np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        cols[:, 5] = np.nanmean(sy, axis=1)
    X[np.flatnonzero(ok), 5:] = cols
    return X


# ---- members ---------------------------------------------------------------------------------

def _lr_design(X: np.ndarray, med: np.ndarray) -> np.ndarray:
    yr = X[:, 0]
    pieces = [np.isnan(yr), yr < 1930, (yr >= 1930) & (yr < 1960), (yr >= 1960) & (yr < 1987), yr >= 1987]
    base = np.where(np.isnan(X), med, X)
    base[:, 3] = np.log1p(base[:, 3])  # house number
    base[:, 7] = np.log1p(base[:, 7])  # nearest lead distance
    base[:, 8] = np.log1p(base[:, 8])
    return np.column_stack([base] + [p.astype(float) for p in pieces]
                           + [base[:, 5] * (yr < 1960), base[:, 6] * (yr < 1960)])


class Member:
    """One fitted learner on FEATURES. kind is 'hgb' or 'lr'. Predicts an uncalibrated probability."""

    def __init__(self, kind: str, params: dict, seed: int):
        self.kind, self.params, self.seed = kind, dict(params), seed
        self.keep = self.params.pop("keep", None)  # column subset for the boosting member, install year first

    def fit(self, X: np.ndarray, y: np.ndarray) -> "Member":
        if self.kind == "hgb":
            if self.keep is not None:
                X = X[:, self.keep]
            mono = [0] * X.shape[1]
            mono[0] = -1  # newer install, lower probability of lead. Install year is the only constrained input
            self.m = HistGradientBoostingClassifier(monotonic_cst=mono, random_state=self.seed, **self.params).fit(X, y)
        else:
            self.med = np.nanmedian(np.where(np.isnan(X).all(0), 0.0, X), axis=0)
            self.med = np.nan_to_num(self.med)
            Z = _lr_design(X, self.med)
            self.sc = StandardScaler().fit(Z)
            self.m = LogisticRegression(max_iter=2000, random_state=self.seed, **self.params).fit(self.sc.transform(Z), y)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        if self.kind == "hgb":
            return self.m.predict_proba(X if self.keep is None else X[:, self.keep])[:, 1]
        return self.m.predict_proba(self.sc.transform(_lr_design(X, self.med)))[:, 1]


CANDIDATES: dict[str, list[tuple[str, dict]]] = {
    "hgb_a": [("hgb", dict(max_iter=150, max_depth=3, learning_rate=0.05, min_samples_leaf=40))],
    "hgb_b": [("hgb", dict(max_iter=300, max_depth=4, learning_rate=0.03, min_samples_leaf=60, l2_regularization=1.0))],
    # no raw position: lat, lon and house number let a tree memorise a street, which does not carry to new streets
    "hgb_c": [("hgb", dict(max_iter=150, max_depth=3, learning_rate=0.05, min_samples_leaf=80, l2_regularization=2.0,
                           keep=[0, 4, 5, 6, 7, 8, 9, 10]))],
    "lr_c01": [("lr", dict(C=0.1))],
    "lr_c1": [("lr", dict(C=1.0))],
    "blend_a_c01": [("hgb", dict(max_iter=150, max_depth=3, learning_rate=0.05, min_samples_leaf=40)), ("lr", dict(C=0.1))],
    "blend_c_c01": [("hgb", dict(max_iter=150, max_depth=3, learning_rate=0.05, min_samples_leaf=80, l2_regularization=2.0,
                                 keep=[0, 4, 5, 6, 7, 8, 9, 10])), ("lr", dict(C=0.1))],
    "blend_b_c01": [("hgb", dict(max_iter=300, max_depth=4, learning_rate=0.03, min_samples_leaf=60, l2_regularization=1.0)),
                    ("lr", dict(C=0.1))],
}


def _fit_cand(name: str, X: np.ndarray, y: np.ndarray, seed: int) -> list[Member]:
    return [Member(k, p, seed).fit(X, y) for k, p in CANDIDATES[name]]


def _pred(members: list[Member], X: np.ndarray) -> np.ndarray:
    return np.mean([m.predict(X) for m in members], axis=0)


# ---- calibration ------------------------------------------------------------------------------

class Platt:
    def fit(self, s, y):
        z = np.log(np.clip(s, 1e-4, 1 - 1e-4) / (1 - np.clip(s, 1e-4, 1 - 1e-4))).reshape(-1, 1)
        self.m = LogisticRegression(C=1e6, max_iter=1000).fit(z, y)
        return self

    def predict(self, s):
        z = np.log(np.clip(s, 1e-4, 1 - 1e-4) / (1 - np.clip(s, 1e-4, 1 - 1e-4))).reshape(-1, 1)
        return self.m.predict_proba(z)[:, 1]


class Iso:
    def fit(self, s, y):
        self.m = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0).fit(s, y)
        return self

    def predict(self, s):
        return self.m.predict(s)


# ---- grouped folds and tuning -----------------------------------------------------------------

def group_folds(streets: np.ndarray, k: int, seed: int) -> np.ndarray:
    uniq = np.array(sorted(set(streets.tolist())))
    rng = np.random.default_rng(seed)
    assign = dict(zip(uniq[rng.permutation(len(uniq))], np.arange(len(uniq)) % k))
    return np.array([assign[s] for s in streets])


def tune(lines: list[ServiceLine], y: np.ndarray, seed: int = SEED) -> dict[str, Any]:
    """Grouped CV on the given (TRAIN) lines. Returns per candidate CV AUC and the chosen calibrator."""
    streets = np.array([F.street_of(ln.address) for ln in lines])
    folds = group_folds(streets, N_FOLDS, seed)
    oof = {c: np.full(len(lines), np.nan) for c in CANDIDATES}
    base = np.full(len(lines), np.nan)
    for f in range(N_FOLDS):
        tr, va = np.flatnonzero(folds != f), np.flatnonzero(folds == f)
        trl, val = [lines[i] for i in tr], [lines[i] for i in va]
        ref = make_ref(trl, y[tr])
        Xtr, Xva = build(trl, ref), build(val, ref)
        for c in CANDIDATES:
            oof[c][va] = _pred(_fit_cand(c, Xtr, y[tr], seed), Xva)
        base[va] = [-(ln.install_year if ln.install_year is not None else 1990) for ln in val]
    per_fold = {c: [float(roc_auc_score(y[folds == f], oof[c][folds == f])) for f in range(N_FOLDS)] for c in oof}
    cv_auc = {c: float(np.mean(v)) for c, v in per_fold.items()}
    cv_auc_oldest = float(np.mean([roc_auc_score(y[folds == f], base[folds == f]) for f in range(N_FOLDS)]))
    best = max(cv_auc, key=cv_auc.get)
    # calibrator choice: fit on the other folds' OOF scores, score Brier on this fold
    brier = {"isotonic": [], "platt": []}
    for f in range(N_FOLDS):
        a, b = folds != f, folds == f
        brier["isotonic"].append(brier_score_loss(y[b], Iso().fit(oof[best][a], y[a]).predict(oof[best][b])))
        brier["platt"].append(brier_score_loss(y[b], Platt().fit(oof[best][a], y[a]).predict(oof[best][b])))
    brier = {k: float(np.mean(v)) for k, v in brier.items()}
    cal = min(brier, key=brier.get)
    return {"cv_auc": {c: round(v, 4) for c, v in cv_auc.items()}, "cv_auc_oldest_first": round(cv_auc_oldest, 4),
            "chosen": best, "calibrator": cal, "cv_brier_by_calibrator": {k: round(v, 5) for k, v in brier.items()},
            "oof_scores": oof[best], "folds": folds}


@dataclass
class RealBundle:
    members: list
    calibrator: Any
    ref: Ref
    chosen: str
    calibrator_name: str
    notice: str = BASIS

    def raw(self, lines: list[ServiceLine]) -> np.ndarray:
        return _pred(self.members, build(lines, self.ref))

    def predict(self, lines: list[ServiceLine]) -> np.ndarray:
        return self.calibrator.predict(self.raw(lines))


def fit_final(lines: list[ServiceLine], y: np.ndarray, chosen: str, cal_name: str, oof: np.ndarray, seed: int) -> RealBundle:
    """Fit the chosen candidate on all given lines. Calibrator is fit on the grouped-CV OOF scores of the same lines."""
    ref = make_ref(lines, y)
    # training rows see neighbours on other streets only (self-street exclusion inside build)
    X = build(lines, ref)
    members = _fit_cand(chosen, X, y, seed)
    cal = (Iso() if cal_name == "isotonic" else Platt()).fit(oof, y)
    return RealBundle(members, cal, ref, chosen, cal_name)


# ---- metrics ----------------------------------------------------------------------------------

def _prec(y, s, tie, f):
    order = np.lexsort((tie, -s))
    return float(y[order[:max(1, int(f * len(y)))]].mean())


def _all_metrics(y, s, tie, p=None):
    out = {"auc": float(roc_auc_score(y, s)), "precision_top_10": _prec(y, s, tie, 0.10),
           "precision_top_20": _prec(y, s, tie, 0.20)}
    if p is not None:
        out["brier"] = float(brier_score_loss(y, p))
    return out


def reliability(y: np.ndarray, p: np.ndarray, bins: int = 5) -> list[dict]:
    edges = np.unique(np.quantile(p, np.linspace(0, 1, bins + 1)))
    ix = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, len(edges) - 2)
    return [{"n": int((ix == b).sum()), "mean_predicted": round(float(p[ix == b].mean()), 4),
             "observed_rate": round(float(y[ix == b].mean()), 4)} for b in range(len(edges) - 1) if (ix == b).any()]


def _boot(streets, y, sc, p, tie, rng, n_boot):
    uniq, inv = np.unique(streets, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(uniq))]
    draws: dict[str, dict[str, list]] = {n: {} for n in sc}
    for _ in range(n_boot):
        idx = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
        if not 0 < y[idx].sum() < len(idx):
            continue
        for n, s in sc.items():
            for k, v in _all_metrics(y[idx], s[idx], tie[idx], p[idx] if n == "tuned_real" else None).items():
                draws[n].setdefault(k, []).append(v)
    return {n: {k: [round(float(np.percentile(v, 2.5)), 4), round(float(np.percentile(v, 97.5)), 4)]
                for k, v in d.items()} for n, d in draws.items()}


def _paired(streets, y, a, b, rng, n_boot):
    """Bootstrap by street of AUC(a) - AUC(b)."""
    uniq, inv = np.unique(streets, return_inverse=True)
    groups = [np.flatnonzero(inv == g) for g in range(len(uniq))]
    d = []
    for _ in range(n_boot):
        idx = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
        if 0 < y[idx].sum() < len(idx):
            d.append(roc_auc_score(y[idx], a[idx]) - roc_auc_score(y[idx], b[idx]))
    return [round(float(np.percentile(d, 2.5)), 4), round(float(np.percentile(d, 97.5)), 4)] if d else None


def split_streets(lines: list[ServiceLine], seed: int = SPLIT_SEED) -> np.ndarray:
    """True for lines on test streets. Depends only on street names and the seed."""
    streets = sorted({F.street_of(ln.address) for ln in lines})
    rng = np.random.default_rng(seed)
    test = set(rng.permutation(streets)[:max(1, int(TEST_FRACTION * len(streets)))].tolist())
    return np.array([F.street_of(ln.address) in test for ln in lines])


def tune_only(lines: list[ServiceLine], seed: int = SEED) -> dict[str, Any]:
    """Development entry point. Grouped CV on TRAIN streets only. It never builds a test prediction."""
    known = [ln for ln in lines if label(ln) is not None and ln.lat is not None]
    test_mask = split_streets(known)
    idx = [i for i, ln in enumerate(known) if not test_mask[i] and is_independent(ln)]
    t = tune([known[i] for i in idx], np.array([label(known[i]) for i in idx]), seed)
    t.pop("oof_scores"), t.pop("folds")
    return t


def run(lines: list[ServiceLine], seed: int = SEED, n_boot: int = N_BOOT, save_to: Path | None = None) -> dict[str, Any]:
    """Tune on train streets by grouped CV, then score the test streets once. Optionally save a bundle refit on
    all independent lines (the tested model is the train-streets fit, so the saved one has seen more data)."""
    known = [ln for ln in lines if label(ln) is not None and ln.lat is not None]
    out: dict[str, Any] = {"n_known": len(known)}
    if len(known) < 200:
        return {**out, "note": "Too few known lines with coordinates to train or evaluate."}
    test_mask = split_streets(known)
    indep = np.array([is_independent(ln) for ln in known])
    y_all = np.array([label(ln) for ln in known])
    streets = np.array([F.street_of(ln.address) for ln in known])
    fit_idx = np.flatnonzero(~test_mask & indep)
    fit_lines, y_fit = [known[i] for i in fit_idx], y_all[fit_idx]
    if len(fit_lines) < 100 or len(set(y_fit.tolist())) < 2 or y_fit.sum() < 10:
        return {**out, "note": "Too few independent train lines to train the real-data model."}

    t = tune(fit_lines, y_fit, seed)
    oof = t.pop("oof_scores")
    t.pop("folds")
    bundle = fit_final(fit_lines, y_fit, t["chosen"], t["calibrator"], oof, seed)

    # ---- the one look at the test streets ----
    rng = np.random.default_rng(seed + 5)
    tie, rand = rng.random(len(known)), rng.random(len(known))
    old = np.array([-(ln.install_year if ln.install_year is not None else 1990) for ln in known], float)
    te = np.flatnonzero(test_mask)
    raw = bundle.raw([known[i] for i in te])
    p = bundle.calibrator.predict(raw)
    scopes = {"independent_basis": np.array([bool(indep[i]) for i in te]), "all_known": np.ones(len(te), bool)}
    res: dict[str, Any] = {}
    for name, m in scopes.items():
        ym = y_all[te][m]
        if m.sum() < 20 or not 0 < ym.sum() < len(ym):
            res[name] = {"n_test": int(m.sum()), "note": "Too few lines or one class only. Not scored."}
            continue
        sc = {"tuned_real": raw[m], "oldest_first": old[te][m], "random": rand[te][m]}
        tm, st = tie[te][m], streets[te][m]
        metrics = {n: {k: round(v, 4) for k, v in _all_metrics(ym, s, tm, p[m] if n == "tuned_real" else None).items()}
                   for n, s in sc.items()}
        metrics["constant_prevalence_brier"] = round(float(brier_score_loss(ym, np.full(len(ym), y_fit.mean()))), 5)
        res[name] = {
            "n_test": int(m.sum()), "n_lead_or_grr": int(ym.sum()), "prevalence": round(float(ym.mean()), 4),
            "n_streets": int(len(set(st.tolist()))), "metrics": metrics,
            "ci": _boot(st, ym, sc, p[m], tm, np.random.default_rng(seed + 9), n_boot),
            "auc_diff_vs_oldest_first": round(metrics["tuned_real"]["auc"] - metrics["oldest_first"]["auc"], 4),
            "auc_diff_vs_oldest_first_ci": _paired(st, ym, raw[m], old[te][m], np.random.default_rng(seed + 11), n_boot),
            "reliability": reliability(ym, p[m]),
        }
        lo = res[name]["auc_diff_vs_oldest_first_ci"]
        res[name]["beats_oldest_first"] = bool(lo and lo[0] > 0)
    out.update(
        basis=BASIS, features=FEATURES, tuning=t, n_train=len(fit_lines), n_train_lead=int(y_fit.sum()),
        n_train_streets=int(len(set(streets[fit_idx].tolist()))), split_seed=SPLIT_SEED, seed=seed,
        scopes=res, trained_on="independent basis labels on train streets only",
        ci_method=f"{n_boot} street-level bootstrap draws, 95 percent percentile interval")
    if save_to is not None:
        ai = np.flatnonzero(indep)
        al, ya = [known[i] for i in ai], y_all[ai]
        t2 = tune(al, ya, seed)
        final = fit_final(al, ya, t["chosen"], t["calibrator"], t2["oof_scores"], seed)
        save_to.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(final, save_to, compress=3)
        out["saved"] = {"file": save_to.name, "bytes": save_to.stat().st_size, "n_lines": len(al),
                        "note": "Refit on all independent lines after the test numbers were produced."}
    return out


# ---- scoring ----------------------------------------------------------------------------------

_LOADED: dict[str, RealBundle] = {}


def load(path: Path | None = None) -> RealBundle:
    p = path or model_path()
    key = str(p)
    if key not in _LOADED:
        _LOADED[key] = joblib.load(p)
    return _LOADED[key]


def available(path: Path | None = None) -> bool:
    return (path or model_path()).exists()


NORFOLK_PWSID = "VA3710100"
TIER1_FRACTION, TIER2_FRACTION = 0.10, 0.20  # the two top fractions this model is evaluated on
WIDEN_NO_YEAR = 0.05  # assumed width, not fitted: a blank install year makes the score weaker


def applies(inv) -> bool:
    """True for the Norfolk public record inventory when the real-data bundle exists. Never for other systems."""
    from ..schemas import Provenance
    return (inv.system.pws_id == NORFOLK_PWSID and inv.system.provenance == Provenance.PUBLIC_RECORD and available())


def score(inv, budget: int | None = None) -> list:
    """Score unknown lines of the Norfolk inventory with the real-data model. Ranking for inspection only."""
    from ..schemas import Factor, RiskScore, RiskTier
    lines = [ln for ln in inv.lines if F.is_unknown(ln) and ln.lat is not None]
    if not lines:
        return []
    b = load()
    X = build(lines, b.ref)
    member_p = np.array([b.calibrator.predict(m.predict(X)) for m in b.members])
    p = b.calibrator.predict(_pred(b.members, X))
    lo, hi = member_p.min(axis=0), member_p.max(axis=0)
    order = sorted(range(len(lines)), key=lambda i: (-round(float(p[i]), 6), lines[i].line_id))
    rank = {i: r for r, i in enumerate(order)}
    n = len(lines)
    top = set(order[:budget]) if budget is not None else None
    out = []
    for i in order:
        ln = lines[i]
        pi = float(np.clip(p[i], 0.001, 0.999))
        w = WIDEN_NO_YEAR if ln.install_year is None else 0.0
        notes = [Factor(feature="neighbourhood", contribution=0.0,
                        note=f"Lead rate among labelled lines on other streets within 0.5 km = {X[i, 9]:.2f}. "
                             "This is the strongest input. It is a spatial pattern, not a fact about this line.")]
        if ln.install_year is None:
            notes.append(Factor(feature="install_year", contribution=0.0,
                                note=f"Install year is blank. The model did not guess it. Interval widened by +/-{w:.2f}."))
        if top is not None:
            tier = RiskTier.TIER_1 if i in top else (RiskTier.TIER_2 if rank[i] < TIER2_FRACTION * n else RiskTier.TIER_3)
        else:
            tier = (RiskTier.TIER_1 if rank[i] < TIER1_FRACTION * n
                    else RiskTier.TIER_2 if rank[i] < TIER2_FRACTION * n else RiskTier.TIER_3)
        out.append(RiskScore(line_id=ln.line_id, p_lead=pi, p_low=float(max(0.0, min(lo[i], pi) - w)),
                             p_high=float(min(1.0, max(hi[i], pi) + w)), tier=tier, top_factors=notes,
                             caveat="A ranking for inspection, not a finding. Verify by physical inspection. " + BASIS))
    return out


if __name__ == "__main__":
    from ..data import datasets
    from ..data.loaders.socrata import map_rows
    from .realeval import DATASET_ID
    ds = datasets.get_dataset(DATASET_ID)
    rows, _, _, _ = datasets.download_rows(ds)
    lines, _, _ = map_rows(rows, ds)
    r = run(lines, save_to=model_path())
    import sys
    sys.stdout.write(json.dumps(r, indent=2, default=str) + "\n")
