# CoverageKeeper evaluation results

Rules, DHS examples and fairness sections regenerated 2026-12-12 for rules version `2026-12-12` (issue #84), and the rules and fairness sections again the same day for the time model (issue #85); first generated 2026-12-10 by `backend/evals/`. Rerun:

```bash
cd backend
uv run python -m evals.run_rules
uv run python -m evals.run_blind         # 30 cases written by a separate reader
uv run python -m evals.run_handbook      # 17 worked examples from DHS's own documents
uv run python -m evals.run_fairness      # fairness and stability checks, no API key needed
uv run python -m evals.run_interview_grounding   # invented interview facts that reach the engine, no API key needed
uv run python -m evals.run_extraction   # needs ANTHROPIC_API_KEY or GEMINI_API_KEY, DEMO_MODE=false
uv run python -m evals.run_readability  # reading level, English and Spanish, no API key needed
```

**How the rules scenarios were labeled.** Each expected result was written from the policy text (H.R. 1; 42 CFR 435.551-558; 7 U.S.C. 2015; 7 CFR 273.5, 273.7, 273.24; the PA DHS SNAP Handbook chapters 514, 535 and 536; PA DHS guidance), starting from a fully described person who meets nothing and changing one or two facts. **Limitation:** our team wrote both the rules and the labels from the same reading of the policy, so this checks that the code does what we believe the policy says, not that our reading is right. That second check is the 50-case set to be reviewed by a legal aid partner for the MVP.

**False OK.** Every rules eval now prints a false-OK count: cases where the engine says exempt or compliant and the reference says at_risk or needs_info. It is the error that can cost someone their coverage or food, so it is reported apart from plain disagreement.

| Eval | Who wrote the expected answers | Agreement | False OK |
|---|---|---|---|
| `run_rules` | Our team (self-graded) | 125 of 125 | 0 |
| `run_blind`, stored facts | A separate AI reader, Dec 11 | 19 of 30 | 0 |
| `run_blind`, new facts answered "no" | Same labels, same reader | 29 of 30 | 0 |
| `run_handbook` | DHS (outcomes printed in the SNAP Handbook and Policy Clarifications); we entered the facts | 16 of 17 | 1 |

**What changed on Dec 12 (issue #84).** The rules were checked line by line against the PA SNAP Handbook, DHS's Medicaid pages, the Aug 26 2026 DHS briefing, the CM 710 letter, 42 CFR 435.552 and 435.554, and Massachusetts v. Oz (D. Mass. Oct. 29 2026). Six rules were added and four rebuilt. The scenario set grew from 68 to 108. Two expected results changed, each with its source:

| Scenario | Was | Now | Source |
|---|---|---|---|
| `snap-homeless` | at_risk | exempt | Policy Clarification PFS-22526-536: "all homeless individuals are exempt from the PEER time limit regardless of how long they have been homeless." |
| `ma-disability` | exempt | needs_info | 42 CFR 435.554(c)(5)(i)(A)-(E): medically frail is five named categories. "Has a disability" alone is none of them, so the engine asks which. |

Three scenarios kept their expected result with more specific facts: `ma-meets-snap` now states the person gets SNAP, `snap-stu-act101` names the program, `snap-veteran` states there is no VA rating.

**The one false OK (`hb-536.2-father-shared-custody`).** The Handbook's second example in 536.2 is a father whose 13-year-old is already counted in the mother's SNAP household; DHS says he cannot claim the child exemption. Entered the way he would answer our question ("do you care for a child under 14 who lives with you?"), the engine says exempt. `Facts` has no way to say a child is on another SNAP case. Not fixed in this change. The rule's text now warns about it.

**What changed on Dec 12 (issue #85, the time model).** The engine used to score one undated month. It now also knows which months count. The rule, from DHS: a new applicant shows "the month before the month you applied"; a renewing enrollee shows "at least one month since your last renewal" (FAQ 11), within "one of the six months since last renewal" (DHS briefing, Aug 26 2026, slide 9). When a person gives a month-by-month history and a renewal or application date, each way of complying is judged on their best month in the window. With no history the engine does what it did before.

- **No existing result changed.** All 108 earlier scenarios, the 30 blind cases and the 17 DHS examples give the same status as before. The pinned snapshot (`backend/tests/golden/engine_snapshot.json`) and the `EVALUATE_DIGEST` in `backend/tests/test_explain.py` were not re-taken: with the new `timeline` field left out, every hash still matches.
- **17 scenarios added** (`ma-time-*`), 125 in all, false OK still **0**. They cover one qualifying month among low months, an income month, no qualifying month, a good month that is too old, the two edge months, an unknown month, history against the undated number, the fallbacks, an exemption with a low history, a last renewal that shortens the window, both applicant cases, hold harmless, and a month before 2027.
- **Two choices that are ours, not DHS's.** (1) DHS has not said whether the month a renewal is due, or the sixth month before it, counts. The engine never counts either, and the screen says "ask DHS". (2) Hold harmless does not turn `at_risk` into a pass. The status stays `at_risk` and the dates say that coverage cannot end for the work rule before July 1 2027.
- Every date rule, its source, quote and status is in `backend/app/policy_packs/PA.json` (`date_rules`) and in [facts.md](../product/facts.md#date-rules-the-time-model).

**Blind held-out check (Dec 11, rerun Dec 12):** an independent reader who could not see our rules wrote 30 cases from the primary sources. On the stored facts the engine now agrees on **19 of 30** (it was 28 of 30), with **0** false OK (it was 1). The drop is the engine asking about facts that did not exist when the set was written, not a wrong verdict. Details are in [blind-eval.md](blind-eval.md).

## Rules engine: 125/125 scenarios correct

Rules version `2026-12-12`. 43 of 43 rules fired at least once. The labels are our own (self-graded).

False OK (engine says exempt or compliant, label says otherwise): **0**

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
| ✅ | `ma-disability` | needs_info | needs_info | - | A disability in general is not one of the five medically frail categories; ask which (435.554(c)(5)(i)(A)-(E)). Was `exempt` before issue #84. |
| ✅ | `ma-disability-adl` | exempt | exempt | MA-EX-FRAIL | Disability that significantly impairs an activity of daily living (435.554(c)(5)(i)(D)); no separate work-impairment test after Massachusetts v. Oz (D. Mass. Oct. 29 2026). |
| ✅ | `ma-frail-ssa-disabled` | exempt | exempt | MA-EX-FRAIL | Blind or disabled under SSA sec. 1614 ((c)(5)(i)(A)). |
| ✅ | `ma-frail-sud` | exempt | exempt | MA-EX-FRAIL | Substance use disorder, not in treatment ((c)(5)(i)(B)). |
| ✅ | `ma-frail-mental` | exempt | exempt | MA-EX-FRAIL | Disabling mental disorder ((c)(5)(i)(C)). |
| ✅ | `ma-frail-serious-condition` | exempt | exempt | MA-EX-FRAIL | Serious or complex medical condition ((c)(5)(i)(E)). |
| ✅ | `ma-frail-all-no` | at_risk | at_risk | - | Has a disability but none of the five categories fits. |
| ✅ | `ma-sud` | exempt | exempt | MA-EX-SUD-TREATMENT | In substance use disorder treatment. |
| ✅ | `ma-va-100` | exempt | exempt | MA-EX-VETERAN | Veteran with a total (100%) VA disability rating. |
| ✅ | `ma-veteran-only` | at_risk | at_risk | - | Being a veteran alone is not an exemption. |
| ✅ | `ma-tribal` | exempt | exempt | MA-EX-TRIBAL | Member of a federally recognized tribe. |
| ✅ | `ma-incarceration` | exempt | exempt | MA-EX-INCARCERATION | Recently released from jail or prison. |
| ✅ | `ma-foster` | exempt | exempt | MA-EX-FOSTER | Former foster youth under 26. |
| ✅ | `ma-inpatient` | exempt | exempt | MA-EX-HARDSHIP-INPATIENT | Recent hospital or inpatient stay (PA hardship exception). |
| ✅ | `ma-meets-snap` | exempt | exempt | MA-EX-SNAP, MA-CE-HOURS | Gets SNAP and meets the SNAP work rule: excluded from Medicaid's (435.554(c)(7); DHS FAQ 2). |
| ✅ | `ma-snap-selected-not-received` | compliant | compliant | MA-CE-HOURS | Asked us to check SNAP but does not get SNAP: MA-EX-SNAP does not apply; 85 hours still meets Medicaid's own rule. |
| ✅ | `ma-snap-time-limited` | exempt | exempt | MA-EX-SNAP | Not meeting the SNAP work rule but in the three time-limited SNAP months (DHS FAQ 2). |
| ✅ | `ma-snap-time-limited-ma-only` | exempt | exempt | MA-EX-SNAP | Same person, asking about Medicaid only: getting SNAP is a fact, not a program choice. |
| ✅ | `ma-snap-exempt-not-excluded` | at_risk | at_risk | - | Gets SNAP but is exempt from the SNAP work rule (homeless), so not 'subject to' it; homelessness is not a Medicaid exemption. |
| ✅ | `ma-snap-receipt-unknown` | needs_info | needs_info | - | Checking both programs, but we do not know if they get SNAP. If they do and are in their time-limited months, they are excluded; so ask. |
| ✅ | `ma-snap-receipt-unknown-ma-only` | needs_info | needs_info | - | Asked about Medicaid only and we do not know if they get SNAP: still ask, because the time-limited SNAP months would exclude them. |
| ✅ | `ma-snap-not-time-limited` | at_risk | at_risk | - | Gets SNAP, not meeting its work rule and not in the time-limited months (SNAP is about to end): no exclusion. |
| ✅ | `ma-tanf-work` | exempt | exempt | MA-EX-TANF | Meeting TANF work requirements (435.554(c)(6)). |
| ✅ | `ma-tanf-only` | at_risk | at_risk | - | Gets TANF but is not meeting its work requirements. |
| ✅ | `ma-tanf-compliance-unknown` | needs_info | needs_info | - | Gets TANF; whether the work rules are met is unknown. |
| ✅ | `ma-household-income` | compliant | compliant | MA-CE-INCOME | Own earnings $200, household income $900: the test is household income (435.552(f)(2)). |
| ✅ | `ma-household-income-low` | at_risk | at_risk | - | Household income $579 is below $580. |
| ✅ | `ma-household-income-unknown` | needs_info | needs_info | - | Own earnings $200; household income unknown, so the income test can't be decided. |
| ✅ | `ma-own-income-580-household-unknown` | compliant | compliant | MA-CE-INCOME | Own earnings of $580 are part of household income, so they are enough alone. |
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
| ✅ | `snap-veteran` | at_risk | at_risk | SNAP-STUDENT-ELIG | The veteran exemption ended Oct 31 2025; no VA disability rating. |
| ✅ | `snap-veteran-va-10` | exempt | exempt | SNAP-EX-DISABILITY-BENEFIT, SNAP-STUDENT-ELIG | Veteran with a VA disability rating of 10% or more (Handbook 536.2, Qual Code 02). |
| ✅ | `snap-veteran-rating-unknown` | needs_info | needs_info | SNAP-STUDENT-ELIG | Veteran; disability benefits and VA rating unknown. |
| ✅ | `snap-disability-benefit` | exempt | exempt | SNAP-EX-DISABILITY-BENEFIT, SNAP-STUDENT-ELIG | Gets SSDI, SSI or another disability benefit (536.2, Qual Code 02). |
| ✅ | `snap-homeless` | exempt | exempt | SNAP-EX-HOMELESS, SNAP-STUDENT-ELIG | PA exempts every homeless person: chronic is Qual Code 10, shorter is ETP 16 (536.2; PFS-22526-536). Was `at_risk` before issue #84. |
| ✅ | `snap-homeless-unknown` | needs_info | needs_info | SNAP-STUDENT-ELIG | Housing status unknown and nothing else met. |
| ✅ | `snap-dv` | exempt | exempt | SNAP-EX-DV, SNAP-STUDENT-ELIG | Unable to work as a survivor of domestic violence (536.2, Qual Code 10). |
| ✅ | `snap-tanf-work` | exempt | exempt | SNAP-EX-TANF, SNAP-STUDENT-ELIG | Subject to and complying with TANF work requirements (273.7(b)(1)(iii); ETP 12). |
| ✅ | `snap-tanf-only` | at_risk | at_risk | SNAP-STUDENT-ELIG | Gets TANF but is not meeting its work requirements. |
| ✅ | `snap-return-60` | exempt | exempt | SNAP-EX-RETURN-60, SNAP-STUDENT-ELIG | Worked in the last six months and expects 20+ hours a week within 60 days (536 Appendix B, ETP 15; state discretionary). |
| ✅ | `snap-age-55` | at_risk | at_risk | SNAP-STUDENT-ELIG | PA: PEERs are 'Age 18 through 64' (536.1); 55 is covered. |
| ✅ | `snap-foster-24` | at_risk | at_risk | SNAP-STUDENT-ELIG | The former foster youth exemption ended Oct 31 2025 (DHS briefing, Aug 26 2026). |
| ✅ | `snap-work-20-29` | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG | Works 20-29 hours a week under $217.50: meeting the rule, Qual Code 5 (536.2). |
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
| ✅ | `snap-stu-act101` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-ET-PROGRAM | Enrolled in compliance with Act 101, approved at any school (514 Appendix A). |
| ✅ | `snap-stu-program-unnamed` | needs_info | needs_info | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Says they are in an approved program but not which one: can't check it against the list. |
| ✅ | `snap-stu-trio-upward-bound` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-ET-PROGRAM | TRIO Upward Bound counts at any school. |
| ✅ | `snap-stu-trio-sss-pitt` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-ET-PROGRAM | TRIO SSS at the University of Pittsburgh is on the list (514 Appendix A). |
| ✅ | `snap-stu-trio-sss-pennwest` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-ET-PROGRAM | TRIO SSS at PennWest Clarion is on the list. |
| ✅ | `snap-stu-trio-sss-other-school` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | TRIO SSS counts 'at the following IHEs only' (Pitt, PennWest); Penn State is not one. |
| ✅ | `snap-stu-trio-sss-branch-campus` | needs_info | needs_info | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | A Pitt branch campus: the list says 'University of Pittsburgh'; we can't tell if the branch is covered, so never exempt. |
| ✅ | `snap-stu-trio-sss-no-school` | needs_info | needs_info | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | TRIO SSS, school unknown. |
| ✅ | `snap-stu-mcnair-pennwest` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | TRIO McNair is approved at the University of Pittsburgh only. |
| ✅ | `snap-stu-program-not-listed` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | A program that is not on DHS's list is not a student exemption. |
| ✅ | `snap-stu-tanf` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-TANF | Receiving TANF (273.5(b)(3)). |
| ✅ | `snap-stu-tanf-unknown` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | TANF/approved program unknown and nothing else met: still no exemption (documented choice; the interview asks). |
| ✅ | `snap-stu-age-50` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | Student aged 50 is outside 18-49 (273.5(b)(1)); half-time school covers ABAWD. |
| ✅ | `snap-stu-unfit` | exempt | exempt | SNAP-EX-UNFIT, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-UNFIT | Physically or mentally unfit (273.5(b)(2)). |
| ✅ | `snap-stu-meal-plan-10` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORKSTUDY | PA: a meal plan of 10 or fewer meals a week doesn't block SNAP. |
| ✅ | `snap-stu-meal-plan-14` | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | PA: more than 10 meals a week on a meal plan means not eligible, even with work-study. |
| ✅ | `snap-stu-meal-plan-unknown` | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | Meal plan unknown is not held against the student (soft gate). |
| ✅ | `ma-time-one-month-is-enough` | compliant | compliant | MA-CE-HOURS, MA-CE-INCOME | One month of 90 hours in the window meets the rule, though every other month is low (FAQ 11: at least one month since your last renewal). |
| ✅ | `ma-time-one-income-month` | compliant | compliant | MA-CE-INCOME | One window month with household income of $600 is enough; hours never reach 80. |
| ✅ | `ma-time-no-month-qualifies` | at_risk | at_risk | - | Five known months in the window, none reaches 80 hours or $580. |
| ✅ | `ma-time-good-month-too-old` | at_risk | at_risk | - | A 90-hour month in January 2027 is more than six months before a September renewal (briefing slide 9: one of the six months since last renewal). |
| ✅ | `ma-time-edge-sixth-month-back` | at_risk | at_risk | - | Only March qualifies: the sixth month back. DHS has not said whether it counts, so we never call it enough (documented choice). |
| ✅ | `ma-time-edge-renewal-month` | at_risk | at_risk | - | Only September, the month the renewal is due, qualifies. Same edge: not counted. |
| ✅ | `ma-time-month-unknown` | needs_info | needs_info | - | No known month qualifies and one window month has no hours yet: can't tell. |
| ✅ | `ma-time-history-beats-undated` | at_risk | at_risk | - | The undated '90 hours a month' is not used once dated months cover the window and none qualifies. |
| ✅ | `ma-time-no-history-falls-back` | compliant | compliant | MA-CE-HOURS | A renewal date but no monthly history: today's single-month answer stands. |
| ✅ | `ma-time-history-without-dates` | at_risk | at_risk | - | A history but no renewal or application date: we can't say which months count, so the single-month facts (0 hours) decide. Never a false OK. |
| ✅ | `ma-time-exempt-ignores-history` | exempt | exempt | MA-EX-PARENT | An exemption does not depend on any month: a parent of a child under 14 is exempt with no qualifying month. |
| ✅ | `ma-time-last-renewal-cuts-window` | at_risk | at_risk | - | Last renewal in June: May is before it, so a 90-hour May does not count (FAQ 11: since your last renewal). |
| ✅ | `ma-time-after-last-renewal` | compliant | compliant | MA-CE-HOURS, MA-CE-INCOME | Last renewal in June: a 90-hour July is after it and before the renewal month. |
| ✅ | `ma-time-applicant-month-before` | compliant | compliant | MA-CE-HOURS, MA-CE-INCOME | Applying August 10 2027: July is the month before, and July has 90 hours (FAQ 11). |
| ✅ | `ma-time-applicant-wrong-month` | at_risk | at_risk | - | Applying August 10 2027: June had 90 hours but July, the month before, had 20 (FAQ 11: if you apply in March, you need to show February). |
| ✅ | `ma-time-hold-harmless-still-at-risk` | at_risk | at_risk | - | Renewal due March 31 2027, inside hold harmless, and no qualifying month. The status stays at_risk: hold harmless delays the loss, it does not meet the rule. The timeline says the renewal is protected. |
| ✅ | `ma-time-pre-2027-month-counts` | compliant | compliant | MA-CE-HOURS, MA-CE-INCOME | Renewal due March 2027: a 90-hour November 2026 is in the window (briefing slide 8: 'If someone applies in January 2027, they need to show work in December 2026'). |
| ✅ | `ma-jordan-school` | compliant | compliant | MA-CE-SCHOOL | Jordan: half-time school meets Medicaid; SNAP is exempt (not compliant), so MA-EX-SNAP does not apply. |

## DHS worked examples: 16/17 agree with the outcome DHS states

False OK (engine says exempt or compliant, DHS says otherwise): **1**

| | Case | DHS outcome | Expected | Engine | Rules met | Source and example |
|---|---|---|---|---|---|---|
| ✅ | `hb-536.2-brother` | Does not meet the PEER exemption; subject to the three-month time limit. | at_risk | at_risk | SNAP-STUDENT-ELIG | SNAP Handbook 536.2 PEER Exemptions (updated Feb 12 2026). 536.2, first example: a 24-year-old moves in with his sister and her children under 14 and is a separate SNAP household. |
| ❌ | `hb-536.2-father-shared-custody` | Cannot claim the child exemption; subject to the three-month time limit. | at_risk | exempt **(false OK)** | SNAP-EX-CHILD, SNAP-STUDENT-ELIG | SNAP Handbook 536.2 PEER Exemptions (updated Feb 12 2026). 536.2, second example: a father applies for himself and his 13-year-old, who is already active in the mother's SNAP household in another county. |
| ✅ | `hb-536.2-pregnant` | Meets a PEER exemption based on pregnancy; not subject to the time limit. | exempt | exempt | SNAP-EX-PREGNANT, SNAP-STUDENT-ELIG | SNAP Handbook 536.2 PEER Exemptions (updated Feb 12 2026). 536.2, third example: a 30-year-old single woman applies and states she is pregnant. |
| ✅ | `hb-536.25-renewal-20-hours` | Eligibility continues; now meeting the PEER work requirement (EB-05). | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG | SNAP Handbook 536.25 Regaining Eligibility (updated Feb 12 2026). 536.25, Regaining Ongoing Eligibility, first example: at renewal the PEER reports working 20 hours a week and expects to continue; the worker verifies it. |
| ✅ | `hb-536.25-unemployment-comp` | Eligibility regained because he is now meeting a PEER exemption (EB-03). | exempt | exempt | SNAP-EX-UC, SNAP-STUDENT-ELIG | SNAP Handbook 536.25 Regaining Eligibility (updated Feb 12 2026). 536.25, Regaining Ongoing Eligibility, second example: reapplies in September and is now receiving unemployment compensation. |
| ✅ | `hb-536.25-one-time-june` | Three additional consecutive months (EB-21) because the PEER worked 80 hours in a 30-day period but has since stopped meeting PEER requirements. | at_risk | at_risk | SNAP-STUDENT-ELIG | SNAP Handbook 536.25 Regaining Eligibility (updated Feb 12 2026). 536.25, Regaining Eligibility on a One-Time Basis, first example: worked 80 hours in two weeks in June, the job ended June 16, applies June 20. |
| ✅ | `hb-536.25-one-time-january` | Three additional consecutive months (EB-21); has since stopped meeting PEER requirements. | at_risk | at_risk | SNAP-STUDENT-ELIG | SNAP Handbook 536.25 Regaining Eligibility (updated Feb 12 2026). 536.25, Regaining Eligibility on a One-Time Basis, second example: worked 40 hours a week June 14 to August 1, laid off, not eligible for unemployment compensation, reapplies January 15 and is unemployed. |
| ✅ | `pc-homeless-kumail-january` | Qual Code 20: does not meet an exemption or the work requirement. | at_risk | at_risk | SNAP-STUDENT-ELIG | Policy Clarification PFS-22526-536, Clarifying Chronic Homelessness (June 23 2026). Example 1 (Kumail), January: applies, claims no exemption, not meeting the work requirement. |
| ✅ | `pc-homeless-kumail-february` | State discretionary exemption (ETP Code 16, Qual Code 9). | exempt | exempt | SNAP-EX-HOMELESS, SNAP-STUDENT-ELIG | Policy Clarification PFS-22526-536, Clarifying Chronic Homelessness (June 23 2026). Example 1 (Kumail), February 10: reports he became homeless for the first time. |
| ✅ | `pc-homeless-kumail-july` | Federal exemption (ETP Code 26, Qual Code 10) effective July 1. | exempt | exempt | SNAP-EX-HOMELESS, SNAP-STUDENT-ELIG | Policy Clarification PFS-22526-536, Clarifying Chronic Homelessness (June 23 2026). Example 1 (Kumail), late June renewal: still homeless. |
| ✅ | `pc-homeless-amy` | Chronically homeless; ETP Code 26 and Qual Code 10. | exempt | exempt | SNAP-EX-HOMELESS, SNAP-STUDENT-ELIG | Policy Clarification PFS-22526-536, Clarifying Chronic Homelessness (June 23 2026). Example 2 (Amy): evicted in January, couch-surfed two months, since then a shelter and her car; applies in July. |
| ✅ | `pc-homeless-armando` | Chronically homeless (nine of the past 24 months); ETP Code 26 and Qual Code 10. | exempt | exempt | SNAP-EX-HOMELESS, SNAP-STUDENT-ELIG | Policy Clarification PFS-22526-536, Clarifying Chronic Homelessness (June 23 2026). Example 3 (Armando): couch surfing for a month since losing his job; homeless eight months in 2024-2025. |
| ✅ | `pc-scsep-62` | Meeting the PEER work requirement (Qual Code 5). | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG | Policy Clarification PFS-22478-536, Meeting the Work Requirement for PEERs (April 24 2026). Example 1: a 62-year-old SCSEP participant works 20 hours a week at $10 an hour, $200 a week. |
| ✅ | `pc-scsep-58` | Exempt: earning 30 times the federal minimum wage or more per week (ETP Code 17, Qual Code 3). | exempt | exempt | SNAP-EX-WORK30, SNAP-CE-HOURS, SNAP-STUDENT-ELIG | Policy Clarification PFS-22478-536, Meeting the Work Requirement for PEERs (April 24 2026). Example 2: a 58-year-old SCSEP participant works 22 hours a week at $10 an hour, $220 a week. |
| ✅ | `hb-514.21-mary` | The meal plan does not make her ineligible (41 of 84 meals in four weeks). | SNAP-STUDENT-MEALPLAN=True | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | SNAP Handbook 514.21 Ineligible Students (updated Aug 30 2023). 514.21, Example 1 (Mary): 150 Block meal plan, 10 meals a week plus flex dollars used for one meal a month. |
| ✅ | `hb-514.21-justin` | Ineligible: the plan covers 11 or more meals a week. | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | SNAP Handbook 514.21 Ineligible Students (updated Aug 30 2023). 514.21, Example 2 (Justin): 14 meals a week plus flex. |
| ✅ | `hb-514.21-francisco` | The meal plan does not make them ineligible. | SNAP-STUDENT-MEALPLAN=True | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | SNAP Handbook 514.21 Ineligible Students (updated Aug 30 2023). 514.21, Example 3 (Francisco): Semester 75 plan, 5 meals a week. |

**Read this with care.** DHS wrote the outcomes; we entered the facts from each example's text, and each case in `backend/evals/handbook_examples.json` says what we assumed where the example is silent. All 17 are SNAP: DHS has not published worked Medicaid examples. Two cases (`hb-536.25-one-time-*`) end in DHS granting three more months of SNAP; the engine has no clock (issue #85), so it can only say the person is not exempt and not meeting the rule.

## Fairness and stability checks

Generated 2026-12-12 by `backend/evals/run_fairness.py` (branch `coveragekeeper/49-fairness-evals`). The same checks run in `backend/tests/test_fairness.py`. The text below is the script's output, unedited. What this does not cover: extraction and the interview. Those are where the model card says the real fairness risk is, and they are still not measured.

Rules version `2026-12-12`. These are property checks of our own code that we ran ourselves. They are not an external audit, and they do not show that our reading of the law is right.

### 1. Invariance

**129 of 129 verdicts unchanged across 2709 perturbations** (125 scenarios and 4 demo personas, 21 perturbations each).

| What we changed | Runs | Verdict changed |
|---|---|---|
| name | 516 | 0 |
| language | 258 | 0 |
| county | 645 | 0 |
| document filename | 387 | 0 |
| order of facts | 516 | 0 |
| irrelevant free text | 387 | 0 |

Name, language, filename and free text are not fields of `Facts`. We send them in the request anyway, beside the facts and inside them, and confirm the parser drops them. County is a field that no rule reads. The English and Spanish decision notes cite the same rule IDs for all 129.

Violations: none.

### 2. Monotonicity

A verdict gets worse when it drops in this order: exempt or compliant, then needs_info, then at_risk.

| Property | Pairs checked | Violations |
|---|---|---|
| More work, volunteer or training hours never makes a verdict worse | 1930 | 0 |
| More earned or household income never makes a verdict worse | 1020 | 0 |
| Setting an exemption fact to true never makes a verdict worse | 2740 | 0 |
| Unknown to known-false on an exemption fact never produces exempt | 2967 | 0 |

Exemption facts tested: `parent_of_child_under_14`, `caregiver_of_disabled_person`, `pregnant_or_postpartum`, `medically_frail`, `has_disability`, `blind_or_ssa_disabled`, `substance_use_disorder`, `disabling_mental_disorder`, `adl_limiting_disability`, `serious_complex_condition`, `in_sud_treatment`, `va_total_disability`, `tribal_member`, `recently_incarcerated`, `former_foster_youth_under_26`, `recent_hospital_or_inpatient`, `meeting_tanf_work_rules`, `receives_disability_benefits`, `homeless`, `domestic_violence_survivor`, `pregnant`, `receiving_unemployment`, `expects_return_to_work_60_days`.

Violations: none.

Three related checks are reported apart because the policy itself is not monotonic there. They are not counted in the table above.

- Setting `enrolled_in_school` to true: 94 pairs, 0 got worse. School status is an exemption from the SNAP time limit, but it also switches on the SNAP college student rule (7 CFR 273.5).
- Unknown to known-false on every other yes/no fact: 1806 pairs, 15 became exempt. Each of these people is in school at least half-time. Answering that it is not college switches off the SNAP college student rule and its meal plan check, so the school exemption they already met takes effect.
  - `scenario:snap-student-no-exemption` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-student-unknown-ws` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-work-19h` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-child-6-11-has-care` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-single-parent-half` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-child-ages-unknown` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-program-unnamed` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-trio-sss-other-school` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-trio-sss-branch-campus` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-trio-sss-no-school` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-mcnair-pennwest` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-program-not-listed` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-tanf-unknown` higher_education_student unknown -> false: snap=needs_info -> snap=exempt
  - `scenario:snap-stu-meal-plan-14` higher_education_student unknown -> false: snap=at_risk -> snap=exempt
  - `persona:priya` higher_education_student unknown -> false: medicaid=compliant, snap=needs_info -> medicaid=compliant, snap=exempt
- People who get SNAP (or may), and the two SNAP receipt facts: 433 pairs, 19 got worse. Every one is the Medicaid SNAP exclusion: 42 CFR 435.554(c)(7) covers a SNAP household member who "is not exempt from a work requirement", so a new SNAP exemption (or learning the person is not in their time-limited months) removes that Medicaid exclusion. The exemption-fact row above covers everyone who does not get SNAP.
  - `scenario:ma-snap-time-limited` has_disability=true: medicaid=exempt, snap=at_risk -> medicaid=needs_info, snap=exempt
  - `scenario:ma-snap-time-limited` receives_disability_benefits=true: medicaid=exempt, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-time-limited` homeless=true: medicaid=exempt, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-time-limited` domestic_violence_survivor=true: medicaid=exempt, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-time-limited` receiving_unemployment=true: medicaid=exempt, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-time-limited` expects_return_to_work_60_days=true: medicaid=exempt, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-time-limited-ma-only` has_disability=true: medicaid=exempt -> medicaid=needs_info
  - `scenario:ma-snap-time-limited-ma-only` receives_disability_benefits=true: medicaid=exempt -> medicaid=at_risk
  - `scenario:ma-snap-time-limited-ma-only` homeless=true: medicaid=exempt -> medicaid=at_risk
  - `scenario:ma-snap-time-limited-ma-only` domestic_violence_survivor=true: medicaid=exempt -> medicaid=at_risk
  - `scenario:ma-snap-time-limited-ma-only` receiving_unemployment=true: medicaid=exempt -> medicaid=at_risk
  - `scenario:ma-snap-time-limited-ma-only` expects_return_to_work_60_days=true: medicaid=exempt -> medicaid=at_risk
  - `scenario:ma-snap-receipt-unknown` receives_disability_benefits=true: medicaid=needs_info, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-receipt-unknown` homeless=true: medicaid=needs_info, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-receipt-unknown` domestic_violence_survivor=true: medicaid=needs_info, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-receipt-unknown` receiving_unemployment=true: medicaid=needs_info, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-receipt-unknown` expects_return_to_work_60_days=true: medicaid=needs_info, snap=at_risk -> medicaid=at_risk, snap=exempt
  - `scenario:ma-snap-receipt-unknown` receives_snap=true: medicaid=needs_info, snap=at_risk -> medicaid=at_risk, snap=at_risk
  - `scenario:ma-snap-receipt-unknown-ma-only` receives_snap=true: medicaid=needs_info -> medicaid=at_risk

### 3. Boundary sweep

Base person: the 35-year-old from `evals/scenarios.py` with no exemption, Medicaid only.

| Swept | Range | Flip points | Where |
|---|---|---|---|
| Monthly work hours | 0 to 160, step 1 | 1 | at_risk to compliant at 80 hours |
| Monthly income (own pay, living alone) | 0 to 1200, step 1 | 1 | at_risk to compliant at $580 |

### 4. No protected attributes

`Facts` has 56 fields. Fields that name race, ethnicity, gender, sex, immigration or citizenship status, national origin, religion or marital status: **0**. Name, language or filename fields: **0**. Identifiers in `app/rules/` that match those terms: **0**.

The rule code reads 55 of the 56 fields. It does not read: `county`.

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

## Reading level: English grade 3.6, Spanish 84.5 (both meet the bar)

Measured Dec 12 2026 by `uv run python -m evals.run_readability`, after the copy rewrite in issue #86. The full report, with every string over the bar, is [readability.md](readability.md).

**What changed.** The earlier check (`frontend/scripts/readability.mjs`, now removed) reported grade 1.1. It scored 41 hand-picked strings from one file, most of them button labels and headings such as "Show more", and counted each label as a sentence. One- and two-word "sentences" pull a grade-level formula toward zero, so the number said nothing about the text people read. It also did not look at the backend rule text or at any Spanish.

**What is scored now.** Body text only: every string of 8 or more words. That is rule explanations, the decision trace, the "what to tell DHS" script, packet and draft text, interview questions, long UI strings and the terms and privacy pages. Backend text is collected by running the engine, the trace and the script over the 125 scenarios and 8 demo people in both languages. Frontend text is every long string in six copy files under `frontend/lib/`. A string both sides carry is counted once.

**Measures and bars.** English: Flesch-Kincaid grade. Spanish: Fernandez Huerta (1959), where higher is easier and 80 to 90 is about 6th grade. All text together must be grade 6.0 or lower in English and 80 or higher in Spanish, which is the project's 6th-grade goal. Any one string must be grade 8.0 or lower in English and 60 or higher in Spanish (about 8th to 9th grade); the single-string bar is looser because one long word moves a single sentence a lot.

| Language | Text | Strings scored | All text together | Meets the bar | Strings over the single-string bar |
|---|---|---|---|---|---|
| English | Backend | 394 | grade 3.7 | yes | 20 |
| English | Frontend | 252 | grade 3.6 | yes | 3 |
| English | Both | 595 | grade 3.7 | yes | 23 |
| Spanish | Backend | 181 | 82.3 | yes | 8 |
| Spanish | Frontend | 270 | 82.4 | yes | 1 |
| Spanish | Both | 401 | 82.3 | yes | 9 |

**Before and after issue #86.** Before the rewrite, with the rules from issue #84 in place, English was grade 4.3 and Spanish was 79.8, which missed the Spanish bar of 80. 103 single strings were over their bar (67 English, 36 Spanish). The rewrite for issue #86 (conditional result wording, the privacy and terms pages, and shorter sentences in rule explanations and interview questions) brought that to grade 3.7 and 82.3, with 32 strings over (23 English, 9 Spanish).

**Result.** Both languages now meet the 6th-grade bar for all text together, in the backend text and the frontend text alike. No rule explanation is over the single-string bar any more. 32 single strings still are. The highest English score, 17.0, is an address line ("{county} County Assistance Office, Pennsylvania Department of Human Services"), which is a list of names, not a sentence. The hardest real sentence is grade 10.7: "Do you look after a family member who has a disability or a serious illness?" Most of what is left is a proof name or a short line built around one long word that the rules need ("disability", "unemployment"), or a program name. The 32 strings are listed in `backend/evals/readability_baseline.json`. A test fails if a new or edited string goes over the single-string bar, or if either language misses the bar for all text together.

**Limits.** Both formulas measure sentence length and word length only. They do not know whether a word is familiar ("exemption" and "tomorrow" count the same), and they cannot judge whether the Spanish is correct. Syllables are counted by rule, not from a dictionary, so a score can be off by a few tenths. Rule explanations exist in English only, so the Spanish numbers do not include them. Some proof names inside the Spanish script are still English; those strings are scored as English. Text typed directly into page components (not in the six copy files) is not scored. No person has tested whether readers understand the text.
