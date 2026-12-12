# Blind held-out evaluation of the rules engine

First run Dec 11 2026 on rules version `2026-12-11`. Rerun Dec 12 2026 on rules version `2026-12-12`. Rerun with `cd backend && uv run python -m evals.run_blind`.

**Why this exists.** Our regression scenarios were written by the same people who wrote the rules, so they only show the code matches our own reading. For this set, a separate reader wrote 30 labeled cases (15 Medicaid, 15 SNAP) from the primary sources only: the PA DHS Medicaid changes page and FAQ, PHLP's explainer, the PA DHS SNAP student and work requirement pages, and 7 CFR 273.5, 273.7 and 273.24. The reader was not allowed to open the rules code, the existing scenarios, the tests or the earlier results.

**Limits, stated plainly.** The reader was an AI agent, not a lawyer or a caseworker. Thirty cases is a small set. This is a second independent reading, not legal validation. Review by a legal aid partner is still the next step. The reader did not have the PA SNAP Handbook, which is why the set has no homelessness, domestic violence or disability-benefit cases.

**The labels and the stored facts have never been edited.** `backend/evals/blind_scenarios.json` is the file the reader wrote. When the engine changes, the numbers below change, and this page says why.

## Results

| Run | Rules version | Agree | False OK |
|---|---|---|---|
| First run, nothing tuned | `2026-12-11` | 28 of 30 | 1 (`blind-14`) |
| Rerun on the stored facts | `2026-12-12` | **19 of 30** | **0** |
| Rerun with the facts added since answered "no" | `2026-12-12` | 29 of 30 | 0 |

A false OK is a case where the engine says exempt or compliant and the reader says at_risk or needs_info.

## Why the number went down

Agreement fell from 28 to 19. We did not expect a rules fix to lower a score, so here is exactly what moved.

**One disagreement was fixed: `blind-14`.** The person reports a disability and nothing else. The reader said needs_info. The old engine said exempt, because it treated any disability as medically frail. That was the one false OK in this set and the reader was right. Medically frail is five named categories in 42 CFR 435.554(c)(5)(i)(A)-(E), and "a disability" alone is none of them. The engine now asks which category fits. On Oct 29 2026 a federal court (Massachusetts v. Oz, D. Mass.) struck the extra requirement that the condition "significantly impairs the individual's ability to comply", so the engine does not ask that. The reader's reason quoted that vacated test, so the label is right for a reason that is partly out of date: what is unknown is the category, not the ability to work. This area is in litigation and can change again.

**Ten cases moved from agree to disagree, all the same way: the reader says at_risk and the engine now says needs_info.** None is a false OK. In each one the engine is asking about a fact that did not exist in `Facts` when the reader wrote the set, so the reader could not fill it in:

| Cases | What the engine now asks | Source for asking |
|---|---|---|
| `blind-02`, `-03`, `-05`, `-07`, `-10`, `-12`, `-13` (Medicaid) | Household income, TANF work rules, whether the person gets SNAP | 42 CFR 435.552(f)(2): the $580 test is "the individual's MAGI-based income, for their MAGI-based household". The reader listed household or individual income as an open question; DHS's page, briefing and CM 710 letter all say household. |
| `blind-25`, `-27`, `-29` (SNAP) | Homelessness is known in these cases; domestic violence, disability benefits, TANF work rules and "back at work within 60 days" are not | PA SNAP Handbook 536.2 (Qual Codes 02 and 10) and 536 Appendix B |

Is the engine wrong to ask? We think not. A 19-year-old with no income of their own and a spouse who earns $600 a month meets the Medicaid rule, and the old engine told that person at_risk. But it does mean the stored facts no longer describe a fully known person, and the raw number has stopped measuring what it measured on Dec 11.

**So we report a second number, and keep it separate.** If each new yes/no fact is answered "no" and household income is taken to be the person's own earnings, which is what the reader's reasons describe ("no exemption", one adult), the engine agrees on **29 of 30**. That fill-in is done in `run_blind.py` at run time (`NEW_FACTS_NO`); nothing in the stored file changes. It is our reading of what the reader meant, so treat it as weaker evidence than the first run.

**One disagreement is unchanged: `blind-26`.** Earning $217.50 a week or more. Both agree the person keeps SNAP. The engine files it as an exemption from the time limit (7 CFR 273.7(b)(1)(vii)); the reader called it meeting the requirement. The PA SNAP Handbook (536.2, "Employment and PEER status") sides with the engine's filing: "they are exempt from both work registration and the PEER time limit". A labeling difference, not a different outcome.

## What this set can still tell us

Less than it did. It was written before the engine knew about half of the SNAP exemptions Pennsylvania actually uses, and it cannot test them. The worked examples DHS prints in its own Handbook are now the stronger outside check: see `uv run python -m evals.run_handbook` and [eval-results.md](eval-results.md). That set has its own limit (we entered the facts) and one known false OK.

**Open policy questions the reader found, and where they stand now:**

| Question | Status after issue #84 |
|---|---|
| The SNAP rule for ages 55 to 64 | Settled for PA: Handbook 536.1 says "Age 18 through 64". |
| Whether homelessness still exempts people from the SNAP time limit after H.R. 1 | Settled for PA: yes. PFS-22526-536, "all homeless individuals are exempt from the PEER time limit". The engine was wrong and is fixed. |
| Whether Medicaid counts household or individual income against $580 | Settled: household (42 CFR 435.552(f)(2); DHS). Fixed. |
| The lookback for recent incarceration (PA DHS says 4 months, the CFR says 3) | Still open. Not changed. |

## Full results (rules version `2026-12-12`)

The "new facts no" column is the second reading described above.

| | Case | Program | Blind label | Engine | Engine, new facts "no" | Rules met | Reader's reason |
|---|---|---|---|---|---|---|---|
| ✅ | `blind-01` | medicaid | exempt | exempt | exempt | MA-SCOPE-AGE | Age 18 is below the 19-64 range the Medicaid work requirement applies to. |
| ❌ | `blind-02` | medicaid | at_risk | needs_info | at_risk | - | Age 19 is inside the 19-64 range, with no child under 14, no exemption, and no hours, income or school. |
| ❌ | `blind-03` | medicaid | at_risk | needs_info | at_risk | - | Age 64 is still inside the 19-64 range and the person has no exemption and no qualifying activity. |
| ✅ | `blind-04` | medicaid | exempt | exempt | exempt | MA-SCOPE-AGE | Age 65 is above the 19-64 range the Medicaid work requirement applies to. |
| ❌ | `blind-05` | medicaid | at_risk | needs_info | at_risk | - | Combined work, volunteer and training hours are 79, one short of 80, and $290 is below $580. |
| ✅ | `blind-06` | medicaid | compliant | compliant | compliant | MA-CE-HOURS | A combination of work, volunteering and training totals exactly 80 hours a month. |
| ❌ | `blind-07` | medicaid | at_risk | needs_info | at_risk | - | 40 hours is below 80 and $579 is one dollar below the $580 monthly income alternative. |
| ✅ | `blind-08` | medicaid | compliant | compliant | compliant | MA-CE-INCOME | Monthly income of exactly $580 meets the requirement even though hours are only 40. |
| ✅ | `blind-09` | medicaid | compliant | compliant | compliant | MA-CE-SCHOOL | Going to school at least part time (half time) meets the full work requirement with no other hours. |
| ❌ | `blind-10` | medicaid | at_risk | needs_info | at_risk | - | Less than half-time school does not meet the requirement by itself, and 20 work hours and $145 are far below 80 hours and $580. |
| ✅ | `blind-11` | medicaid | exempt | exempt | exempt | MA-EX-PARENT | Parent of a 13-year-old: parents/caretakers of a child under 14 are exempt. |
| ❌ | `blind-12` | medicaid | at_risk | needs_info | at_risk | - | Parent of a 14-year-old: the child is not under 14, so the parent exemption does not apply and the person has no qualifying activity. |
| ❌ | `blind-13` | medicaid | at_risk | needs_info | at_risk | - | Veteran status alone is not an exemption; only a VA-determined total disability is, and this veteran has none and no activity. |
| ✅ | `blind-14` | medicaid | needs_info | needs_info | needs_info | - | A disability is reported but whether the person is medically frail (condition significantly limits ability to work) is unknown, and that decides the exemption. |
| ✅ | `blind-15` | medicaid | exempt | exempt | exempt | MA-EX-FOSTER | Former foster care youth under age 26 are exempt. |
| ✅ | `blind-16` | snap | exempt | exempt | exempt | SNAP-SCOPE-AGE, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | A student under 18 meets the age exemption from the student rule and is under 18 for the general work rules. |
| ✅ | `blind-17` | snap | at_risk | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | An 18-year-old enrolled at least half-time in higher education with no student exemption is not eligible for SNAP. |
| ✅ | `blind-18` | snap | at_risk | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-MEALPLAN | Age 49 is below the age-50 student exemption and the half-time student meets no other exemption. |
| ✅ | `blind-19` | snap | exempt | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-AGE | Age 50 or older is a student exemption, and half-time enrollment exempts the person from the general SNAP work requirements. |
| ✅ | `blind-20` | snap | exempt | exempt | exempt | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORKSTUDY | Participating in work-study is a student exemption regardless of hours or earnings. |
| ✅ | `blind-21` | snap | exempt | exempt | exempt | SNAP-EX-STUDENT, SNAP-CE-HOURS, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORK20 | A full-time student in paid work 20 hours a week (86.6 hours a month) meets the 20-hour student exemption. |
| ✅ | `blind-22` | snap | compliant | compliant | compliant | SNAP-CE-HOURS, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-WORK20 | Less-than-half-time enrollment is outside the student rule, so the general work rule applies and 86.6 hours a month meets the 80-hour requirement. |
| ✅ | `blind-23` | snap | at_risk | at_risk | at_risk | SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STU-WORKSTUDY | A meal plan of more than 10 meals a week bars a student from SNAP even with a work-study exemption. |
| ✅ | `blind-24` | snap | exempt | exempt | exempt | SNAP-EX-CHILD, SNAP-EX-STUDENT, SNAP-STUDENT-ELIG, SNAP-STUDENT-MEALPLAN, SNAP-STU-CHILD-UNDER-6 | A 10-meal plan is within the limit and caring for a child under 6 is a student exemption (and a general work-rule exemption). |
| ❌ | `blind-25` | snap | at_risk | needs_info | at_risk | SNAP-STUDENT-ELIG | Work plus volunteering totals 79 hours, one short of 80 a month, and $400 a month is below $217.50 a week. |
| ❌ | `blind-26` | snap | compliant | exempt | exempt | SNAP-EX-WORK30, SNAP-STUDENT-ELIG | Earning $217.50 or more a week before taxes (about $942 a month) meets the SNAP work requirement even under 20 hours a week. |
| ❌ | `blind-27` | snap | at_risk | needs_info | at_risk | SNAP-STUDENT-ELIG | Since Nov 1 2025 only a child under 14 exempts the household; a parent whose youngest child is 14 is subject and has no activity. |
| ✅ | `blind-28` | snap | exempt | exempt | exempt | SNAP-SCOPE-AGE, SNAP-STUDENT-ELIG | Age 65 is above the 18-64 range the SNAP work requirement and time limit apply to in Pennsylvania. |
| ❌ | `blind-29` | snap | at_risk | needs_info | at_risk | SNAP-STUDENT-ELIG | Being a veteran stopped being a SNAP work-requirement exemption on Nov 1 2025 and the person has no activity. |
| ✅ | `blind-30` | snap | needs_info | needs_info | needs_info | SNAP-STUDENT-ELIG | 40 hours is below 80, but earnings are unknown and $217.50 or more a week would meet the requirement. |
