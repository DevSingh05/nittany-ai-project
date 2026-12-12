# CoverageKeeper: model card and limits

Last updated Dec 11 2026, against `main` at commit `87671d8`. Numbers come from [facts.md](facts.md).

This page says what the AI in CoverageKeeper does, what it doesn't do, what we have and haven't tested, and where it is likely to fail. It's written for judges, partners and anyone deciding whether to trust a result.

---

## 1. The three parts, and which one decides

| Part | AI? | What it does | What it does not do | Code |
|---|---|---|---|---|
| **Document extraction** | Yes (vision model) | Reads one photo or PDF. Classifies it (DHS notice, paystub, school enrollment, medical note, other), writes a one-sentence summary, pulls out fields (dates, amounts, employer, enrollment level), and gives one confidence score for the whole document. Paystub hours and pay are converted to monthly figures **in Python**, not by the model. | Decide anything about eligibility. Store the document. Read more than one document per call. | `backend/app/ai/extract.py` |
| **Interviewer** | Yes (text model) | Asks one plain-language question at a time about facts the rules engine still needs, in English or Spanish, and proposes structured facts from the answers. A proposed fact is used only if it traces to the person's own words, the answer parser's reading of a scripted question, or a confirmed value; anything else is shown to the person to confirm (`backend/app/ai/grounding.py`). Every reply shown on screen passes a regex check that swaps in a scripted line if the model states an eligibility outcome, and a guard that rejects numbers with no source. | Decide eligibility. Give legal advice. Ask about anything the rules don't need. | `backend/app/ai/interview.py` |
| **Rules engine** | **No** | Takes the facts and returns exempt / compliant / needs info / at risk for Medicaid and SNAP, rule by rule. Each rule has an ID, a met / not met / unknown result, an explanation, a source link (CFR, U.S. Code or PA DHS) and the proof that would back it. Missing facts give "needs info", never a guess. | Use any model. Change its answer based on wording. | `backend/app/rules/` (43 rules, version `2026-12-12`) |
| **Dates and deadlines (time model)** | **No** | Pure date arithmetic on dates the person gave: which months count for a renewal or an application (one qualifying month in the window), whether the hold-harmless period covers the renewal (through June 30 2027), the first renewal where the work rule can count, and the date to answer a letter by (30 days for Medicaid, 10 for SNAP). Each date carries its source, a quote and a status from the policy pack. The results screen and the DHS script say what each date is. | Change a status because of today's date. Invent a personal coverage end date: the sources give only a floor (July 1 2027) and the renewal where the rule first counts. Count a person's SNAP months. Count the two edge months DHS has not ruled on. | `backend/app/rules/time_model.py`, `date_rules` in `backend/app/policy_packs/PA.json` |
| **Proof packet** | No | Builds the PDF from templates and the rules engine's output. | Call any model. | `backend/app/services/packet.py` |
| **Student SNAP-gap model** | Yes (logistic regression we trained) | Offline analysis of public Census data (ACS 2023 PUMS): estimates how many PA college students look SNAP-eligible and which regions and groups are most often not in SNAP households. Results are a precomputed JSON served at `/api/insights`. | Run on any user. Score, rank or screen any person. Touch eligibility. | `ml/student_snap_gap/`, `backend/app/services/insights.py` |

**Every eligibility decision comes from the rules engine.** If the model is wrong about a fact, the rules engine will reason correctly from a wrong fact, so the risk lives in extraction and the interview. That's why the sections below focus on those two.

**A bug in this claim, found Dec 11 2026 and fixed.** Until then the live interviewer's facts went into the rules engine unchecked, and the guard looked only at the numbers in the model's sentences, with the model's own facts counted as a valid source. A mocked model that invented 120 work hours changed a result, and the guard reported nothing. Now each fact the model writes is a proposal: it is applied only when it traces to what the person wrote or to a confirmed value, and otherwise waits for the person's yes. Proposed values are never a source for the guard. In a replay of 36 scripted turns, 0 of 23 invented facts reached the engine (20 of 23 before the fix); see [eval-results.md](../evaluation/eval-results.md#interview-fact-grounding-0-of-23-invented-facts-reached-the-rules-engine). What is still open: a number the person really wrote can be filed under the wrong fact, yes/no answers to questions in the model's own words need a confirm tap, and facts the model reads from documents rely on the upload screen's confirm step. None of this has been measured against a live model.

## 2. Models

| Setting | Model | When it's used |
|---|---|---|
| Default | **Claude Sonnet 5.5** (`claude-sonnet-5-5`) via the Anthropic API | `LLM_PROVIDER=auto` with `ANTHROPIC_API_KEY` set. Extraction runs at effort `medium`, the interviewer at `low`. |
| Refusal fallback | Chosen by Anthropic (`fallbacks: "default"`) | If Sonnet 5.5 declines a request, Anthropic's server-side fallback may answer with another Claude model in the same call. We don't log which model answered. |
| Free option | **Gemini** (`gemini-flash-latest`, an alias Google moves to its newest Flash model) via the Gemini API | `LLM_PROVIDER=gemini`, or `auto` with only `GEMINI_API_KEY` set. Added Dec 11 so the team can demo without paying. **See §7 before using the free tier with real people.** |
| Configured, unused | Claude Opus 5.5 (`claude_model_heavy`) | No current code path calls it. |
| No model | `DEMO_MODE=true` | Extraction returns canned results for the 9 sample documents; the interviewer is a deterministic script. |

All LLM calls go through `backend/app/ai/llm.py`. No LLM is fine-tuned or trained by us. The only model we train is the student SNAP-gap logistic regression (§8a), which runs offline on public survey data and never on a user.

## 3. What extraction was tested on

- **9 synthetic PNG documents** in `frontend/public/demo-docs/`: two paystubs for Maria, a DHS notice and doctor's note for James, a DHS notice, enrollment letter and paystub for Priya, and a financial aid offer and SNAP denial notice for Jordan. The extraction eval scores the original 7 (Jordan's 2 aren't in it yet).
- They were **rendered by our own script** (`backend/scripts/make_demo_docs.py`) from the same records the eval uses as ground truth. They are clean, flat, typed, English, single-page images. No camera, no glare, no handwriting.
- The harness (`backend/evals/run_extraction.py`) checks 24 fields across the 9 sample documents. **Live result, Dec 11 2026: Claude Sonnet 5.5 read 23 of 24 fields correctly and identified 9 of 9 document types.** The one miss is a label of ours that is not on the page. The harness runs on Claude or Gemini. One Gemini free-tier run read 20 of 24, with one document lost to a server error, and we do not have a clean Gemini run yet. This is still the easy case, because the documents are clean renders of the same records used as ground truth.
- No real DHS letter, real paystub or real user photo has ever been sent through the system.

## 4. Known failure modes

Each of these is expected, not observed: we haven't tested any of them.

| Input | What probably goes wrong | What the prototype does today | What we'd add |
|---|---|---|---|
| **Blurry or dark phone photos**, glare, cut-off edges | Misread digits ($1,150 → $1,750), wrong pay period dates, missed fields. | The prompt asks for confidence under 0.5 if the image is blurry or cut off; the UI shows a low/medium/high confidence bar per document. If the call fails, the user sees "We couldn't read this document" and can answer questions instead. | Per-field confidence and a confirm step before the rules run (issue #26). An image-quality check before upload. |
| **Handwriting** (cash-work logs, doctor's notes, employer letters) | Low recall, invented values that look plausible. | Same as above. | Route handwritten docs straight to "please confirm each number." |
| **Multi-page letters** | Photos are one page per upload. A notice whose deadline is on page 2 may be read as having no deadline. PDFs go to the model whole, but we've never tested a multi-page PDF. | Nothing specific. | Let users group pages into one document; test on real multi-page DHS notices. |
| **Non-English documents** (Spanish, Nepali, Arabic, others common in PA) | The model can probably read Spanish; other languages are unknown. Field names and summaries come back in English. | Nothing specific. The UI and packet have Spanish text, but extraction summaries are English. | Measure per language (see §5). |
| **Unusual payroll formats** (ADP, Paychex, small-employer handwritten stubs, year-to-date columns) | Picking the year-to-date total instead of the period amount; wrong pay frequency, which multiplies the monthly figure by the wrong factor. | The prompt says "gross pay for the period (not year-to-date)". Monthly math is in Python, and the summary shows the formula used ("period amount × 26 / 12"). | A test set of real, redacted payroll formats. |
| **Gig-income screenshots** (DoorDash, Uber, Instacart weekly summaries) | No hours on the screen, so hours come back empty; tips vs. pay confusion; weekly vs. monthly mix-ups. None of our 9 samples is a gig-app screenshot. | Missing hours become "unknown", so the interview asks for them. | Add gig-app screenshots to the test set. |
| **Prompt injection** (text in a document telling the model what to do) | Model follows embedded instructions. | The system prompt says to treat document text as data; output is forced into a JSON schema; the rules engine ignores anything that isn't a typed fact. | Red-team set of adversarial documents. |
| **Model numbers in chat replies** | The interviewer could state a wrong date or dollar amount. | The provenance guard checks every date, dollar amount, hour count, day count, percentage and rule ID in a reply against the confirmed facts, the documents, the rules engine's output and the person's own messages. One repair attempt, then a scripted line. A regex blocks eligibility claims. | A live-model audit of how often it fires. |
| **Model-written facts** | The interviewer could write a number or a yes/no the person never said, and the rules engine would decide from it. This happened in live mode until Dec 11 2026. | Fact grounding (above): untraced facts are held for a one-tap confirm and never reach the engine or the guard's allowed set. The guard report counts facts accepted, held and rejected. | A live interview eval; the same check for facts read from documents. |
| **Silent fallback** | If the live model call fails, the interviewer quietly switches to the scripted version. Users aren't told. | Logged server-side only. | Show a small "offline mode" note when this happens. |

## 5. Fairness risks and the test that would catch each

The rules engine treats the same facts the same way for everyone. The unfairness risk is that **extraction works worse for the people most likely to lose coverage**: people with old phones, irregular jobs, handwritten records, or documents in another language. If that happens, they get more errors and more "needs info" results, and those results are slower to fix.

| Risk | Test that would catch it | Pass bar we'd set | Status |
|---|---|---|---|
| Worse accuracy on Spanish (and other-language) documents | Extraction accuracy **reported separately by document language**, same document types in each group | No group more than 5 points below English | Not run. Needs real or realistic non-English documents. |
| Worse accuracy on some document types (gig screenshots, handwritten stubs, DHS notices vs. paystubs) | Accuracy **by document type** | Each type ≥ 90% on dollar amounts and dates | Not run. Today we have 0 gig screenshots and 0 handwritten documents. |
| Worse accuracy on low-quality photos | Same documents re-photographed at three quality levels (scan, good phone photo, poor light / angle); accuracy **by photo quality** | Poor photos must either be read correctly or get confidence < 0.5; a confident wrong answer counts as a failure | Not run. |
| Spanish interview asks worse questions or parses answers worse | Same scripted conversations in English and Spanish; compare the facts that come out | Identical facts | Not run for the live model. The scripted interviewer has unit tests for some Spanish answers. |
| "Needs info" falls more on some groups | Share of sessions ending in needs info, by language and document type, in a pilot | No large gap without a policy reason | Needs a pilot. |

We would publish these numbers broken out by group, not just a single overall accuracy.

**What we did check (rerun Dec 12 2026).** We ran metamorphic tests on the rules engine with `backend/evals/run_fairness.py`. 129 of 129 verdicts (125 scenarios and 4 demo personas) stayed the same across 2,709 changes to name, language, county, document filename, order of facts and free text. More hours, more income or an added exemption never made a verdict worse (0 violations in 5,690 pairs), with one exception that comes from the law and is reported apart: for someone who gets SNAP, a new SNAP exemption removes the Medicaid SNAP exclusion (42 CFR 435.554(c)(7)), which happened in 19 of 433 such pairs, and the Medicaid verdict flips exactly once at 80 hours and once at $580. `Facts` has no race, ethnicity, gender or immigration field. The engine does read age, disability, pregnancy, veteran rating and tribal membership because the statute names them. These are self-run property checks of our own code, not an external audit. They say nothing about extraction or the interview, which are the risks in the table above. Full output is in [eval-results.md](../evaluation/eval-results.md#fairness-and-stability-checks).

## 6. Out-of-scope uses

CoverageKeeper must not be used for any of these:

- **As a DHS determination.** Only DHS and the County Assistance Office decide eligibility. Every result and packet says so.
- **As legal advice.** It gives information and points to legal aid (PHLP's helpline is in every packet).
- **By caseworkers or agencies to deny, reduce or delay anyone's benefits.** The tool is built to help people prove they qualify. A "not met" or "at risk" result means "we didn't find proof yet", not "this person is ineligible." Using it to screen people out would turn its unknowns into denials.
- **To collect or build records on people.** No accounts, no database, no analytics in the prototype. Any future version that stores data needs consent, a partner's data agreement and a deletion policy first (see the privacy section of the [prototype documentation](../submission/prototype-documentation.md#6-responsible-ai-privacy-and-ethics)).
- **For people outside Pennsylvania or programs other than Medicaid expansion and SNAP.** The rules are PA-specific.

## 7. Misuse plan

| Misuse | Harm | What limits it |
|---|---|---|
| Someone enters false facts to get a reassuring verdict | They mislead themselves and skip getting real proof. | CoverageKeeper never submits anything. DHS still verifies. Every packet lists the proof DHS will ask for, so a packet built on false facts has nothing to attach. |
| Someone uses a packet to pressure a caseworker ("the app says I'm exempt") | Friction at the County Assistance Office. | Packet says "Your County Assistance Office makes the final decision" and shows the rule source, so the caseworker can check it. |
| An agency or vendor uses CoverageKeeper to pre-screen people out | Eligible people denied on our unknowns. | Out-of-scope (above). If we license or share the code for a pilot, the agreement would forbid this use. |
| Someone uploads another person's documents | Privacy harm. | No storage, so nothing accumulates. A pilot would add a consent screen (see the privacy section). |
| Fraud: someone edits a paystub image to show more income | Could produce a "compliant" verdict. | DHS checks wage data. We don't verify authenticity and say so. |
| The free Gemini tier is used with real people's documents | Their documents may be read by Google reviewers and used to improve Google products ([Gemini API terms](https://aistudio.google.com/docs/terms), effective Mar 23 2026). | Free tier is for synthetic demo documents only. Real users need the Anthropic API or a paid (Cloud Billing) Gemini project. See §8. |

## 8. Cost per completed packet

Estimates, not measurements. Prices checked Dec 11 2026 ([Anthropic](https://platform.claude.com/docs/en/about-claude/pricing), [Gemini](https://aistudio.google.com/docs/pricing)). The packet PDF itself makes no model calls, so one completed packet costs one session.

Assumed session: 3 document photos (about 3,500 input and 600 output tokens each) plus a 5-turn interview (about 3,000 input and 300 output tokens per turn). Total ≈ 25,500 input + 3,300 output tokens. Image token counts differ between providers, so the Gemini row is rougher.

| Item | Cost | Notes |
|---|---|---|
| Claude Sonnet 5.5 ($2 / $10 per M tokens) | **≈ $0.09** per packet | $0.051 input + $0.033 output. Sonnet 5.5 thinks by default and thinking is billed as output; 3,000 extra thinking tokens would make it ≈ $0.12. |
| Gemini 3.8 Flash, paid tier, through Dec 31 2026 ($0.75 / $3.75) | **≈ $0.03** per packet | Google's output price includes thinking. |
| Gemini 3.8 Flash, paid tier, from Jan 1 2027 ($1.50 / $7.50) | **≈ $0.06** per packet | Google has announced this price change. |
| Gemini free tier | $0 | **Demo with synthetic documents only.** Google may use inputs to improve its products and human reviewers may read them. |
| Hosting | $0 to about $50 / month | Small web app and API; no document database to secure. Free tiers for the prototype. |
| Rule maintenance | about 2–4 staff hours per DHS update, plus about 1 hour of legal aid review | Change one rule and its test, rerun the 125 scenarios and the DHS worked examples, bump the rules version. |

At 10,000 packets the model cost is about $900 on Sonnet 5.5 or about $600 on paid Gemini (2027 prices). Staff time for rule updates costs more than the model calls.

We'll replace these with measured numbers by logging token usage per session in the extraction eval and in pilot sessions.

## 8a. Student SNAP-gap model (outreach targeting)

Full write-up: [student-snap-gap.md](../evaluation/student-snap-gap.md). Issue #32.

| | |
|---|---|
| **What it is** | Survey-weighted, L2-regularized logistic regression (scikit-learn). Predicts "household did not receive SNAP in the past 12 months" among 490 ACS 2023 PUMS records of PA college students who look SNAP-eligible (ages 18–49, in college, not in group quarters, ≤130% of poverty, works 20+ hrs/week or has a young child). Features: age band, sex, race/ethnicity, region (8), work-hours band, parent status, undergraduate/graduate, public/private school, disability, lives with a parent. |
| **Headline it supports** | ≈66,500 (±6,700) likely-eligible students; ≈76% (±4 pts) in households not receiving SNAP (facts E8). Replicate-weight 90% MOEs. |
| **Metric** | Holdout AUC **0.76** vs 0.50 baseline; 4-fold CV AUC 0.69–0.80. Accuracy 0.737 vs 0.722 for always predicting the majority class, so it barely beats the baseline on accuracy. Brier 0.178 vs 0.204. Over-confident in the middle of the score range. Holdout is small (n=123), split by household. |
| **What it's for** | Deciding where and to whom to send "you may qualify for SNAP" outreach: by region, campus area and group. The useful output is the coefficients (e.g. private-college and grad students and students living away from parents are more often missing), not predictions. |
| **Limits** | Proxy population: no work-study, half-time, meal-plan or asset data. Household-level, self-reported SNAP flag, which the ACS under-reports. 2023 data. 85 of 95 PUMAs have too few records for their own estimate (suppressed). Race/ethnicity coefficients describe who is already in SNAP households and must not drive who gets help. |
| **Misuse** | Scoring, ranking or screening an individual student or applicant; using predicted "not in SNAP" as a reason to deny or deprioritize anyone; quoting PUMA-level numbers flagged unreliable or suppressed; quoting 66,500 as "eligible students" without "look eligible" and the caveats. CoverageKeeper never runs this model on a user. |

---

## 9. What's real vs. demo

As of Dec 11 2026.

| Piece | Status | Detail |
|---|---|---|
| Rules engine, 43 rules with sources | **Real** | Runs on every request. Deterministic, unit-tested. Checked line by line on Dec 12 2026 against the PA SNAP Handbook (chapters 514, 535, 536), DHS's Medicaid pages, briefing and CM 710 letter, and 42 CFR 435.552 and 435.554; each source is in the policy pack with the date read, a quote and a status. Two rules rest on things that can change: medically frail (`MA-EX-FRAIL`, **contested**: Massachusetts v. Oz, D. Mass. Oct. 29 2026, can be appealed) and the SNAP exemptions Pennsylvania grants at its own discretion (short-term homelessness, back at work in 60 days; the state has a limited number). |
| 125/125 policy scenarios | **Real, but self-graded** | Our team wrote both the rules and the expected answers from the same reading of the policy. It shows the code matches our reading, not that our reading is right. On Dec 11 this set passed 68 of 68 while the engine was wrong about homelessness, household income and medical frailty. |
| DHS worked examples, 16 of 17 | **Real, partly outside** | 17 examples DHS prints in its Handbook and policy clarifications, with DHS's outcome. We entered the facts. One false OK is open: a child already counted in another SNAP household. SNAP only. |
| Blind set, 19 of 30 (first run 28 of 30) | **Real, aging** | Written by a separate AI reader before the engine knew the Handbook exemptions. 0 false OK now, 1 on the first run. See [blind-eval.md](../evaluation/blind-eval.md) for why the number went down. |
| Proof packet PDF (English and Spanish) | **Real** | Generated from templates and rule output. Rule explanations inside the Spanish packet are still in English. |
| "What to tell DHS" script, calendar reminder, read aloud | **Real** | Deterministic, no model. The script (`POST /api/script`, `backend/app/services/script.py`) fills fixed English and Spanish templates from the rules that are met and cites each rule. It lists pay stubs as the only 2027 attachment for Medicaid and the rest as proof to keep for 2028. The calendar file (.ics, reminder 7 days before) and the Listen button (browser `speechSynthesis`) run in the browser. Voice quality depends on the voices installed on the device. Proof names inside the Spanish script are still in English. |
| Web app: upload → interview → results → packet | **Real** | Runs against the API and fails closed (issue #81). If a request fails (server unreachable, or any answer outside 200-299, including a 413 for a photo that is too large), the screen shows an error and a "Try again" button, keeps what the person entered, and shows no result. It never falls back to made-up documents or to the small TypeScript copy of the rules. That copy (`frontend/lib/mock.ts`) agrees with the Python engine on only 56 of our 98 scenarios, so it is used only in an explicit offline demo build (`NEXT_PUBLIC_USE_MOCKS=true`), which shows an "Offline demo: sample data, not your documents" banner on every step. A normal build does not ship that code: `pnpm test` (`frontend/lib/api.test.ts`) and `pnpm check:bundle` check this in CI. |
| Spanish UI and packet text | **Real, unreviewed** | Written by the team and AI. No native speaker has reviewed it. |
| Live AI extraction (Claude or Gemini) | **Built, barely exercised** | Code exists and is unit-tested with a mocked model. As of this commit we have no record of a scored live run, and the team was still arranging an API key on Dec 11 (issue #22). |
| Live AI interviewer | **Built, barely exercised** | Same. Falls back to the scripted interviewer on any error. |
| Demo personas (Maria, James, Priya) | **Fictional** | Composites written from the rules. Not real people. |
| Sample documents | **Synthetic** | 7 PNGs made by our script, not photos. |
| Per-field confidence, confirm step, number guard | **Real** | Issue #26, merged. Every number in an interview reply must trace to the person's facts, documents, messages or the rules (`backend/app/ai/guard.py`). |
| Tamper demo | **Real, server-side only** | `GUARD_TAMPER=true` on the API server corrupts one number per draft so the guard visibly catches it. It is not a request field or a URL switch: a caller cannot turn it on (issue #87). Off on the public deployment. |
| SMS reminders, navigator view | **Not built** | Planned for the MVP. |
| Partners | **None yet** | Outreach planned to PHLP, MidPenn Legal Services, Penn State Lion's Pantry and others. No one has agreed to anything. |
| Real-user data | **None** | No real person has used the tool. |

## 10. Not yet measured

- **Extraction accuracy on real documents.** On our 9 clean synthetic documents Claude read 23 of 24 fields and 9 of 9 document types ([eval-results.md](../evaluation/eval-results.md)). On real letters and phone photos it is not measured, and cannot be until we have redacted real documents.
- **Extraction accuracy by language, document type and photo quality** (§5).
- **Whether our reading of the policy is right.** Checking against DHS's Handbook on Dec 12 found and fixed several wrong rules, which is evidence the earlier reading was not reliable. It still needs review of the 108 scenarios (or a new 50-case set) by a legal aid partner. There are no worked Medicaid examples from DHS to test against yet.
- **False OK on real cases.** We count it on three sets (0, 0 and 1). We have no real case outcomes.
- **Interviewer quality:** whether it asks the right questions, whether it parses answers correctly, how often the eligibility-claim filter fires, how often a proposed fact is held, and how often a held fact was in fact right.
- **Live-model reliability:** how often a call fails, is refused, falls back to another model, or times out.
- **Actual token use and cost per session** (§8 is an estimate).
- **Time to packet** for a real person.
- **Reading level** of the UI and packet text. Scored by formula on Dec 12, 2026: English body text is about grade 3.7 (Flesch-Kincaid); Spanish scores 82.3 on Fernandez Huerta, over our bar of 80 (about 6th grade); 32 single strings are over their bar (down from 103 before the copy rewrite in issue #86). See [eval-results.md](../evaluation/eval-results.md). No reader has been tested.
- **Spanish quality** (not reviewed by a native speaker).
- **Accessibility:** no screen-reader test or WCAG audit yet.
- **Whether anyone kept coverage because of it.** Needs a partner, consent and follow-up after July 1 2027.
