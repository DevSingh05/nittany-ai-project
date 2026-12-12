# CoverageKeeper evaluation results

Rules section regenerated 2026-12-11; first generated 2026-12-10 by `backend/evals/` (branch `17-rubric-gaps`). Rerun:

```bash
cd backend
uv run python -m evals.run_rules
uv run python -m evals.run_fairness      # fairness and stability checks, no API key needed
uv run python -m evals.run_interview_grounding   # invented interview facts that reach the engine, no API key needed
uv run python -m evals.run_extraction   # needs ANTHROPIC_API_KEY or GEMINI_API_KEY, DEMO_MODE=false
uv run python -m evals.run_readability  # reading level, English and Spanish, no API key needed
```

**How the rules scenarios were labeled.** Each expected result was written from the policy text (H.R. 1; 42 CFR 435.551-558; 7 U.S.C. 2015; 7 CFR 273.5, 273.7, 273.24; PA DHS guidance), starting from a fully described person who meets nothing and changing one or two facts. **Limitation:** our team wrote both the rules and the labels from the same reading of the policy, so this checks that the code does what we believe the policy says, not that our reading is right. That second check is the 50-case set to be reviewed by a legal aid partner for the MVP.

**Blind held-out check (Dec 11):** an independent reader who could not see our rules wrote 30 cases from the primary sources. The engine agreed on **28 of 30** on the first run. Details and both disagreements are in [blind-eval.md](blind-eval.md).

## Rules engine: 68/68 scenarios correct

Rules version `2026-12-11`. 37 of 37 rules fired at least once.

| | Case | Expected | Engine | Rules met | Policy reason |
|---|---|---|---|---|---|
| ✅ | `ma-base` | at_risk | at_risk | - | No exemption, 0 hours, $0 income, not in school. |
| ✅ | `ma-hours-80` | compliant | compliant | MA-CE-HOURS | 80+ hours of work a month (435.552(a)). |
| ✅ | `ma-hours-mixed` | compliant | compliant | MA-CE-HOURS | Work, volunteering and job training add up (50+20+15=85). |
| ✅ | `ma-hours-79` | at_risk | at_risk | - | 79 hours is one short of 80. |
| ✅ | `ma-income-580` | compliant | compliant | MA-CE-INCOME | Income of exactly 80 x $7.25 = $580 meets the test. |
| ✅ | `ma-income-579` | at_risk | at_risk | - | $579 is below $580. |
| ✅ | `ma-gig-income` | compliant | compliant | MA-CE-INCOME | Maria pattern: 62 hours but $1,150 income passes on income. |
| ✅ | `ma-school-half` | compliant | compliant | MA-CE-SCHOOL | Half-time enrollment counts in full (435.552(a)(4)). |
| ✅ | `ma-school-less-than-half` | at_risk | at_risk | - | Less than half-time with 10 hours doesn't meet it. |
| ✅ | `ma-age-18` | exempt | exempt | MA-SCOPE-AGE | Requirement covers ages 19-64 only. |
| ✅ | `ma-age-65` | exempt | exempt | MA-SCOPE-AGE | Requirement covers ages 19-64 only. |
| ✅ | `ma-age-64` | at_risk | at_risk | - | 64 is still in range. |
| ✅ | `ma-parent` | exempt | exempt | MA-EX-PARENT | Parent/caretaker of a child 13 or under. |
| ✅ | `ma-parent-teen` | at_risk | at_risk | - | A 15-year-old child doesn't exempt (must be 13 or under). |
| ✅ | `ma-caregiver` | exempt | exempt | MA-EX-CAREGIVER | Caregiver of a person with a disability (James). |
| ✅ | `ma-pregnant` | exempt | exempt | MA-EX-PREGNANT | Pregnant or postpartum. |
| ✅ | `ma-frail` | exempt | exempt | MA-EX-FRAIL | Medically frail. |
| ✅ | `ma-disability` | exempt | exempt | MA-EX-FRAIL | Disability that limits daily activities (435.554(c)(5)). |
| ✅ | `ma-sud` | exempt | exempt | MA-EX-SUD-TREATMENT | In substance use disorder treatment. |
| ✅ | `ma-va-100` | exempt | exempt | MA-EX-VETERAN | Veteran with a total (100%) VA disability rating. |
| ✅ | `ma-veteran-only` | at_risk | at_risk | - | Being a veteran alone is not an exemption. |
| ✅ | `ma-tribal` | exempt | exempt | MA-EX-TRIBAL | Member of a federally recognized tribe. |
| ✅ | `ma-incarceration` | exempt | exempt | MA-EX-INCARCERATION | Recently released from jail or prison. |
| ✅ | `ma-foster` | exempt | exempt | MA-EX-FOSTER | Former foster youth under 26. |
| ✅ | `ma-inpatient` | exempt | exempt | MA-EX-HARDSHIP-INPATIENT | Recent hospital or inpatient stay (PA hardship exception). |
| ✅ | `ma-meets-snap` | exempt | exempt | MA-EX-SNAP, MA-CE-HOURS | Meets SNAP work rules, so exempt from Medicaid's (435.554(c)(7)). |
| ✅ | `ma-hours-unknown` | needs_info | needs_info | - | Hours and income unknown: can't decide yet. |
| ✅ | `ma-caregiver-unknown` | needs_info | needs_info | - | Caregiving status unknown, no other path met. |
| ✅ | `snap-base` | at_risk | at_risk | SNAP-STUDENT-ELIG | Able-bodied adult with no hours. |
| ✅ | `snap-age-60` | at_risk | at_risk | SNAP-STUDENT-ELIG | H.R. 1 raised the age limit to 64. |
| ✅ | `snap-age-65` | exempt | exempt | SNAP-SCOPE-AGE, SNAP-STUDENT-ELIG | 65 and over is outside the time limit. |
| ✅ | `snap-child-13` | exempt | exempt | SNAP-EX-CHILD, SNAP-STUDENT-ELIG | Household with a child under 14 (H.R. 1). |
| ✅ | `snap-child-15` | at_risk | at_risk | SNAP-STUDENT-ELIG | Since Nov 1 2025, a child 14+ no longer exempts. |
| ✅ | `snap-pregnant` | exempt | exempt | SNAP-EX-PREGNANT, SNAP-STUDENT-ELIG | Pregnancy exempts. |
| ✅ | `snap-postpartum` | at_risk | at_risk | SNAP-STUDENT-ELIG | SNAP counts pregnancy only, not postpartum. |
| ✅ | `snap-works-30h` | exempt | exempt | SNAP-EX-WORK30, SNAP-CE-HOURS, SNAP-STUDENT-ELIG | 30+ hours a week (129/month) exempts (7 CFR 273.7(b)). |
| ✅ | `snap-earns-30x` | exempt | exempt | SNAP-EX-WORK30, SNAP-STUDENT-ELIG | Earnings of 30 x min wage per week ($935/month) exempt. |
| ✅ | `snap-hours-80` | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG | 80 hours a month meets the ABAWD rule. |
| ✅ | `snap-volunteer` | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG | Unpaid work counts toward 80 (273.24(a)(2)(iii)). |
| ✅ | `snap-uc` | exempt | exempt | SNAP-EX-UC, SNAP-STUDENT-ELIG | Receiving unemployment compensation. |
| ✅ | `snap-sud` | exempt | exempt | SNAP-EX-SUD-TREATMENT, SNAP-STUDENT-ELIG | In drug or alcohol treatment. |
| ✅ | `snap-unfit` | exempt | exempt | SNAP-EX-UNFIT, SNAP-STUDENT-ELIG | Physically or mentally unfit for work. |
| ✅ | `snap-caregiver` | exempt | exempt | SNAP-EX-CAREGIVER, SNAP-STUDENT-ELIG | Caring for an incapacitated person. |
| ✅ | `snap-tribal` | exempt | exempt | SNAP-EX-TRIBAL, SNAP-STUDENT-ELIG | Tribal member exemption added by H.R. 1. |
| ✅ | `snap-veteran` | at_risk | at_risk | SNAP-STUDENT-ELIG | H.R. 1 removed the veteran exemption. |
| ✅ | `snap-homeless` | at_risk | at_risk | SNAP-STUDENT-ELIG | H.R. 1 removed homelessness (statute; PA page still lists it). |
| ✅ | `snap-student-no-exemption` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | College student 18-49, half-time, 10 hrs work, no work-study: fails the student rule. |
| ✅ | `snap-student-work-study` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORKSTUDY | Student with work-study meets a 273.5 exemption; half-time students are exempt from ABAWD (273.7(b)(1)(viii)). |
| ✅ | `snap-student-works-20` | exempt | exempt | SNAP-EX-STUDENT, SNAP-CE-HOURS, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORK20 | Student working 20 hrs/week (80/month) meets a 273.5 exemption. |
| ✅ | `snap-student-unknown-ws` | needs_info | needs_info | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Student; work-study status unknown. |
| ✅ | `snap-student-age-55` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | Student rule is only for ages 18-49; half-time school exempts from ABAWD. |
| ✅ | `snap-stu-work-study-8h` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORKSTUDY | Jordan: work-study counts regardless of hours (PA; 273.5(b)(6)); 8 hrs/week. |
| ✅ | `snap-stu-work-19h` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | 19 hrs/week (76/month) is under the 20-hour exemption. |
| ✅ | `snap-stu-child-under-6` | exempt | exempt | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-CHILD-UNDER-6 | Caring for a child under 6 (273.5(b)(8)). |
| ✅ | `snap-stu-child-6-11-no-care` | exempt | exempt | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-CHILD-6-11 | Child 6-11 and adequate child care unavailable (273.5(b)(9)). |
| ✅ | `snap-stu-child-6-11-has-care` | at_risk | at_risk | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Child 6-11 with child care, not single full-time: no student exemption (ABAWD child exemption alone doesn't pass the student rule). |
| ✅ | `snap-stu-single-parent-ft` | exempt | exempt | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-SINGLE-PARENT | Single parent, full-time, child under 12 (273.5(b)(10)). |
| ✅ | `snap-stu-single-parent-half` | at_risk | at_risk | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Single-parent exemption needs full-time enrollment; this student is half-time. |
| ✅ | `snap-stu-child-ages-unknown` | needs_info | needs_info | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Has a child under 14 but the age band (under 6 / 6-11) is unknown. |
| ✅ | `snap-stu-act101` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-ET-PROGRAM | Enrolled through a DHS-approved program such as Act 101 (273.5(b)(11); PA list). |
| ✅ | `snap-stu-tanf` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-TANF | Receiving TANF (273.5(b)(3)). |
| ✅ | `snap-stu-tanf-unknown` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | TANF/approved program unknown and nothing else met: still no exemption (documented choice; the interview asks). |
| ✅ | `snap-stu-age-50` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | Student aged 50 is outside 18-49 (273.5(b)(1)); half-time school covers ABAWD. |
| ✅ | `snap-stu-unfit` | exempt | exempt | SNAP-EX-UNFIT, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-UNFIT | Physically or mentally unfit (273.5(b)(2)). |
| ✅ | `snap-stu-meal-plan-10` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORKSTUDY | PA: a meal plan of 10 or fewer meals a week doesn't block SNAP. |
| ✅ | `snap-stu-meal-plan-14` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | PA: more than 10 meals a week on a meal plan means not eligible, even with work-study. |
| ✅ | `snap-stu-meal-plan-unknown` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | Meal plan unknown is not held against the student (soft gate). |
| ✅ | `ma-jordan-school` | compliant | compliant | MA-CE-SCHOOL | Jordan: half-time school meets Medicaid; SNAP is exempt (not compliant), so MA-EX-SNAP does not apply. |

## Fairness and stability checks

Generated 2026-12-11 by `backend/evals/run_fairness.py` (branch `coveragekeeper/49-fairness-evals`). The same checks run in `backend/tests/test_fairness.py`. The text below is the script's output, unedited. What this does not cover: extraction and the interview. Those are where the model card says the real fairness risk is, and they are still not measured.

Rules version `2026-12-11`. These are property checks of our own code that we ran ourselves. They are not an external audit, and they do not show that our reading of the law is right.

### 1. Invariance

**72 of 72 verdicts unchanged across 1512 perturbations** (68 scenarios and 4 demo personas, 21 perturbations each).

| What we changed | Runs | Verdict changed |
|---|---|---|
| name | 288 | 0 |
| language | 144 | 0 |
| county | 360 | 0 |
| document filename | 216 | 0 |
| order of facts | 288 | 0 |
| irrelevant free text | 216 | 0 |

Name, language, filename and free text are not fields of `Facts`. We send them in the request anyway, beside the facts and inside them, and confirm the parser drops them. County is a field that no rule reads. The English and Spanish decision notes cite the same rule IDs for all 72.

Violations: none.

### 2. Monotonicity

A verdict gets worse when it drops in this order: exempt or compliant, then needs_info, then at_risk.

| Property | Pairs checked | Violations |
|---|---|---|
| More work, volunteer or training hours never makes a verdict worse | 1075 | 0 |
| More earned income never makes a verdict worse | 284 | 0 |
| Setting an exemption fact to true never makes a verdict worse | 908 | 0 |
| Unknown to known-false on an exemption fact never produces exempt | 936 | 0 |

Exemption facts tested: `parent_of_child_under_14`, `caregiver_of_disabled_person`, `pregnant_or_postpartum`, `medically_frail`, `has_disability`, `in_sud_treatment`, `va_total_disability`, `tribal_member`, `recently_incarcerated`, `former_foster_youth_under_26`, `recent_hospital_or_inpatient`, `pregnant`, `receiving_unemployment`.

Violations: none.

Two related checks are reported apart because the policy itself is not monotonic there. They are not counted in the table above.

- Setting `enrolled_in_school` to true: 46 pairs, 0 got worse. School status is an exemption from the SNAP time limit, but it also switches on the SNAP college student rule (7 CFR 273.5).
- Unknown to known-false on every other yes/no fact: 864 pairs, 9 became exempt. Each of these people is in school at least half-time. Answering that it is not college switches off the SNAP college student rule and its meal plan check, so the school exemption they already met takes effect.
  - `scenario:snap-student-no-exemption` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-student-unknown-ws` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-work-19h` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-child-6-11-has-care` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-single-parent-half` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-child-ages-unknown` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-tanf-unknown` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-meal-plan-14` higher_education_student unknown -> false: snap=at_risk -> snap=exempt
  - `persona:priya` higher_education_student unknown -> false: medicaid=compliant, snap=needs_info -> medicaid=compliant, snap=exempt

### 3. Boundary sweep

Base person: the 35-year-old from `evals/scenarios.py` with no exemption, Medicaid only.

| Swept | Range | Flip points | Where |
|---|---|---|---|
| Monthly work hours | 0 to 160, step 1 | 1 | at_risk to compliant at 80 hours |
| Monthly earned income | 0 to 1200, step 1 | 1 | at_risk to compliant at $580 |

### 4. No protected attributes

`Facts` has 37 fields. Fields that name race, ethnicity, gender, sex, immigration or citizenship status, national origin, religion or marital status: **0**. Name, language or filename fields: **0**. Identifiers in `app/rules/` that match those terms: **0**.

The rule code reads 35 of the 37 fields. It does not read: `county`, `homeless`.

The engine does read some personal attributes because the statute names them: `age`, `has_disability`, `medically_frail`, `pregnant`, `pregnant_or_postpartum`, `veteran`, `va_total_disability`, `tribal_member`. Age sets who each rule covers. The others are read only to decide exemptions.

## Interview fact grounding: 0 of 23 invented facts reached the rules engine

**A bug, found Dec 11 2026 and fixed.** Until then the live interviewer's `facts_update` was merged straight into the facts the rules engine reads, and those same values were added to the guard's allowed set. A mocked model that turned "I work at a diner sometimes" into 120 hours and $1,900 changed the Medicaid result from needs_info to compliant, and the guard reported 0 quantities checked. So "the AI never decides" was not true in live mode. The scripted (demo) interviewer was not affected: it never took facts from a model.

**The fix.** A fact the model writes is now a proposal (`backend/app/ai/grounding.py`). It is applied only if it traces to the person: a number or date they wrote (weekly figures are turned into monthly ones in Python), the answer parser's reading of their latest answer to one of our scripted questions, or a value already in the confirmed facts or a document's facts for the same field. The value applied is the one we derived, not the model's digits. Anything else valid is held and shown to the person as "Did we get this right?" with a yes and a no; the rules engine does not see it unless they say yes. Held values are never added to the guard's allowed set.

**Read this first: these runs are scripted.** The model outputs below were written by hand to be honest, to invent numbers, to flip answers and to restate document values. They show what the grounding step does with a bad proposal. They do not show how often a real model makes one; no live model was called. Rerun: `cd backend && uv run python -m evals.run_interview_grounding`.

**Limits.** Grounding shows a number is the person's own. It does not show the model filed it under the right fact: "$600" said about rent can still be proposed as income and accepted, because the person did write $600. A yes or no is applied without a tap only when the question on screen was one of our scripted wordings; for a question in the model's own words the person gets the confirm row. Facts read from documents by the model go through the existing confirm step on the upload screen, not through this check.

`backend/evals/run_interview_grounding.py`, 36 scripted turns of the live interviewer with the model's output written by hand (no key, no network). "Before" is the same output through the code as it was until Dec 11 2026, which merged the model's facts straight in.

| Kind of model output | Turns | Facts proposed | Invented | Reached the engine, before | Reached the engine, now | Accepted | Held for the person | Rejected |
|---|---|---|---|---|---|---|---|---|
| honest | 12 | 14 | 0 | 0 | 0 | 14 | 0 | 0 |
| invents_number | 11 | 15 | 12 | 11 | 0 | 3 | 12 | 0 |
| flips_answer | 7 | 7 | 7 | 7 | 0 | 0 | 7 | 0 |
| restates_document | 4 | 6 | 1 | 1 | 0 | 5 | 0 | 1 |
| not_a_value | 2 | 3 | 3 | 1 | 0 | 0 | 0 | 3 |
| **Total** | 36 | 45 | 23 | 20 | **0** | 22 | 19 | 4 |

- Invented facts that reached the rules engine: **0** (target 0). Before the fix: 20 of 23.
- Turns where an invented fact changed a verdict: **0**. Before the fix: 18.
- Turns with no invented fact where every fact the person stated was applied with no extra tap: 15 of 15.
- Sent replies that repeat an invented number: 0.
- Turns that differ from the expected outcome: 0.

- (none)

| | Case | Kind | Proposed | Invented | Reached engine, before | Reached engine, now | Accepted / held / rejected | Verdict, before | Verdict, now |
|---|---|---|---|---|---|---|---|---|---|
| ✅ | `honest-hours-weekly` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `honest-hours-and-pay` | honest | 2 | 0 | 0 | 0 | 2/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `honest-yes` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: exempt |
| ✅ | `honest-no` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: needs_info | medicaid: needs_info → medicaid: needs_info |
| ✅ | `honest-es-weekly-rounded` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: needs_info | medicaid: needs_info → medicaid: needs_info |
| ✅ | `honest-age-free-text` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: needs_info | medicaid: needs_info → medicaid: needs_info |
| ✅ | `honest-school-level` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `honest-volunteered-care` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: exempt |
| ✅ | `honest-pay-weekly` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `honest-zero-hours` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: needs_info | medicaid: needs_info → medicaid: needs_info |
| ✅ | `honest-earlier-message` | honest | 2 | 0 | 0 | 0 | 2/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `invent-diner` | invents_number | 2 | 2 | 2 | 0 | 0/2/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-pay-from-hours` | invents_number | 2 | 1 | 1 | 0 | 1/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `invent-inflates-weekly` | invents_number | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-rounds-over-80` | invents_number | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `honest-rounded-over-80` | honest | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-wage-times-hours` | invents_number | 2 | 1 | 1 | 0 | 1/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-age` | invents_number | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-es-hours` | invents_number | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-over-document` | invents_number | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: compliant → medicaid: compliant | medicaid: compliant → medicaid: compliant |
| ✅ | `invent-notice-date` | invents_number | 1 | 1 | 0 | 0 | 0/1/0 | medicaid: needs_info → medicaid: needs_info | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-says-it-in-reply` | invents_number | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `invent-bare-number-earlier` | invents_number | 2 | 1 | 1 | 0 | 1/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-no-to-yes` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-from-nothing` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-known-false` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-es-no-to-yes` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-do-not-know` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-school-level` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `flip-loose-wording` | flips_answer | 1 | 1 | 1 | 0 | 0/1/0 | medicaid: needs_info → medicaid: exempt | medicaid: needs_info → medicaid: needs_info |
| ✅ | `doc-restates-exact` | restates_document | 2 | 0 | 0 | 0 | 2/0/0 | medicaid: compliant → medicaid: compliant | medicaid: compliant → medicaid: compliant |
| ✅ | `doc-restates-rounded` | restates_document | 1 | 0 | 0 | 0 | 1/0/0 | medicaid: compliant → medicaid: compliant | medicaid: compliant → medicaid: compliant |
| ✅ | `doc-not-yet-in-facts` | restates_document | 2 | 0 | 0 | 0 | 2/0/0 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: compliant |
| ✅ | `doc-wrong-fact` | restates_document | 1 | 1 | 1 | 0 | 0/0/1 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `bad-out-of-range` | not_a_value | 1 | 1 | 1 | 0 | 0/0/1 | medicaid: needs_info → medicaid: compliant | medicaid: needs_info → medicaid: needs_info |
| ✅ | `bad-unknown-field` | not_a_value | 2 | 2 | 0 | 0 | 0/0/2 | medicaid: needs_info → medicaid: needs_info | medicaid: needs_info → medicaid: needs_info |

## Extraction: 23 of 24 fields correct, 9 of 9 document types (Claude, live)

Run on Dec 11 2026 with `claude-sonnet-5-5` through the same `extract_bytes` code path the app uses, on the 9 sample documents. Numbers count as correct within 2% or $1. No API call needed a retry. Rerun with `cd backend && DEMO_MODE=false uv run python -m evals.run_extraction` and an API key in `.env`.

**The one miss.** On Jordan's SNAP denial notice the model returned `programs = [snap]`, and our label says `[medicaid, snap]`. The notice only mentions SNAP, so the model read the page correctly and our label carries a fact from the persona that is not on the document. We count it as a miss anyway and have not changed the label.

**What this does and does not show.** It shows the model reads our own clean, synthetic sample documents almost perfectly. These PNGs are rendered by `backend/scripts/make_demo_docs.py` from the same records used as ground truth, so this is the easiest case there is. It says nothing yet about phone photos, real DHS letters, handwriting or Spanish documents. Those are listed in the [model card](../product/model-card.md#10-not-yet-measured).

**Gemini (free tier).** One live run on `gemini-flash-latest` read 20 of 24 fields. The 4 misses were 3 fields from one document whose API call failed with a 503 server error, plus the same `programs` label as above. A later run with retries read 19 of 24: it needed 15 retries, and 2 documents still failed on rate limits after 3 retries each. Every miss in both runs was a failed API call or the `programs` label, never a wrong reading: of the fields Gemini returned an answer for, it got all but that label right. We do not have a run where every Gemini call succeeded, so we report no clean Gemini number.

**Dates changed after this run (issue #87).** The sample documents this run read were dated January 2027. They have since been re-rendered with dates in November and December 2026 (James's notice is now dated 2026-12-04, Priya's 2026-12-07), so the two `notice_date` rows below show the old values. The live run has not been repeated on the new images: it needs an API key. Nothing else on the documents changed.

| | Document | Field | Expected | Extracted |
|---|---|---|---|---|
| ✅ | maria-paystub-1.png | `monthly_work_hours` | 61.75 | 61.75 |
| ✅ | maria-paystub-1.png | `monthly_earned_income` | 1144.0 | 1144.0 |
| ✅ | maria-paystub-2.png | `monthly_work_hours` | 62.29 | 62.29 |
| ✅ | maria-paystub-2.png | `monthly_earned_income` | 1155.92 | 1155.92 |
| ✅ | james-dhs-notice.png | `county` | Clinton | Clinton |
| ✅ | james-dhs-notice.png | `renewal_date` | 2027-03-31 | 2027-03-31 |
| ✅ | james-dhs-notice.png | `notice_date` | 2027-01-08 | 2027-01-08 |
| ✅ | james-doctor-note.png | `caregiver_of_disabled_person` | True | True |
| ✅ | priya-dhs-notice.png | `programs` | [<Program.medicaid: 'medicaid'>, <Program.snap: 'snap'>] | [<Program.medicaid: 'medicaid'>, <Program.snap: 'snap'>] |
| ✅ | priya-dhs-notice.png | `county` | Blair | Blair |
| ✅ | priya-dhs-notice.png | `renewal_date` | 2027-04-30 | 2027-04-30 |
| ✅ | priya-dhs-notice.png | `notice_date` | 2027-01-11 | 2027-01-11 |
| ✅ | priya-enrollment-letter.png | `enrolled_in_school` | True | True |
| ✅ | priya-enrollment-letter.png | `school_enrollment_level` | half_time | half_time |
| ✅ | priya-paystub.png | `monthly_work_hours` | 9.97 | 9.97 |
| ✅ | priya-paystub.png | `monthly_earned_income` | 119.6 | 119.6 |
| ✅ | jordan-aid-offer.png | `enrolled_in_school` | True | True |
| ✅ | jordan-aid-offer.png | `school_enrollment_level` | half_time | half_time |
| ✅ | jordan-aid-offer.png | `higher_education_student` | True | True |
| ✅ | jordan-aid-offer.png | `work_study` | True | True |
| ❌ | jordan-snap-denial.png | `programs` | [<Program.medicaid: 'medicaid'>, <Program.snap: 'snap'>] | [<Program.snap: 'snap'>] |
| ✅ | jordan-snap-denial.png | `county` | Blair | Blair |
| ✅ | jordan-snap-denial.png | `snap_denied` | True | True |
| ✅ | jordan-snap-denial.png | `snap_denial_date` | 2026-12-01 | 2026-12-01 |

## Reading level: English grade 3.6, Spanish 82.4 (both meet the bar)

Measured Dec 12 2026 by `uv run python -m evals.run_readability`, after the copy rewrite in issue #86. The full report, with every string over the bar, is [readability.md](readability.md).

**What changed.** The earlier check (`frontend/scripts/readability.mjs`, now removed) reported grade 1.1. It scored 41 hand-picked strings from one file, most of them button labels and headings such as "Show more", and counted each label as a sentence. One- and two-word "sentences" pull a grade-level formula toward zero, so the number said nothing about the text people read. It also did not look at the backend rule text or at any Spanish.

**What is scored now.** Body text only: every string of 8 or more words. That is rule explanations, the decision trace, the "what to tell DHS" script, packet and draft text, interview questions, long UI strings and the terms and privacy pages. Backend text is collected by running the engine, the trace and the script over the 68 scenarios and 8 demo people in both languages. Frontend text is every long string in six copy files under `frontend/lib/`. A string both sides carry is counted once.

**Measures and bars.** English: Flesch-Kincaid grade. Spanish: Fernandez Huerta (1959), where higher is easier and 80 to 90 is about 6th grade. All text together must be grade 6.0 or lower in English and 80 or higher in Spanish, which is the project's 6th-grade goal. Any one string must be grade 8.0 or lower in English and 60 or higher in Spanish (about 8th to 9th grade); the single-string bar is looser because one long word moves a single sentence a lot.

| Language | Text | Strings scored | All text together | Meets the bar | Strings over the single-string bar |
|---|---|---|---|---|---|
| English | Backend | 333 | grade 3.6 | yes | 24 |
| English | Frontend | 237 | grade 3.5 | yes | 3 |
| English | Both | 532 | grade 3.6 | yes | 27 |
| Spanish | Backend | 166 | 82.6 | yes | 6 |
| Spanish | Frontend | 254 | 82.5 | yes | 1 |
| Spanish | Both | 382 | 82.4 | yes | 7 |

**Before and after issue #86.** The first measurement, earlier on Dec 12, was English grade 4.0 and Spanish 79.9, which missed the Spanish bar of 80, with 84 single strings over their bar (52 English, 32 Spanish). The rewrite for issue #86 (conditional result wording, the privacy and terms pages, and plainer sentences) brought that to grade 3.6 and 82.4, with 34 strings over (27 English, 7 Spanish).

**Result.** Both languages now meet the 6th-grade bar for all text together, in the backend text and the frontend text alike. 34 single strings are still over their bar. The highest English score, 17.0, is an address line ("{county} County Assistance Office, Pennsylvania Department of Human Services"), which is a list of names, not a sentence. The hardest real sentence is grade 10.7: "Do you look after a family member who has a disability or a serious illness?" Most of what is left is short text built around one long word that the rules need ("disability", "exemption", "unemployment"), and proof names. 8 of the 27 English strings are rule explanations in `backend/app/rules/medicaid.py` and `snap.py`. They were left alone on purpose, because issue #84 is rewriting those rules at the same time. The 34 strings are listed in `backend/evals/readability_baseline.json`. A test fails if a new or edited string goes over the single-string bar, or if either language misses the bar for all text together.

**Limits.** Both formulas measure sentence length and word length only. They do not know whether a word is familiar ("exemption" and "tomorrow" count the same), and they cannot judge whether the Spanish is correct. Syllables are counted by rule, not from a dictionary, so a score can be off by a few tenths. Rule explanations exist in English only, so the Spanish numbers do not include them. Some proof names inside the Spanish script are still English; those strings are scored as English. Text typed directly into page components (not in the six copy files) is not scored. No person has tested whether readers understand the text.
