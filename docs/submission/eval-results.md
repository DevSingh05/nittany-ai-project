# CoverageKeeper evaluation results

Rules section regenerated 2026-12-11; first generated 2026-12-10 by `backend/evals/` (branch `17-rubric-gaps`). Rerun:

```bash
cd backend
uv run python -m evals.run_rules
uv run python -m evals.run_extraction   # needs ANTHROPIC_API_KEY or GEMINI_API_KEY, DEMO_MODE=false
```

**How the rules scenarios were labeled.** Each expected result was written from the policy text (H.R. 1; 42 CFR 435.551-558; 7 U.S.C. 2015; 7 CFR 273.5, 273.7, 273.24; PA DHS guidance), starting from a fully described person who meets nothing and changing one or two facts. **Limitation:** our team wrote both the rules and the labels from the same reading of the policy, so this checks that the code does what we believe the policy says, not that our reading is right. That second check is the 50-case set to be reviewed by a legal aid partner for the MVP.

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

## Extraction (Claude vision on the 7 sample documents)

**Not run yet**: needs an API key. 16 ground-truth fields across 7 documents (paystub hours and income, notice dates, county, caregiver status, enrollment level). Paste the output of `uv run python -m evals.run_extraction` here.

Even when it runs, this is a weak test: the 7 documents are clean PNGs rendered by `backend/scripts/make_demo_docs.py` from the same records used as ground truth, and the harness only runs against Claude (it skips without `ANTHROPIC_API_KEY`, so the Gemini path isn't scored). What it doesn't cover is listed in the [model card](../model-card.md#10-not-yet-measured).
