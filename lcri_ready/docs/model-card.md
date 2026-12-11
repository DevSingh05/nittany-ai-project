# Model card: LCRI-Ready inspection-priority model

**Everything below is measured on SYNTHETIC data with a known answer. It is not evidence that the
model works on any real water system.** The model only ranks inspection priority. It never
classifies a line, never says "safe", and is never a compliance finding (the deterministic engine
decides compliance).

## What it does

`lcri_ready.model.score(inventory, budget=None)` takes an `Inventory` and returns one `RiskScore`
per line whose material is unknown (either side `unknown`), sorted highest priority first:

- `p_lead`: calibrated probability that the line contains lead or galvanized-requiring-replacement.
  Clipped to [0.01, 0.99]; the model is never certain either way.
- `p_low`, `p_high`: uncertainty interval (below).
- `tier`: `tier_1_inspect_first` if `p_lead >= 0.50`, `tier_2_inspect_soon` if `>= 0.20`, else
  `tier_3_standard_monitoring` (a lower inspection priority, not "safe"). With `budget=N`, the top
  N lines are tier 1 instead (crew capacity). Thresholds are ASSUMED, not tuned to any real cost.
- `top_factors`: up to 3 signed per-line contributions in probability points.

### Method

- Features: `install_year`, `year_built` (NaN if blank), `street_rate` (smoothed lead rate among
  verified lines on the same street, computed out-of-fold for training rows so no line sees its own
  label), `street_n` (how many verified lines support it). The school flag is deliberately not a
  feature: it changes the cost of a miss, not the chance of lead. Prioritising by exposure belongs
  to the engine/UI.
- Model: 15 bootstrap-resampled `HistGradientBoostingClassifier`s (depth 3, 60 iterations), averaged,
  then isotonic calibration fitted on a held-out 25% calibration split of the verified lines.
- Uncertainty interval: 10th to 90th percentile across the 15 ensemble members, passed through the
  same calibration map. This captures model variance only. It does NOT capture selection bias.
  If `install_year` is blank the interval is widened by +/-0.10 each side, `year_built` blank by
  +/-0.05, both blank by a further +/-0.10, and a street with no verified lines by +/-0.10. These
  widths are ASSUMED, not fitted. The widening is stated in `top_factors` notes ("did not guess").
- Factors: per-feature occlusion. contribution = p(x) minus the mean p when that one feature is
  replaced by values from 40 verified background lines. One feature at a time, interactions
  ignored, so contributions do not sum exactly to anything. This is NOT SHAP; the `shap` library is
  not used.
- Baseline to beat: "oldest first" (rank by install year, falling back to year built, then 1960),
  plus the binary rule "installed before 1950 = lead".

## Data (synthetic) and what is assumed vs sourced

Generator: `lcri_ready/model/synthetic.py`, constants commented in place.

| Item | Status |
|---|---|
| 1986 Safe Drinking Water Act amendments prohibited lead pipe in new installations and repairs | **Sourced**: [EPA](https://www.epa.gov/lead/how-does-safe-drinking-water-act-limit-lead-pipes-plumbing-fittings-fixtures-faucets-solder) |
| Lines installed after 1986 are lead with probability 0.005 | Assumed |
| Lead probability falls logistically with install year, 50% at 1950, slope 0.12 per year | Assumed |
| 40 streets, each with a hidden lead offset (sd 1.6 logit), a building era per street | Assumed |
| 12% of lines replaced between 1990 and 2024 | Assumed |
| Records blank: install year 45% (pre-1950) or 25%, year built 12% | Assumed |
| Verification more likely for older recorded year; 25% of streets almost never verified | Assumed (creates the bias on purpose) |
| School flag 3% of lines, no effect on truth | Assumed |

Result of these assumptions on the default set (4,000 lines, seed 0): 2,214 verified (55%), 1,786
unknown (45%); lead rate 62% among verified, 28% among unverified. We have not compared any of
these to a real inventory. One generator value was changed after seeing results: street offset sd
raised from 0.9 to 1.6 because at 0.9 the street signal was too weak for the model to add anything
beyond install year. That was a design choice about the toy world, and it makes the model look
better than it would in a world where neighbourhood carries less signal.

## Metrics

Reproduce everything (about 20 seconds, writes `lcri_ready/data/risk_model.joblib`, prints JSON):

```
python -m lcri_ready.model
```

Tests asserting the claims below: `cd lcri_ready && python -m pytest -q`.

### Held-out verified lines (in-distribution), n=437, 20% of verified, seed 0

| | Model | Oldest-first baseline | Random |
|---|---|---|---|
| AUC | 0.885 | 0.867 | 0.5 |
| Precision at top 20% (k=87) | 0.954 | 0.908 | 0.588 |

Calibration error (ECE, 10 bins) 0.062, Brier 0.136, mean interval width 0.136. The binary
"pre-1950 = lead" rule: precision 0.818, recall 0.872. The model beats the baseline on this
synthetic set, but the margin is small (AUC +0.018) because install year already carries most of
the signal in this toy world by construction.

### Selection-bias experiment (the important one)

Real inventories verify the easy or oldest lines first. Here, verified lines are 62.0% lead and
unverified lines are 28.2% lead, so the labels are not a random sample. We trained on the
biased verified subset (1,764 lines) and tested on the 963 unverified lines, whose true material is
known only because the data is synthetic. We also trained a model on a random sample of the same
size and tested it on the same unverified lines.

| Evaluated on | AUC | Precision at top 20% | ECE | Mean predicted vs actual lead rate |
|---|---|---|---|---|
| Biased model, held-out verified (n=450) | 0.900 | 0.967 | 0.038 | 0.587 vs 0.616 |
| Biased model, unverified remainder (n=963) | 0.941 | 0.896 | 0.046 | 0.283 vs 0.279 |
| Random-sample model, unverified remainder | 0.957 | 0.917 | 0.036 | 0.286 vs 0.279 |
| Oldest-first baseline, unverified remainder | 0.944 | 0.891 | n/a | n/a |

Reported gaps: precision at top 20% drops by 0.071 from verified to unverified lines; training on
biased labels instead of a random sample costs 0.017 AUC and 0.021 precision at top 20%; the ECE
gap is 0.008.

Honest reading: in this toy world the bias hurts modestly, not catastrophically. The biased model
is slightly worse than the oldest-first baseline on AUC on the unverified lines (0.941 vs 0.944)
and only marginally better on precision at top 20%, i.e. on the population we actually care about
it did not clearly beat the simple baseline. The aggregate calibration looks fine here largely
because the year-to-lead relationship is the same in verified and unverified lines, and the
generator contains no verification driver the model cannot see. Real verification can depend on
things absent from the records (access, crew judgment, complaints), and then the damage could be
larger and invisible. Also, 50 unverified lines sit on streets with no verified lines; too few to
draw a conclusion, and the interval widening for those is an assumption, not a measured fix.

## Limits

- Synthetic only. No claim about any real utility, county, or Pennsylvania in particular.
- Few features. Real signals (pipe diameter, tap records, neighbourhood permits, adjacent
  verified lines, water quality samples) are not modelled.
- Intervals reflect model variance, not selection bias or label errors. Treat them as a floor on
  real uncertainty.
- Tier thresholds, interval widths and the 1960 fallback year are assumed values.
- The saved model is trained on synthetic labels. Do not point it at a real inventory and read the
  scores as meaningful.
- A low-priority tier does not mean a line is lead-free. Every tier-3 line is still unknown.

## What real data is needed before anyone relies on this

1. A real inventory export: line ID, address or parcel, install and construction records, known
   materials per side, with provenance for each record.
2. Verified-by-excavation (or equivalent physical) labels, including a **random sample** of
   unknown lines inspected specifically to measure and correct selection bias.
3. Re-training and re-calibration on that data, evaluation on a held-out random verified sample,
   and independent review by PA DEP or a qualified engineer.
4. Ongoing monitoring: as lines are verified, refit and compare predicted vs actual.
