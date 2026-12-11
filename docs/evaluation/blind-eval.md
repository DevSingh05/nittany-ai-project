# Blind held-out evaluation of the rules engine

Run on Dec 11 2026, rules version `2026-12-11`. Rerun with `cd backend && uv run python -m evals.run_blind`.

**Why this exists.** Our 68 regression scenarios were written by the same people who wrote the rules, so they only show the code matches our own reading. For this set, a separate reader wrote 30 labeled cases (15 Medicaid, 15 SNAP) from the primary sources only: the PA DHS Medicaid changes page and FAQ, PHLP's explainer, the PA DHS SNAP student and work requirement pages, and 7 CFR 273.5, 273.7 and 273.24. The reader was not allowed to open the rules code, the existing scenarios, the tests or the earlier results. We ran the engine on the set once and changed nothing to fit it.

**Limits, stated plainly.** The reader was an AI agent, not a lawyer or a caseworker. Thirty cases is a small set. This is a second independent reading, not legal validation. Review by a legal aid partner is still the next step.

**Result: 28 of 30 agree on the first run.** Neither disagreement involves an at risk verdict, so in both cases the person is told their benefit is safe either way.

| Case | Blind label | Engine | What happened |
|---|---|---|---|
| `blind-14` | needs_info | exempt | The person reports a disability and medical frailty is unknown. The engine follows the PA DHS list, which puts "blindness or disability" under medically frail. The reader followed PHLP's note that the federal rule asks whether the condition significantly limits work. The sources differ. This is the case we most want legal aid to settle, because the engine's reading is the more generous one. |
| `blind-26` | compliant | exempt | Earning $217.50 a week or more. Both agree the person keeps SNAP. The engine files it as an exemption from the time limit (7 CFR 273.7). The reader called it meeting the requirement. A labeling difference, not a different outcome. |

**Open policy questions the reader found** (not tested, listed so a reviewer can check them): the SNAP rule for ages 55 to 64, whether homelessness still exempts people from the SNAP time limit after H.R. 1, the lookback for recent incarceration (PA DHS says 4 months, PHLP says 90 days), and whether Medicaid counts household or individual income against $580.

## Full results

| | Case | Program | Blind label | Engine | Rules met | Reader's reason |
|---|---|---|---|---|---|---|
| ✅ | `blind-01` | medicaid | exempt | exempt | MA-SCOPE-AGE | Age 18 is below the 19-64 range the Medicaid work requirement applies to. |
| ✅ | `blind-02` | medicaid | at_risk | at_risk | - | Age 19 is inside the 19-64 range, with no child under 14, no exemption, and no hours, income or school. |
| ✅ | `blind-03` | medicaid | at_risk | at_risk | - | Age 64 is still inside the 19-64 range and the person has no exemption and no qualifying activity. |
| ✅ | `blind-04` | medicaid | exempt | exempt | MA-SCOPE-AGE | Age 65 is above the 19-64 range the Medicaid work requirement applies to. |
| ✅ | `blind-05` | medicaid | at_risk | at_risk | - | Combined work, volunteer and training hours are 79, one short of 80, and $290 is below $580. |
| ✅ | `blind-06` | medicaid | compliant | compliant | MA-CE-HOURS | A combination of work, volunteering and training totals exactly 80 hours a month. |
| ✅ | `blind-07` | medicaid | at_risk | at_risk | - | 40 hours is below 80 and $579 is one dollar below the $580 monthly income alternative. |
| ✅ | `blind-08` | medicaid | compliant | compliant | MA-CE-INCOME | Monthly income of exactly $580 meets the requirement even though hours are only 40. |
| ✅ | `blind-09` | medicaid | compliant | compliant | MA-CE-SCHOOL | Going to school at least part time (half time) meets the full work requirement with no other hours. |
| ✅ | `blind-10` | medicaid | at_risk | at_risk | - | Less than half-time school does not meet the requirement by itself, and 20 work hours and $145 are far below 80 hours and $580. |
| ✅ | `blind-11` | medicaid | exempt | exempt | MA-EX-PARENT | Parent of a 13-year-old: parents/caretakers of a child under 14 are exempt. |
| ✅ | `blind-12` | medicaid | at_risk | at_risk | - | Parent of a 14-year-old: the child is not under 14, so the parent exemption does not apply and the person has no qualifying activity. |
| ✅ | `blind-13` | medicaid | at_risk | at_risk | - | Veteran status alone is not an exemption; only a VA-determined total disability is, and this veteran has none and no activity. |
| ❌ | `blind-14` | medicaid | needs_info | exempt | MA-EX-FRAIL | A disability is reported but whether the person is medically frail (condition significantly limits ability to work) is unknown, and that decides the exemption. |
| ✅ | `blind-15` | medicaid | exempt | exempt | MA-EX-FOSTER | Former foster care youth under age 26 are exempt. |
| ✅ | `blind-16` | snap | exempt | exempt | SNAP-SCOPE-AGE, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | A student under 18 meets the age exemption from the student rule and is under 18 for the general work rules. |
| ✅ | `blind-17` | snap | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | An 18-year-old enrolled at least half-time in higher education with no student exemption is not eligible for SNAP. |
| ✅ | `blind-18` | snap | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Age 49 is below the age-50 student exemption and the half-time student meets no other exemption. |
| ✅ | `blind-19` | snap | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | Age 50 or older is a student exemption, and half-time enrollment exempts the person from the general SNAP work requirements. |
| ✅ | `blind-20` | snap | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORKSTUDY | Participating in work-study is a student exemption regardless of hours or earnings. |
| ✅ | `blind-21` | snap | exempt | exempt | SNAP-EX-STUDENT, SNAP-CE-HOURS, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORK20 | A full-time student in paid work 20 hours a week (86.6 hours a month) meets the 20-hour student exemption. |
| ✅ | `blind-22` | snap | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORK20 | Less-than-half-time enrollment is outside the student rule, so the general work rule applies and 86.6 hours a month meets the 80-hour requirement. |
| ✅ | `blind-23` | snap | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | A meal plan of more than 10 meals a week bars a student from SNAP even with a work-study exemption. |
| ✅ | `blind-24` | snap | exempt | exempt | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-CHILD-UNDER-6 | A 10-meal plan is within the limit and caring for a child under 6 is a student exemption (and a general work-rule exemption). |
| ✅ | `blind-25` | snap | at_risk | at_risk | SNAP-STUDENT-ELIG | Work plus volunteering totals 79 hours, one short of 80 a month, and $400 a month is below $217.50 a week. |
| ❌ | `blind-26` | snap | compliant | exempt | SNAP-EX-WORK30, SNAP-STUDENT-ELIG | Earning $217.50 or more a week before taxes (about $942 a month) meets the SNAP work requirement even under 20 hours a week. |
| ✅ | `blind-27` | snap | at_risk | at_risk | SNAP-STUDENT-ELIG | Since Nov 1 2025 only a child under 14 exempts the household; a parent whose youngest child is 14 is subject and has no activity. |
| ✅ | `blind-28` | snap | exempt | exempt | SNAP-SCOPE-AGE, SNAP-STUDENT-ELIG | Age 65 is above the 18-64 range the SNAP work requirement and time limit apply to in Pennsylvania. |
| ✅ | `blind-29` | snap | at_risk | at_risk | SNAP-STUDENT-ELIG | Being a veteran stopped being a SNAP work-requirement exemption on Nov 1 2025 and the person has no activity. |
| ✅ | `blind-30` | snap | needs_info | needs_info | SNAP-STUDENT-ELIG | 40 hours is below 80, but earnings are unknown and $217.50 or more a week would meet the requirement. |
