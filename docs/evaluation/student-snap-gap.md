# PA college students who look SNAP-eligible but aren't in SNAP households

Issue #32. Data: ACS 2023 1-year PUMS, Pennsylvania. Code: [`ml/student_snap_gap/`](../../ml/student_snap_gap/README.md). As of Dec 11 2026.

## Headline

**About 66,500 Pennsylvania college students (±6,700, 90% MOE) look SNAP-eligible under the student rules. About 76% of them (±4 points), or roughly 50,900 students (±6,000), live in households that did not receive SNAP in the past year.**

This is a proxy. It is not a count of eligible students; see the caveats below before quoting it. The exact wording for public use is row E8 in [facts.md](../product/facts.md).

For comparison, GAO found 59% of potentially eligible students nationally did not report receiving SNAP (2020 data, F7). Our share is higher, but the definitions differ (GAO used a student survey with work-study and enrollment detail; we use a household flag in the ACS, which is known to under-report SNAP), so don't read the gap between the two as a PA finding.

## Who counts as "likely eligible"

All of these, from fields in the public file:

| Condition | PUMS field |
|---|---|
| Age 18–49 | `AGEP` |
| Enrolled in college, graduate or professional school | `SCHG` 15 or 16 |
| Lives in a housing unit, not group quarters (excludes dorms) | `TYPEHUGQ = 1` |
| Family income at or below 130% of the poverty line | `POVPIP <= 130` |
| At least one observable student exemption: usually works 20+ hours a week, **or** has an own child under 6, **or** is a single parent of a child under 12 | `WKHP`, `PAOC`, `RELSHIPP` |

Outcome: the household reports no SNAP in the past 12 months (`FS = 2`).

490 sample records meet the definition. Work hours carry most of it: 452 of 490 qualify through the 20-hour proxy (≈62,200 weighted, 80% not in SNAP), and 96 through the parent proxy (≈12,500, only 42% not in SNAP; parents are much more likely to be in a SNAP household). Before the exemption filter, there are ≈129,000 (±9,500) low-income college students in PA housing units, and 78% of them are not in SNAP households.

All estimates use person weights (`PWGTP`). The 90% margins of error use the 80 replicate weights with the Census successive-difference formula.

## Where

Region estimates (8 regions built from PUMA codes):

| Region | Sample n | Likely eligible | Not in SNAP households |
|---|---|---|---|
| Philadelphia | 74 | ≈15,000 | 68% ±13 pts (≈10,300) |
| Allegheny County | 75 | ≈11,600 | 86% ±7 pts (≈10,000) |
| Central (incl. Centre County) | 76 | ≈9,400 | 85% ±10 pts (≈8,000) |
| Southeast suburbs | 62 | ≈9,700 | 78% ±12 pts (≈7,500) |
| Northeast & Lehigh Valley | 86 | ≈9,900 | 74% ±8 pts (≈7,300) |
| South Central | 37 | ≈4,700 | 77% ±13 pts (≈3,600) |
| Southwest | 56 | ≈4,600 | 67% ±15 pts (≈3,100) |
| Northwest | 24 | ≈1,700 | 71% ±18 pts (≈1,200) |

The margins overlap a lot. The safe reading is that the gap is large everywhere, with Allegheny and Central PA (the Pitt and Penn State areas) at the high end.

![Map](../../ml/student_snap_gap/out/gap_by_puma.png)

**PUMA level:** 85 of 95 PUMAs have fewer than 10 sample records, so we publish no number for them. Eight have 10–29 records and are flagged unreliable. Only Centre County (n=46, 92% ±12 not in SNAP) and Pittsburgh North (n=45, 98% ±5) have 30 or more. The map fills each PUMA with its region's value and outlines the PUMAs that have their own estimate. The GeoJSON at `/api/insights/geo` carries every PUMA's value and status.

## The model

A logistic regression that predicts "household not receiving SNAP" among the 490 likely-eligible students, from age band, sex, race/ethnicity, region, work-hours band, parent status, undergraduate vs. graduate, public vs. private school, disability, and whether the student lives in a parent's household. Survey-weighted, L2-regularized, scikit-learn. PUMS has no full-time/part-time flag, so that feature isn't in the model.

**Evaluation.** Stratified holdout (25%, n=123), split by household so no household is in both train and test.

| Metric | Model | Baseline |
|---|---|---|
| Holdout AUC (weighted) | **0.76** | 0.50 (no information) |
| 4-fold CV AUC | 0.755 (range 0.69–0.80) | 0.50 |
| Holdout accuracy at 0.5 | 0.737 | 0.722 (always say "not in SNAP") |
| Brier score | 0.178 | 0.204 (predict the training share) |

**Honest read:** the model ranks students moderately well (AUC ≈ 0.76) but barely beats the majority-class baseline on accuracy, because three in four students are in the "not in SNAP" class anyway. The holdout is small, so the AUC could plausibly be anywhere from about 0.69 to 0.80. Calibration is fine at the ends and over-confident in the middle (predicted 0.73 vs. observed 0.54 in the second quintile; 0.93 vs. 0.77 in the fourth). Its value is in the coefficients, which say which groups to look at, not in individual predictions.

**Coefficients** (full-data fit; odds ratio > 1 means more likely to be **missing** SNAP, relative to the reference: age 18–21, male, White non-Hispanic, Philadelphia, works 35+ hours, not a parent, undergraduate, public school, no disability, not living in a parent's household):

| Feature | Odds ratio | Reading |
|---|---|---|
| Private college | 2.50 | More likely missing |
| Other / multiracial | 1.63 | More likely missing |
| Graduate student | 1.53 | More likely missing |
| Works 20–34 hrs (vs 35+) | 1.29 | Slightly more likely missing |
| Female | 0.44 | Less likely missing |
| Parent of young child | 0.37 | Less likely missing |
| Hispanic | 0.39 | Less likely missing |
| Works 0 hrs (qualifies as parent only) | 0.35 | Less likely missing |
| Lives in a parent's household | 0.21 | Less likely missing |
| Black | 0.19 | Less likely missing |

Region coefficients are small (odds ratios 0.57–1.23) once the other features are in.

**What it suggests for outreach:** the students most often missing SNAP look like working, childless students living on their own (not with parents), at private colleges or in grad school. Most of them qualify only through the 20-hour work exemption. Race coefficients describe who is already in SNAP households; they are not a reason to target or skip anyone.

## Caveats

- **Proxy population.** PUMS can't see work-study, half-time enrollment, meal plans, assets, or the exact SNAP household. Some counted students aren't eligible; some eligible students (e.g. students who qualify only through work-study, or eligible students living in group quarters, whom we exclude) are missed.
- **Household SNAP flag.** `FS` says whether anyone in the household got SNAP in the past 12 months. A student can be in a SNAP household without being on the case, or be on a case that ended mid-year.
- **ACS under-reports SNAP receipt**, which pushes the "not receiving" share up.
- **Work hours** are usual hours over the past 12 months, not current hours.
- **Parent links are approximate.** Men are linked to children only if they are the householder or the householder's spouse/partner.
- **Income** is family income against the poverty line, not SNAP's gross-income test for the SNAP household.
- **2023 data, before H.R. 1.** The student rules themselves didn't change, but PA's SNAP caseload did (F4).
- **Small samples** at the PUMA level; see suppression above.

## Use and misuse

For deciding **where to put outreach** (which campuses, regions, and groups to reach with "you may qualify for SNAP" information). Never for scoring, ranking, or screening an individual; the model has no individual-level validity and runs on survey records, not applicants. Nothing in CoverageKeeper calls this model on a user.

## Reproduce

```bash
cd ml/student_snap_gap && uv sync && uv run python run.py
```
