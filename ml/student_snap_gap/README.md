# PA college student SNAP gap (issue #32)

Estimates how many Pennsylvania college students look SNAP-eligible under the student rules, how many of them live in households that don't get SNAP, and which regions and groups are most often missing. Source: ACS 2023 1-year PUMS for Pennsylvania. Full write-up: [docs/evaluation/student-snap-gap.md](../../docs/evaluation/student-snap-gap.md).

**Use:** outreach planning by region and group. **Never** for scoring, ranking or screening individual people.

## Run it

```bash
cd ml/student_snap_gap
uv sync
uv run python run.py
```

The script downloads anything missing into `data/raw/` (gitignored):

| File | URL |
|---|---|
| `data/raw/pums/psam_p42.csv` | https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_ppa.zip |
| `data/raw/pums/psam_h42.csv` | https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_hpa.zip |
| `data/raw/tiger/tl_2023_42_puma20.*` | https://www2.census.gov/geo/tiger/TIGER2023/PUMA/tl_2023_42_puma20.zip |

It runs in under a minute and is deterministic (seed 42). Dependencies (`scikit-learn`, `pandas`, `pyshp`, `shapely`, `matplotlib`) live only in this folder's `pyproject.toml`; the backend doesn't need them.

## Outputs (committed)

| File | What |
|---|---|
| `backend/app/data/student_snap_gap.json` | Headline, MOE, definitions, caveats, model metrics, coefficients, region and per-PUMA estimates. Served at `GET /api/insights`. |
| `backend/app/data/student_snap_gap.geojson` | 95 simplified PA PUMA polygons (~100 KB) with the per-PUMA estimate, MOE and sample status. Served at `GET /api/insights/geo`. |
| `out/gap_by_puma.png` | Static map. |
| `out/summary.txt` | Plain-text summary of the run. |

## Method in one paragraph

Persons are joined to their housing record. A student is "likely eligible" if aged 18–49, enrolled in college or grad school (`SCHG` 15/16), living in a housing unit rather than group quarters (`TYPEHUGQ=1`), at or below 130% of poverty (`POVPIP`), and meets at least one observable exemption proxy: usually works 20+ hours a week (`WKHP`), has an own child under 6, or is a single parent of a child under 12. The outcome is the household SNAP flag (`FS=2`, no SNAP in the past 12 months). Every estimate uses person weights `PWGTP`; 90% MOEs use the 80 replicate weights (`SE = sqrt(4/80 · Σ(X_r − X)²)`, `MOE = 1.645 · SE`). The model is a survey-weighted L2 logistic regression on categorical features, evaluated on a stratified holdout grouped by household (no household appears in both train and test), with 4-fold CV for spread.

PUMAs with fewer than 10 sample records are suppressed (no number); 10–29 are flagged `unreliable`. 85 of 95 PUMAs fall below 10, so the map fills each PUMA with its **region's** estimate and outlines the 10 PUMAs that have their own.
