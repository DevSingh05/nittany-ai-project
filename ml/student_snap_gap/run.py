"""PA college student SNAP gap from ACS 2023 1-year PUMS (CoverageKeeper, issue #32).

Reproducible end to end:

    cd ml/student_snap_gap
    uv sync
    uv run python run.py            # downloads raw data into data/raw/ if missing

Outputs (all small, committed):
    backend/app/data/student_snap_gap.json      headline, MOE, model metrics, per-PUMA table
    backend/app/data/student_snap_gap.geojson   simplified PUMA polygons with estimates
    ml/student_snap_gap/out/gap_by_puma.png     static choropleth
    ml/student_snap_gap/out/summary.txt         human-readable summary

Every population number uses person weights (PWGTP). Margins of error use the 80
replicate weights (PWGTP1-80) with the ACS successive-difference formula:
    SE = sqrt(4/80 * sum_r (X_r - X)^2),  MOE90 = 1.645 * SE.

The model is for outreach targeting by region and group. It must never be used to
score or screen individual people.
"""

from __future__ import annotations

import io
import json
import urllib.request
import warnings
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import shapefile  # pyshp
from shapely.geometry import mapping, shape
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RAW = ROOT / "data" / "raw"
OUT_DIR = HERE / "out"
API_DATA = ROOT / "backend" / "app" / "data"

PUMS_P_URL = "https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_ppa.zip"
PUMS_H_URL = "https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_hpa.zip"
TIGER_URL = "https://www2.census.gov/geo/tiger/TIGER2023/PUMA/tl_2023_42_puma20.zip"

SEED = 42
REP = [f"PWGTP{i}" for i in range(1, 81)]
Z90 = 1.645
SUPPRESS_N = 10  # unweighted sample below this: estimate suppressed on the map
UNRELIABLE_N = 30  # below this: shown but flagged as unreliable

# ~8 PA regions built from 2020 PUMA codes (first three digits group PUMAs by county).
REGIONS = {
    "Philadelphia": ["032"],
    "Southeast suburbs": ["030", "031", "033", "034"],
    "Allegheny County": ["017", "018"],
    "Southwest": ["015", "016", "019", "020", "021", "038", "039", "040"],
    "Northwest": ["001", "002", "013", "014"],
    "Northeast & Lehigh Valley": ["004", "005", "006", "007", "008", "026", "027", "028", "029"],
    "Central": ["003", "009", "010", "011", "012", "022"],
    "South Central": ["023", "024", "025", "035", "036", "037"],
}
PREFIX_TO_REGION = {p: r for r, ps in REGIONS.items() for p in ps}


# ----------------------------------------------------------------------------- data
def _fetch(url: str, dest_dir: Path, member_suffix: str) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    print(f"downloading {url}")
    with urllib.request.urlopen(url) as r:
        zf = zipfile.ZipFile(io.BytesIO(r.read()))
    for m in zf.namelist():
        if m.endswith(member_suffix) or member_suffix == "*":
            zf.extract(m, dest_dir)


def ensure_raw() -> None:
    pums = RAW / "pums"
    if not (pums / "psam_p42.csv").exists():
        _fetch(PUMS_P_URL, pums, ".csv")
    if not (pums / "psam_h42.csv").exists():
        _fetch(PUMS_H_URL, pums, ".csv")
    if not (RAW / "tiger" / "tl_2023_42_puma20.shp").exists():
        _fetch(TIGER_URL, RAW / "tiger", "*")


def load() -> pd.DataFrame:
    pcols = ["SERIALNO", "SPORDER", "PUMA", "AGEP", "SEX", "RAC1P", "HISP", "SCH", "SCHG",
             "POVPIP", "WKHP", "PAOC", "RELSHIPP", "DIS", "PWGTP", *REP]
    hcols = ["SERIALNO", "FS", "TYPEHUGQ"]
    p = pd.read_csv(RAW / "pums" / "psam_p42.csv", usecols=pcols, dtype={"SERIALNO": str})
    h = pd.read_csv(RAW / "pums" / "psam_h42.csv", usecols=hcols, dtype={"SERIALNO": str})
    return p.merge(h, on="SERIALNO", how="left")


def add_parent_flags(p: pd.DataFrame) -> pd.DataFrame:
    """Own child under 6 / under 12 in the household.

    PUMS has no direct own-child link for men. We combine:
      * PAOC (women only): 1 = own children under 6 only, 3 = under 6 and 6-17.
      * Householder (RELSHIPP 20) or their spouse/partner (21-24) living with a
        biological, adopted or step child of the householder (25-27) of that age.
    "Single parent" = householder with a child and no spouse/partner present.
    """
    kids = p[p.RELSHIPP.isin([25, 26, 27])]
    hh = pd.DataFrame(index=p.SERIALNO.unique())
    hh["kid_u6"] = kids[kids.AGEP < 6].groupby("SERIALNO").size().reindex(hh.index).fillna(0) > 0
    hh["kid_u12"] = kids[kids.AGEP < 12].groupby("SERIALNO").size().reindex(hh.index).fillna(0) > 0
    hh["partner"] = (
        p[p.RELSHIPP.isin([21, 22, 23, 24])].groupby("SERIALNO").size().reindex(hh.index).fillna(0)
        > 0
    )
    p = p.join(hh, on="SERIALNO").copy()
    is_hh_parent = p.RELSHIPP.isin([20, 21, 22, 23, 24])
    p["child_u6"] = (is_hh_parent & p.kid_u6) | p.PAOC.isin([1, 3])
    p["single_parent_u12"] = (p.RELSHIPP == 20) & p.kid_u12 & ~p.partner
    p["parent"] = p.child_u6 | p.single_parent_u12
    return p


def likely_eligible(p: pd.DataFrame) -> pd.DataFrame:
    base = (
        p.AGEP.between(18, 49)
        & p.SCHG.isin([15, 16])  # undergraduate / graduate or professional school
        & (p.TYPEHUGQ == 1)  # housing unit, not group quarters (dorms, etc.)
        & (p.POVPIP <= 130)  # family income at or below 130% of poverty
        & p.FS.notna()
    )
    works20 = p.WKHP.fillna(0) >= 20
    s = p[base & (works20 | p.parent)].copy()
    s["works20"] = works20[s.index]
    s["not_snap"] = (s.FS == 2).astype(int)
    return s


# ----------------------------------------------------------------------------- stats
def rep_se(est: float, reps: np.ndarray) -> float:
    return float(np.sqrt(4.0 / 80.0 * np.sum((reps - est) ** 2)))


def weighted_estimates(s: pd.DataFrame) -> dict:
    w = s.PWGTP.to_numpy(float)
    R = s[REP].to_numpy(float)
    y = s.not_snap.to_numpy(float)
    n_tot, n_tot_r = w.sum(), R.sum(axis=0)
    gap, gap_r = (w * y).sum(), (R * y[:, None]).sum(axis=0)
    pct, pct_r = gap / n_tot, gap_r / n_tot_r
    return {
        "n_unweighted": len(s),
        "eligible": float(n_tot),
        "eligible_moe90": Z90 * rep_se(n_tot, n_tot_r),
        "not_snap": float(gap),
        "not_snap_moe90": Z90 * rep_se(gap, gap_r),
        "pct_not_snap": float(pct),
        "pct_not_snap_moe90": Z90 * rep_se(pct, pct_r),
    }


# ----------------------------------------------------------------------------- model
def features(s: pd.DataFrame) -> pd.DataFrame:
    """Categorical features, one-hot with an explicit reference level dropped."""
    age = pd.cut(s.AGEP, [17, 21, 24, 29, 49], labels=["18-21", "22-24", "25-29", "30-49"])
    hisp = s.HISP > 1
    race = np.select(
        [hisp, s.RAC1P == 1, s.RAC1P == 2, s.RAC1P == 6],
        ["Hispanic", "White", "Black", "Asian"],
        default="Other/multiracial",
    )
    hours = pd.cut(s.WKHP.fillna(0), [-1, 0, 19, 34, 99], labels=["0", "1-19", "20-34", "35+"])
    region = s.PUMA.astype(int).map(lambda x: PREFIX_TO_REGION[f"{x:05d}"[:3]])
    cols = {
        "age": (age.astype(str), "18-21"),
        "sex": (s.SEX.map({1: "Male", 2: "Female"}), "Male"),
        "race_eth": (pd.Series(race, index=s.index), "White"),
        "region": (region, "Philadelphia"),
        "work_hours": (hours.astype(str), "35+"),
        "parent": (s.parent.map({True: "Yes", False: "No"}), "No"),
        "school": (s.SCHG.map({15: "Undergraduate", 16: "Graduate"}), "Undergraduate"),
        "school_type": (s.SCH.map({2: "Public", 3: "Private"}), "Public"),
        "disability": (s.DIS.map({1: "Yes", 2: "No"}), "No"),
        "lives_with_parent": (
            s.RELSHIPP.isin([25, 26, 27]).map({True: "Yes", False: "No"}),
            "No",
        ),
    }
    out = {}
    for name, (series, ref) in cols.items():
        for level in sorted(series.unique()):
            if level != ref:
                out[f"{name}={level}"] = (series == level).astype(float)
    return pd.DataFrame(out, index=s.index)


def weighted_calibration(y, p, w, bins=5) -> list[dict]:
    edges = np.quantile(p, np.linspace(0, 1, bins + 1))
    idx = np.clip(np.searchsorted(edges, p, side="right") - 1, 0, bins - 1)
    rows = []
    for b in range(bins):
        m = idx == b
        if m.sum() == 0:
            continue
        rows.append({
            "bin": b + 1,
            "n_unweighted": int(m.sum()),
            "mean_predicted": round(float(np.average(p[m], weights=w[m])), 3),
            "observed": round(float(np.average(y[m], weights=w[m])), 3),
        })
    return rows


def fit_model(s: pd.DataFrame) -> dict:
    X = features(s)
    y = s.not_snap.to_numpy()
    w = s.PWGTP.to_numpy(float)
    groups = s.SERIALNO.to_numpy()  # keep households together (no leakage across split)
    cv = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED)
    folds = list(cv.split(X, y, groups))

    def fit(tr):
        warnings.simplefilter("ignore", FutureWarning)  # sklearn C->alpha rename
        m = LogisticRegression(C=1.0, max_iter=2000)
        m.fit(X.iloc[tr], y[tr], sample_weight=w[tr] / w[tr].mean())
        return m

    cv_auc = []
    for tr, te in folds:
        m = fit(tr)
        cv_auc.append(roc_auc_score(y[te], m.predict_proba(X.iloc[te])[:, 1], sample_weight=w[te]))

    tr, te = folds[0]  # holdout = first fold (~25%), stratified, grouped by household
    m = fit(tr)
    p_te = m.predict_proba(X.iloc[te])[:, 1]
    prev_tr = np.average(y[tr], weights=w[tr])
    majority = int(prev_tr >= 0.5)
    acc_model = np.average((p_te >= 0.5).astype(int) == y[te], weights=w[te])
    acc_base = np.average(y[te] == majority, weights=w[te])
    brier_model = brier_score_loss(y[te], p_te, sample_weight=w[te])
    brier_base = brier_score_loss(y[te], np.full(len(te), prev_tr), sample_weight=w[te])

    # Final coefficients: refit on all data (the holdout numbers above are the honest metric).
    full = fit(np.arange(len(y)))
    coefs = sorted(
        (
            {"feature": f, "coef": round(float(c), 3), "odds_ratio": round(float(np.exp(c)), 2)}
            for f, c in zip(X.columns, full.coef_[0], strict=True)
        ),
        key=lambda r: -abs(r["coef"]),
    )
    return {
        "type": "logistic regression (scikit-learn, L2, C=1.0), survey-weighted",
        "target": "household not receiving SNAP (FS=2), among likely-eligible students",
        "n_train": len(tr),
        "n_test": len(te),
        "holdout_auc": round(float(roc_auc_score(y[te], p_te, sample_weight=w[te])), 3),
        "baseline_auc": 0.5,
        "cv_auc_mean": round(float(np.mean(cv_auc)), 3),
        "cv_auc_min": round(float(np.min(cv_auc)), 3),
        "cv_auc_max": round(float(np.max(cv_auc)), 3),
        "holdout_accuracy": round(float(acc_model), 3),
        "baseline_accuracy": round(float(acc_base), 3),
        "baseline_rule": f"always predict '{'not receiving' if majority else 'receiving'} SNAP'",
        "holdout_brier": round(float(brier_model), 4),
        "baseline_brier": round(float(brier_base), 4),
        "calibration": weighted_calibration(y[te], p_te, w[te]),
        "reference_levels": "age 18-21, Male, White non-Hispanic, Philadelphia, works 35+ "
        "hrs, not a parent, undergraduate, public school, no disability, "
        "not living in a parent's household",
        "coefficients": coefs,
    }


# ----------------------------------------------------------------------------- geography
def by_group(s: pd.DataFrame, key: pd.Series) -> dict[str, dict]:
    return {str(k): weighted_estimates(g) for k, g in s.groupby(key)}


def puma_table(s: pd.DataFrame, names: dict[str, str]) -> list[dict]:
    est = by_group(s, s.PUMA.astype(int).map(lambda x: f"{x:05d}"))
    rows = []
    for code, name in sorted(names.items()):
        e = est.get(code)
        n = e["n_unweighted"] if e else 0
        status = "suppressed" if n < SUPPRESS_N else "unreliable" if n < UNRELIABLE_N else "ok"
        row = {"puma": code, "name": name, "region": PREFIX_TO_REGION[code[:3]],
               "n_unweighted": n, "status": status}
        if e and status != "suppressed":
            row.update({
                "eligible": round(e["eligible"]),
                "eligible_moe90": round(e["eligible_moe90"]),
                "not_snap": round(e["not_snap"]),
                "not_snap_moe90": round(e["not_snap_moe90"]),
                "pct_not_snap": round(e["pct_not_snap"], 3),
                "pct_not_snap_moe90": round(e["pct_not_snap_moe90"], 3),
            })
        else:
            row.update({k: None for k in ["eligible", "eligible_moe90", "not_snap",
                                          "not_snap_moe90", "pct_not_snap",
                                          "pct_not_snap_moe90"]})
        rows.append(row)
    return rows


def read_pumas() -> tuple[dict[str, str], dict[str, object]]:
    r = shapefile.Reader(str(RAW / "tiger" / "tl_2023_42_puma20"))
    names, geoms = {}, {}
    for sr in r.shapeRecords():
        code = sr.record["PUMACE20"]
        names[code] = sr.record["NAMELSAD20"].removesuffix(" PUMA")
        geoms[code] = shape(sr.shape.__geo_interface__)
    return names, geoms


def _round_coords(obj, nd=4):
    if isinstance(obj, (list, tuple)):
        if obj and isinstance(obj[0], (int, float)):
            return [round(v, nd) for v in obj]
        return [_round_coords(o, nd) for o in obj]
    return obj


def write_geojson(rows: list[dict], geoms: dict, path: Path) -> None:
    feats = []
    for row in rows:
        g = geoms[row["puma"]].simplify(0.004, preserve_topology=True)
        gm = mapping(g)
        feats.append({
            "type": "Feature",
            "properties": row,
            "geometry": {"type": gm["type"], "coordinates": _round_coords(gm["coordinates"])},
        })
    path.write_text(json.dumps({"type": "FeatureCollection", "features": feats},
                               separators=(",", ":")))


def draw_map(rows: list[dict], geoms: dict, regions: dict, headline: str, path: Path) -> None:
    """Choropleth on PUMA polygons. PUMA samples are mostly too small (see suppression), so
    the fill is the PUMA's *region* estimate; PUMAs with their own usable estimate
    (n >= SUPPRESS_N) are outlined in dark ink and listed in the JSON/GeoJSON."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap
    from matplotlib.patches import Patch
    from matplotlib.patches import Polygon as MplPoly

    ramp = ["#cce3fd", "#84b9f3", "#338ced", "#1b64be", "#0e3d7e"]
    bounds = [0.0, 0.65, 0.70, 0.75, 0.80, 1.01]
    labels = ["< 65%", "65-70%", "70-75%", "75-80%", "80%+"]
    cmap, norm = ListedColormap(ramp), BoundaryNorm(bounds, len(ramp))

    fig = plt.figure(figsize=(11, 5.6), dpi=150)
    ax = fig.add_axes((0.0, 0.12, 0.66, 0.76))
    side = fig.add_axes((0.67, 0.12, 0.33, 0.76))
    side.axis("off")
    for row in rows:
        g = geoms[row["puma"]]
        polys = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        reg = regions[row["region"]]
        own = row["status"] != "suppressed"
        for pg in polys:
            ax.add_patch(MplPoly(np.asarray(pg.exterior.coords), closed=True,
                                 facecolor=cmap(norm(reg["pct_not_snap"])),
                                 edgecolor="#222" if own else "white",
                                 linewidth=1.2 if own else 0.5, zorder=2 if own else 1))
    ax.autoscale_view()
    ax.set_aspect(1.3)
    ax.axis("off")
    # region table on the side (labels on the map collide in the small SE/SW regions)
    side.text(0, 1.0, "Region: share not in SNAP (±90% MOE)\n≈ students not in SNAP households",
              fontsize=7.5, weight="bold", va="top", color="#111")
    ordered = sorted(regions.items(), key=lambda kv: -kv[1]["not_snap"])
    for i, (name, reg) in enumerate(ordered):
        side.text(0, 0.88 - i * 0.075,
                  f"{name}: {reg['pct_not_snap']:.0%} ±{reg['pct_not_snap_moe90']:.0%}   "
                  f"≈{round(reg['not_snap'], -2):,.0f}   (n={reg['n_unweighted']})",
                  fontsize=7.5, va="top", color="#222")
    handles = [Patch(facecolor=c, label=lab) for c, lab in zip(ramp, labels, strict=True)]
    handles.append(Patch(facecolor="white", edgecolor="#222", linewidth=1.2,
                         label=f"PUMA with its own estimate (n >= {SUPPRESS_N})"))
    side.legend(handles=handles, loc="lower left", frameon=False, fontsize=7.5,
                title="Fill: region share not receiving SNAP", title_fontsize=7.5)
    fig.suptitle("Likely SNAP-eligible PA college students in households not receiving SNAP, "
                 "by region (PUMA outlines)", fontsize=11, x=0.01, ha="left", y=0.97)
    fig.text(0.01, 0.0, headline + "\nSource: ACS 2023 1-year PUMS; Census TIGER 2023 PUMAs. "
             f"Proxy population; ± = 90% MOE. {sum(r['status'] == 'suppressed' for r in rows)} "
             f"of {len(rows)} PUMAs have n < {SUPPRESS_N} and are not estimated alone.\n"
             "For outreach planning by region and group. Never for scoring individuals.",
             fontsize=6.5, color="#444")
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ----------------------------------------------------------------------------- main
def main() -> None:
    ensure_raw()
    OUT_DIR.mkdir(exist_ok=True)
    API_DATA.mkdir(parents=True, exist_ok=True)

    p = add_parent_flags(load())
    s = likely_eligible(p)

    head = weighted_estimates(s)
    # also: all low-income non-GQ students 18-49 (before the exemption filter), for context
    lowinc = p[p.AGEP.between(18, 49) & p.SCHG.isin([15, 16]) & (p.TYPEHUGQ == 1)
               & (p.POVPIP <= 130) & p.FS.notna()].assign(not_snap=lambda d: (d.FS == 2) * 1)
    ctx = weighted_estimates(lowinc)

    def r100(x):
        return int(round(x, -2))

    headline = (
        f"≈{r100(head['eligible']):,} PA college students look SNAP-eligible under student "
        f"rules (±{r100(head['eligible_moe90']):,}); ≈{head['pct_not_snap'] * 100:.0f}% "
        f"(±{head['pct_not_snap_moe90'] * 100:.0f} pts) live in households not receiving SNAP."
    )
    model = fit_model(s)
    names, geoms = read_pumas()
    rows = puma_table(s, names)
    regions = by_group(s, s.PUMA.astype(int).map(lambda x: PREFIX_TO_REGION[f"{x:05d}"[:3]]))
    drivers = {
        "works_20plus_hours": weighted_estimates(s[s.works20]),
        "parent_of_young_child": weighted_estimates(s[s.parent]),
    }

    def tidy(e):
        return {k: (round(v, 3) if isinstance(v, float) and v < 1.5 else
                    round(v) if isinstance(v, float) else v) for k, v in e.items()}

    result = {
        "title": "PA college student SNAP gap (ACS 2023 1-year PUMS)",
        "as_of": str(date.today()),
        "issue": 32,
        "headline": headline,
        "estimate": tidy(head),
        "context_all_low_income_students": tidy(ctx),
        "by_exemption_proxy": {k: tidy(v) for k, v in drivers.items()},
        "definition": [
            "Age 18-49, enrolled in college or graduate/professional school (SCHG 15 or 16).",
            "Living in a housing unit, not group quarters such as dorms (TYPEHUGQ=1).",
            "Family income at or below 130% of the poverty line (POVPIP <= 130).",
            ("Meets at least one observable student exemption proxy: usually works 20+ "
            "hours a week (WKHP), or has an own child under 6, or is a single parent of a "
            "child under 12."),
            "Outcome: household reports no SNAP in the past 12 months (FS=2).",
        ],
        "method": "Person weights (PWGTP) for every estimate; 90% MOE from 80 replicate "
        "weights (SE = sqrt(4/80 * sum (X_r - X)^2), MOE = 1.645 * SE).",
        "caveats": [
            ("This is a proxy population, not a count of eligible students. PUMS cannot "
            "see work-study, half-time enrollment, meal plans, assets, or the exact SNAP "
            "household, so some counted students are not eligible and some eligible "
            "students are missed."),
            ("SNAP receipt (FS) is a household flag for the past 12 months, self-reported. "
            "A student can live in a SNAP household without being on the case."),
            "Hours worked (WKHP) are usual hours over the past 12 months, not current hours.",
            ("Own-child links are approximate: men are only linked to children when they "
            "are the householder or the householder's spouse/partner."),
            ("Income is family income relative to the official poverty line, not SNAP's "
            "gross-income test for the SNAP household."),
            "ACS under-reports SNAP receipt, which pushes the 'not receiving' share up.",
            "One year of survey data; PUMA-level numbers rest on very small samples.",
        ],
        "use": "Outreach targeting by region and group only. Never for scoring, ranking or "
        "screening individual people.",
        "model": model,
        "regions": {k: tidy(v) for k, v in regions.items()},
        "pumas": rows,
        "suppression": {"suppress_below_n": SUPPRESS_N, "unreliable_below_n": UNRELIABLE_N},
        "sources": {
            "pums_persons": PUMS_P_URL,
            "pums_housing": PUMS_H_URL,
            "puma_shapes": TIGER_URL,
        },
    }
    (API_DATA / "student_snap_gap.json").write_text(json.dumps(result, indent=1,
                                                               ensure_ascii=False))
    write_geojson(rows, geoms, API_DATA / "student_snap_gap.geojson")
    draw_map(rows, geoms, regions, headline, OUT_DIR / "gap_by_puma.png")

    lines = [headline, "", f"unweighted n = {head['n_unweighted']}",
             f"context: all low-income students in housing units: {tidy(ctx)}",
             f"by proxy: { {k: tidy(v) for k, v in drivers.items()} }",
             "", "MODEL", *(f"  {k}: {v}" for k, v in model.items() if k != "coefficients"),
             "  top coefficients:",
             *(f"    {c['feature']:<40} coef {c['coef']:+.2f}  OR {c['odds_ratio']:.2f}"
               for c in model["coefficients"][:10]),
             "", "REGIONS",
             *(f"  {k:<28} n={v['n_unweighted']:>4}  elig {v['eligible']:>7.0f}  "
               f"not SNAP {v['pct_not_snap']:.0%} ±{v['pct_not_snap_moe90']:.0%}"
               for k, v in regions.items()),
             "", "PUMA status counts: "
             + str(pd.Series([r["status"] for r in rows]).value_counts().to_dict())]
    (OUT_DIR / "summary.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
