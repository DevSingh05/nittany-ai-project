# CoverageKeeper Era 2 roadmap

Written Dec 11, 2026 by agent:lead from a 16-agent research pass: eight angles (next rounds, users, policy, AI, product, trust, engineering, landscape), each then attacked by a skeptic that re-checked the claims against sources and the code. 61 proposals came back; the skeptics dropped none outright but corrected or narrowed every one. This is the merged result. I reproduced the top three bugs myself before posting.

## The five findings that change the plan

1. **Our headline claim has a hole.** "The AI never decides" is not true in live mode. The interviewer's structured facts go straight into the rules engine unchecked (`backend/app/ai/interview.py:829`). A mocked model that invents 120 work hours flips a verdict, and the guard reports nothing, because it checks the AI's sentences and not the facts it writes. Two agents found this independently.
2. **The live site can give a real person a fictional person's result.** I posted a blank image named `my-paystub.png` to the public API today and got Maria's hours and income back, with no demo flag. Separately, when any request fails, the web app silently switches to a second, smaller rules engine written in TypeScript that agrees with the real one on only 56 of our 98 scenarios (4 of the misses say "safe" when the real engine does not). A phone photo over 4.5 MB triggers exactly that on Vercel.
3. **Several rules are wrong, and the sources that settle them are public.** The PA SNAP Handbook and DHS's Aug 26, 2026 briefing answer most of our "open questions". Confirmed by running the engine: a homeless SNAP recipient is marked at risk although PA exempts them; the Medicaid income test uses individual earnings where DHS says household income; "TRIO" is accepted for any school although PA approves it only at specific ones; the medically-frail logic predates an Oct 29, 2026 court ruling; and the engine wants 80 hours every month when a renewing enrollee needs **one qualifying month since their last renewal**.
4. **We are positioned as the thing that is already crowded.** DHS runs a live SNAP work-rule screener and has announced a Medicaid one. Free sites already offer exemption checks and hour logs. What nobody on the enrollee side does: take a **named DHS letter or form** and say exactly what to answer, with which proof, by which date, citing Pennsylvania's own rules. That is our lane. The people with a live paperwork problem **today** are on SNAP (DHS says about 89,000 Pennsylvanians have lost SNAP since Sep 2025) and students wrongly denied it. Medicaid enrollees can self-attest through 2027 and nobody loses coverage before July 1.
5. **Our calendar was wrong.** See the dates below. The code review is pass/fail and asks "would the project fail without the AI component", while our easiest run path (`DEMO_MODE=true`) makes zero model calls.

## Dates, corrected from the official pages

| Date | What | Note |
|---|---|---|
| Jan 6 | Prototype winners announced | Last year 15 of 40 advanced. Bi-weekly check-ins start after selection. |
| First week of Jan | Faculty or staff adviser + IRB determination request (HRP-594) | Approval cannot be retroactive. Penn State advises about 6 weeks. Student submissions need an adviser. |
| Feb 28 | Our own feature freeze | Leaves two weeks for eval runs, video and summary. |
| Mar 16, 5 p.m. | MVP code, uploaded to the Alliance's GitHub | The Phase 3 page also puts the 5-minute video and 1-page summary here. The main page says Mar 17–26. Plan for Mar 16 and ask. |
| Mar 29 | Selection | |
| Apr 1–2 | Required practice pitch | |
| Apr 5 | 5-page supporting document | Was not in our plan at all. |
| Apr 15 | Pitch: 7-minute live demo + 7 minutes of questions | |

## Phase 0: make it true (now to Jan 6). Agents can do all of this.

| # | Work | Why |
|---|---|---|
| P0-1 | **Ground every AI-written fact.** A number, date or yes/no from the interview or a document is a proposal the person confirms with one tap before the engine uses it. Guard the facts, not only the prose. | Makes "the model cannot change a verdict" true by construction. |
| P0-2 | **Fail closed.** No silent fallback to the TypeScript mock engine or made-up documents in a normal build. Show an error and a retry. Mocks only in an explicit offline demo build. | A wrong "safe" from a fallback is the worst error we can make. |
| P0-3 | **Honest demo mode.** Canned results only for the exact sample files. Every demo response carries a `demo` flag and the UI shows a persistent banner on the "my own documents" path. | Fixes the Maria bug on the live site. |
| P0-4 | **Uploads that work from a phone.** Downscale and re-encode in the browser, handle HEIC, clear errors. Fix the pay stub parser writing 0 for a missing value. | Real photos are 5–12 MB. |
| P0-5 | **Fix the rules against the PA SNAP Handbook and the DHS briefing**: homelessness and domestic violence exemptions, VA disability, SNAP cross-exemption, household income, TRIO by school, TANF wording, medically frail after the court ruling. Record the two sources in the policy pack. | Seven confirmed errors. |
| P0-6 | **A time model.** Which month counts, the one-qualifying-month rule, the look-back for new applicants, hold-harmless to Jun 30, when the first real deadline falls. Rebuild the hours tracker around the renewal window. | The tracker currently shows red for someone who is fine. |
| P0-7 | **Say what is true in the copy.** Verdicts become "Based on what you told us, X appears to apply. DHS decides." Fix "when you close this page, they're gone" (false once a live key is set). | Lowers legal risk and matches the terms page. |
| P0-8 | **Housekeeping:** remove the placeholder `/api/analyze` route and the client-settable tamper flag, gate deploys on CI, pin the Vercel CLI, fix the demo people's 2027 dates. | Small, and embarrassing in a code review. |

## Phase 1: evidence that isn't self-graded (January)

- **A real-layout document benchmark, no partner needed.** DHS publishes the actual letters: the CM 710 Medicaid outreach letter in six languages and six SNAP forms and notices. Fill them with synthetic people, print, photograph at three quality levels, add synthetic damage (skew, blur, glare, low light). Headline metric: the **confident-and-wrong rate**, by document type, photo quality and language.
- **Tests from DHS's own worked examples.** The SNAP Handbook prints examples with the outcome DHS expects (about 14 usable). They replace our AI-written blind set as the independent check.
- **False-OK rate** on every eval: cases where we say exempt or compliant and the reference says otherwise. Publish it. Today it is 1 (blind-14).
- **AI-only baseline.** Same facts and policy text to a model with no rules engine, 68 + 30 scenarios, several models, five runs each. Shows why the rules engine exists, in numbers.
- **Interview eval** with about 60 scripted users in English and Spanish (terse, rambling, weekly figures, "I don't know", contradicts themselves, tries to instruct the bot). The live interviewer has never been measured.
- **Pre-register.** Write metric definitions and pass bars into the repo before running. Split dev and frozen test sets.
- **Browser tests in CI** (Playwright + axe). An automated accessibility scan found 0 violations today; lock that in.
- **A reviewer path:** `make review` runs live extraction and one live interview with one key and fails loudly. README leads with the live path.

## Phase 2: real people (January to February). Needs humans.

- **Adviser and IRB first** (see dates). Everyone running sessions does CITI training.
- **Campus partner: Student Care and Advocacy** (Basic Needs case management). Ask in order: a 30-minute conversation, then case managers running synthetic cases while thinking aloud, then offering it to students. The Lion's Pantry is for recruiting, not a partner: it does no benefits casework.
- **Usability sessions, two rounds:** 8–10 students with printed synthetic folders in January; own documents in February once cleared. Measure completion, time to verdict, and three comprehension questions (what is my status, what do I tell DHS, by when).
- **A two-hour legal review.** Don't ask a lawyer to "review the app". Send four pages: the rules with the cited text beside each, the disputed readings, ten borderline cases to label. First ask: Penn State Dickinson Law's Medical-Legal Partnership Clinic. Second: PHLP, one small specific ask.
- **Spanish reviewed by a native speaker**, including the English still inside the Spanish packet.
- **Letters of support** from whoever says yes. The top rubric band asks for "partnerships, or resources".

## Phase 3: features that follow from the positioning (February)

- **Letter explainer.** Keyed by the form number printed on a DHS document. The AI reads the form number, dates and names; fixed, cited text says what it is, what to do, by when, who to call.
- **A "send it" step:** the three DHS channels, the right form, separate named files for upload, a record that it was sent.
- **Official DHS alerts card.** DHS already runs free renewal and verification texts in English and Spanish. Walk people through turning them on.
- **Save progress on the device, no account,** plus a file the person can carry to a navigator. Off by default; never on in kiosk mode.
- **Navigator day sheet:** one page and a QR a client shows a helper. A multi-client dashboard only after three navigators ask for one.
- **Next steps for bad news:** volunteer hours through PA Navigate, the Pennie path and its 60-day window after losing Medicaid, the appeal clock.
- **Date-aware rules and a public policy changelog.**

## What we are choosing not to build

- **Our own SMS reminders.** DHS's are free and official, DHS tells people it never asks for information by text, and we would need a phone-number database our privacy page says doesn't exist.
- **A six-week navigator pilot before March.** The timing doesn't work and "kept coverage" can't be measured before July. Expert agreement and usability numbers are reachable; that is the evidence to get.
- **A multi-client dashboard, more languages beyond a narrow slice, and a second state,** until someone who would use them asks.

## Only people can do these

1. Recruit a faculty or staff adviser. Nothing in Phase 2 starts without one.
2. Email the Alliance (nittanyai@psu.edu): is the video due Mar 16 or by Mar 26, how does the repo get into their GitHub, are MVP prizes 5 or 10.
3. File the IRB determination request and do CITI training.
4. Contact Student Care and Advocacy, the Dickinson clinic and PHLP.
5. Find a native Spanish speaker to review the copy.
6. Decide who pays for a commercial API key with zero data retention before any real document is uploaded.

## Open questions

- Will this year's code review use last year's criteria, including "would the project fail without the AI component"?
- Does the team want to publish or present pilot results outside the competition? If yes, the IRB route is an exempt study, not a determination.
- Does University Health Services still have a student insurance advocate? The role is in 2019–2022 news but not on the current page.
- Which sub-prizes exist this year and who sponsors them?

The full research (every proposal, source and skeptic's correction) is kept by agent:lead and can be posted on request.
