# CoverageKeeper: prototype documentation

Nittany AI Challenge 2026-27, Prototype Phase. Submitted Dec 11 2026.

---

## 1. Team information

**Project title:** CoverageKeeper

> Contact details (PSU emails, the primary contact's phone) go **only in the Challenge Portal**, never in this public repo.

| Name | Role | Campus | College |
|---|---|---|---|
| Dev Singh | [role] | [campus] | [college] |
| Rishit [last name] | [role] | [campus] | [college] |
| Deekshith [last name] | [role] | [campus] | [college] |
| Devaj [last name] | [role] | [campus] | [college] |

**Primary point of contact:** [name] (email and phone in the portal)

**Faculty/staff adviser (optional):** [name or "none"]

**Repository:** https://github.com/DevSingh05/nittany-ai-project

---

## 2. Problem/Opportunity Statement

### The problem

On January 1 2027, adults aged 19 to 64 who get Pennsylvania Medicaid through the expansion have to show 80 hours a month of work, volunteering, job training or school, or $580 a month in income, unless they qualify for an exemption ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). They also move from yearly to six-month renewals. The state expects about 310,000 Pennsylvanians to lose Medicaid from H.R. 1's Medicaid changes as a whole (not the work requirement alone), including some who are still eligible ([WPSU, Aug 10 2026](https://radio.wpsu.org/2026-08-10/with-monumental-medicaid-changes-looming-pennsylvania-braces-for-healthcare-coverage-losses); [PHLP](https://www.phlp.org/en/news/historic-medicaid-cuts-coming-to-pennsylvania-310-000-could-lose-coverage)). The Shapiro Administration says H.R. 1 puts coverage at risk for more than 700,000 Pennsylvanians ([WFMZ, Dec 7 2026](https://www.wfmz.com/news/area/pennsylvania/pa-nj-opt-in-to-six-month-hold-harmless-period-as-medicaid-work-rules-take/article_c3baea7d-955a-40fb-981c-a9b0ff3162c3.html)). Every number in this document is listed with its source and date in [facts.md](../product/facts.md).

**What has to be proven, and when.** People already on Medicaid report at their first renewal in 2027. In 2027, DHS first tries to confirm the requirement or an exemption from data it already has. If it can't, it sends a letter with 30 days to respond, and the person can **self-attest** (state for themselves) that they meet the requirement or qualify for an exemption. **Paid work is the exception: it must always be verified**, for example with a pay stub. In **2028**, self-attestation goes away and people must provide reasonably available documentation at application and renewal ([PA DHS, Medicaid changes FAQ](https://www.pa.gov/agencies/dhs/resources/medicaid/faq-medicaid-changes); [PHLP, Jun 19 2026](https://www.phlp.org/en/news/an-update-on-medicaid-work-requirements-what-the-interim-final-rule-means-for-pennsylvania)). People who get SNAP and are subject to a SNAP work requirement are excluded from the Medicaid requirement. So in 2027 the job is to know if you're exempt, answer DHS's questions correctly and on time, prove your paid work and income, fight a wrong SNAP denial, and be ready when documents are required for everything in 2028.

Most of those people won't lose coverage because they fail the test. They'll lose it over paperwork: a letter that goes unanswered, an exemption they didn't know to claim, or pay they couldn't document. DHS Deputy Secretary Hoa Pham told WPSU that people lose benefits "more often than not for failure to work through the administrative processes" rather than for failing the work rule itself.

SNAP already shows how this goes. H.R. 1 widened SNAP work rules to adults aged 55 to 64, to parents whose youngest child is 14 or older, and to veterans, people experiencing homelessness and former foster youth, starting in Pennsylvania on Nov 1 2025 ([Penn State Office of Rural Health](https://www.porh.psu.edu/help-available-in-pennsylvania-for-navigating-the-snap-changes/)). By July 2026, DHS estimated that roughly 98,000 Pennsylvanians no longer received SNAP because of those requirements ([Pennsylvania Capital-Star via PhillyVoice, Jul 12 2026](https://www.phillyvoice.com/year-later-one-big-beautiful-bill-act-pennsylvanians-snap/)).

### Who has it

- **Medicaid expansion adults**, especially people with irregular work: gig drivers, seasonal workers, people paid in cash, and people who care for a family member and don't know that caregiving can be an exemption.
- **SNAP adults** under the expanded work rules, many of whom are the same people.
- **Penn State students.** Half-time enrollment meets the Medicaid requirement in full, but only if the student reports it and DHS can see it ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). Students also miss food help they could get: GAO found that 59% of college students who were potentially eligible for SNAP did not report receiving it ([GAO-24-107074](https://www.gao.gov/products/gao-24-107074), 2020 data). The usual belief, sometimes repeated in a denial letter, is that college students can't get SNAP. In fact a student enrolled at least half-time qualifies if they meet one exemption, such as a work-study job "regardless of hours or earnings" or 20 hours a week of paid work ([PA DHS, SNAP for college students](https://www.pa.gov/agencies/dhs/resources/snap/snap-college-students.html); [7 CFR 273.5(b)](https://www.ecfr.gov/current/title-7/section-273.5)). Our own estimate from 2023 Census survey data is that about 50,900 Pennsylvania college students (±6,000) look SNAP-eligible under the student rules but live in households not receiving SNAP. It's a proxy with real limits (section 5).
- **Navigators** (legal aid, health center enrollment staff, campus basic-needs staff), who will see far more people than they can sit down with one by one.

### Why now

| Date | What happens | Source |
|---|---|---|
| Jul 4 2025 | H.R. 1 signed. | [Congress.gov](https://www.congress.gov/bill/119th-congress/house-bill/1/text) |
| Nov 1 2025 | Expanded SNAP work rules start in PA. | [PORH](https://www.porh.psu.edu/help-available-in-pennsylvania-for-navigating-the-snap-changes/) |
| Jun 3 2026 | CMS interim final rule on Medicaid community engagement published. | [CMS](https://cms.gov/newsroom/fact-sheets/medicaid-community-engagement-requirement-certain-individuals-interim-final-rule-comment-period-cms) |
| Early Dec 2026 | PA opts into the federal six-month "hold harmless" period. | [RCPA, Dec 2 2026](https://www.paproviders.org/pa-dhs-opts-in-to-cms-hold-harmless-period-for-medicaid-work-requirement-implementation) |
| **Jan 1 2027** | Work requirement, six-month renewals and one-month retroactive coverage start. DHS begins screening applications and renewals. | [PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) |
| Jan 1 – Jun 30 2027 | Hold harmless: nobody is denied or disenrolled *solely* for not meeting the work requirement. Other paperwork failures can still end coverage. | [PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) |
| **Jul 1 2027** | Full enforcement. People who don't meet the requirement or show an exemption can be denied or lose coverage. | [PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) |

The hold-harmless window is the opportunity. For six months, people get screened and get letters but can't lose coverage over the work rule, so it's a practice round. Our April 15 pitch lands eleven weeks before enforcement.

### The gap

States and CMS are spending on verification tools, but those tools check what's easy to check. KFF Health News reported in October 2025 that pilots in Louisiana and Arizona "can verify only income," and that neither could confirm other qualifying activities "or any of the numerous exemptions" ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)). In Louisiana, about 13,000 enrollees got a text with a link to confirm their income, and 894 completed it, just under 7%.

Exemptions are where eligible people fall through. PA's list includes caregiving for a child under 14 or a person with a disability, medical frailty, substance use treatment, pregnancy and postpartum, recent incarceration, former foster youth under 26, tribal membership, a 100% VA disability rating, people already meeting TANF or SNAP work rules, and temporary hardships such as a recent hospital stay ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). DHS says it will first check the data it already has; if that isn't enough, it sends a letter and the person has 30 days to respond. In 2027 most people can respond by self-attesting; paid work still has to be verified. A data match won't know that James spends his days caring for his mother. Someone has to ask him, help him claim the right exemption inside 30 days, and help him get ready for 2028, when he'll need documentation.

### Our method

CoverageKeeper does the asking. You photograph your DHS letter, paystubs, school enrollment letter or doctor's note. An AI model (Claude by default) reads them, asks short follow-up questions to find exemptions you didn't know you had, and hands the facts to a rules engine written in plain Python, where every rule cites a DHS or federal source. You get one of four answers (exempt, compliant, at risk, or "we need one more thing") and a PDF proof packet: the verdict and the rule behind it (what to tell DHS), the documents that back it up (what to attach where it's required, like pay stubs, and what to keep for 2028), the deadline, and how to submit through COMPASS, by phone or at the County Assistance Office.

---

## 3. MVP Use Case

These are the four demo personas. They're composites built from the rules, not real people.

**Maria, 34, Altoona. Cleaning and delivery jobs through an app.** She works about 62 hours a month, so on hours alone she fails. Paid work must always be verified, even in 2027, so this is a real 2027 case: she uploads two paystubs from the cleaning service. The model extracts the pay period, hours and gross pay from each, Python converts them to monthly figures, and the rules engine finds about $1,150 a month against the $580 income test and returns **Compliant**, citing the income rule. Her packet lists the paystubs as evidence and reminds her that her first renewal after January will check this, and that renewals then come every six months.

**James, 51, Lock Haven. Full-time caregiver for his mother, who has dementia.** No paid work. He uploads his DHS notice. The interview asks who lives with him and whether he looks after anyone; his answer triggers the caregiver-of-a-person-with-a-disability exemption. Result: **Exempt**. In 2027 he can self-attest to the exemption if DHS asks; CoverageKeeper drafts a short letter he can take to his mother's doctor asking for a statement of her condition and care needs, so he has documentation ready for 2028, and puts the 30-day response window on his checklist.

**Priya, 22, Penn State Altoona.** Half-time enrollment and a 10-hour-a-month campus job. Ten hours fails the hours test, but half-time school meets the requirement in full. Result: **Compliant through school enrollment**, flagged because she still has to report it. The packet tells her how to get an enrollment verification letter from the Registrar and upload it to COMPASS. A second card checks her against SNAP's student rules and points her to the Lion's Pantry and campus basic-needs staff if she might qualify.

**Jordan, 20, Penn State Altoona sophomore.** A current case, not a 2028 one: SNAP's student rules, denials and fair hearings apply today. Has a $2,500 Federal Work-Study award and works 8 hours a week. Applied for SNAP and was denied with one line: "College students are not eligible for SNAP." Jordan photographs the financial aid offer and the denial notice. The model reads the work-study award and half-time enrollment from the aid offer, and the notice date and denial reason from the notice. The rules engine checks every PA college-student SNAP exemption, each as its own cited rule: work-study (any hours), 20 hours a week of paid work, a child under 6, a child 6–11 without child care, a single parent of a child under 12, a DHS-approved program (such as Act 101, TRIO or Chafee), TANF, age, and being unfit for work. It also checks PA's meal-plan rule (no more than 10 meals a week). Eight hours a week misses the 20-hour rule, but work-study counts regardless of hours. Result: **SNAP: exempt from the student rule** (citing 7 CFR 273.5(b) and PA DHS's college-student page), and **Medicaid: compliant** through half-time school. Because the notice is a denial and an exemption is met, the packet adds a section, "What to do: reapply or request a fair hearing." It says the denial may be wrong, gives the last day to ask for a fair hearing (**Mar 1 2027**, 90 days from the Dec 1 2026 notice under 55 Pa. Code 275.3(b)(4) and 7 CFR 273.15(g)), explains how to reapply on COMPASS instead, and lists the aid offer as proof.

**Acting on the result.** The results page also answers "what do I say, and by when". A "What to tell DHS" card turns each rule the person meets into one short line they can say or select, such as "I am enrolled in school at least half-time", with the rule ID and source next to it. For Medicaid it lists what must be attached in 2027 (proof of paid work only), what to keep for 2028, and the 30-day response window. For SNAP it lists the proof to have ready. The card is built from fixed English and Spanish templates with no AI model, and it says "This is a guide, not legal advice. DHS makes the decision." Each deadline can be saved as a calendar file with a reminder 7 days before, and a Listen button reads the results and the script aloud in English or Spanish using the browser's own voices.

**Already in the prototype:** a Spanish interface and Spanish packets. No native speaker has reviewed them yet, and rule explanations inside the Spanish packet are still in English.

**What the MVP adds by March 16:** native-speaker review of the Spanish, SMS reminders before each renewal, a navigator view where a legal aid or health center worker sees a client's facts, verdict and missing documents on one screen, and a 50-case test set reviewed by a legal aid partner.

**Benefit:** someone at risk spends ten minutes with their phone instead of waiting for a caseworker, knows what to tell DHS, sends the pay proof that's required, and has the rest of their documents in order for 2028. Navigators spend their time on the hard cases.

---

## 4. Data availability

**Used in the prototype**

- **Rules:** PA DHS's [Medicaid changes page](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) and [Medicaid toolkit](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-toolkit), the [CMS interim final rule](https://www.federalregister.gov/documents/2026/06/03/2026-11094/medicaid-program-community-engagement-requirement-for-certain-individuals) (June 2026), PA DHS's SNAP work-requirement and [SNAP for college students](https://www.pa.gov/agencies/dhs/resources/snap/snap-college-students.html) pages, USDA SNAP student eligibility rules ([7 CFR 273.5](https://www.ecfr.gov/current/title-7/section-273.5)), and the SNAP fair-hearing time limit ([55 Pa. Code 275.3(b)(4)](https://www.pacodeandbulletin.gov/Display/pacode?file=/secure/pacode/data/055/chapter275/s275.3.html), [7 CFR 273.15(g)](https://www.law.cornell.edu/cfr/text/7/273.15)). We hand-encode these into rules with a version number and a source link on every rule.
- **Documents:** 9 synthetic documents made for the four personas: DHS notices, paystubs, an enrollment letter, a doctor's note, a financial aid offer and a SNAP denial notice. No real person's documents were used.
- **Public survey data:** the Census Bureau's [ACS 2023 1-year PUMS](https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/) for Pennsylvania (person records with person and replicate weights). We use it to estimate how many PA college students look SNAP-eligible but aren't in SNAP households, by region, and to fit the outreach model described in section 5. No user data goes into it, and nothing about a user comes out of it.
- **No personal data is stored by our backend.** Uploads are sent to the model provider for reading and then dropped. Details, including what the provider keeps, are in section 6.

**Needed for the MVP**

- **Labeled test cases:** about 50 realistic fact patterns with the correct outcome, written and reviewed with a legal aid partner (PHLP or MidPenn Legal Services). This gives us an accuracy number for both extraction and verdicts.
- **Real document layouts:** redacted or synthetic copies of actual DHS notices (such as the CM 710 outreach letter DHS mailed in fall 2026, renewal forms and requests for information) and common payroll formats (ADP, Paychex, gig-platform earnings screens), to test extraction on what people will really photograph.
- **Rule updates:** DHS operations memos and CMS guidance as they come out, especially the medical frailty definition, which DHS has not finalized.
- **Usage feedback** from pilot sessions with consent, stored without documents.

---

## 5. Technology

**Prototype**

```
photos / PDFs ─► Claude vision extraction ─┐
                                           ├─► Facts ─► Python rules engine (cited) ─► verdict ─► PDF packet
chat ─────────► Claude interviewer ────────┘
```

- **Frontend:** Next.js web app, mobile-first, since most users will be on a phone.
- **Backend:** FastAPI (Python). A shared Pydantic schema defines the `Facts` object that every part of the system reads and writes.
- **AI model:** Claude Sonnet 5.5 through the Anthropic API by default, or Gemini through Google's API (`LLM_PROVIDER`). Two jobs only. (1) Vision extraction turns a photo of a document into structured fields plus one confidence score for the document. (2) The interviewer looks at which facts the rules engine still needs and asks for them in plain language, one question at a time.
- **Rules engine:** deterministic Python with no LLM in it. Each rule has an ID (e.g. `MA-EX-CAREGIVER`), a met/not met/unknown result, an explanation, a citation URL and the evidence that would prove it. Unit tests cover the four personas.
- **Rules regression tests (Dec 11, self-graded):** the rules engine passes **68 of 68 regression tests against our reading of the rules**, covering every Medicaid and SNAP exemption, every PA college-student SNAP exemption, both ways to comply, the boundaries ($579 vs. $580, 79 vs. 80 hours, ages 18/19/64/65) and the "needs more information" cases. All 37 rules fire at least once ([eval-results.md](../evaluation/eval-results.md); `backend/evals/`). Our team wrote both the rules and the labels, so this shows the code matches our reading of the policy. We want a legal aid partner to check that reading on a 50-case MVP set; we don't have one yet. **Extraction accuracy (Dec 11, live):** Claude Sonnet 5.5 read **23 of 24 fields correctly and identified 9 of 9 document types** on our sample documents. The one miss is a label of ours that is not on the page. These are clean synthetic documents, so real letters and phone photos are still unmeasured. See [What's real vs. demo](../product/model-card.md#9-whats-real-vs-demo) and [Not yet measured](../product/model-card.md#10-not-yet-measured).
- **Blind check (Dec 11):** a separate reader who could not see our rules or tests wrote 30 cases from the primary sources. The engine agreed on **28 of 30** on the first run, with nothing tuned. Both disagreements are published in [blind-eval.md](../evaluation/blind-eval.md) and neither involves an at risk verdict. The reader was an AI agent, so this is a second reading and not legal validation.
- **Packet:** server-generated PDF. When a SNAP denial notice is uploaded and a student exemption is met, the packet adds a "reapply or request a fair hearing" section with the 90-day deadline computed from the notice date.
- **Visible model on PA data (outreach planning only).** From ACS 2023 PUMS, weighted with replicate-weight 90% margins of error: about **66,500** PA college students (±6,700) look SNAP-eligible under the student rules (ages 18–49, in college, not in group quarters, at or under 130% of poverty, working 20+ hours a week or a parent of a young child), and about **76%** of them (±4 points), roughly **50,900** students (±6,000), live in households that did not receive SNAP. A survey-weighted logistic regression (scikit-learn) predicts "household not receiving SNAP" among those students from age, sex, race/ethnicity, region, work hours, parent status, undergraduate/graduate, public/private school, disability and living with a parent. Holdout AUC is **0.76** against a 0.50 baseline (4-fold CV 0.69–0.80). Accuracy is 0.74 against 0.72 for always guessing the majority class, so it barely beats that baseline; its value is in the coefficients, which show where to look (students at private colleges, grad students and working students living away from their parents are more often missing). Results are mapped by region and PUMA (`/api/insights`); PUMAs with too few records are suppressed. **Caveats:** PUMS has no work-study, half-time or meal-plan data, so this is a proxy, not a count of eligible students; the SNAP flag is for the household and self-reported, and the ACS under-reports SNAP; the data is from 2023, before H.R. 1. The model is for deciding where to send "you may qualify" outreach. It never runs on a user and must never score, rank or screen an individual. Full write-up: [student-snap-gap.md](../evaluation/student-snap-gap.md), [model card §8a](../product/model-card.md#8a-student-snap-gap-model-outreach-targeting).
- **Demo mode:** every AI endpoint has a `DEMO_MODE` path that returns canned output, so the demo runs without a network connection.
- **Limits:** what the AI does and doesn't do, what it was tested on, known failure modes and fairness tests are in the [model card](../product/model-card.md).

**Planned for the MVP:** SMS reminders (Twilio or similar), reviewed Spanish, a navigator dashboard with role-based access, an evaluation harness that scores extraction and verdicts against the 50-case set, and hosting on Penn State-approved infrastructure if a campus partner signs on.

### Why the LLM never decides eligibility

A language model can read a messy paystub and ask a nervous person the right question (how well it reads real paystubs is something we still have to measure). It is not a reliable judge of whether 62 hours plus $1,150 meets a federal rule, and when it's wrong it sounds just as confident as when it's right. So we split the work. Claude turns messy input into facts, the rules engine turns facts into a verdict, and a human can read the rule and its source. If DHS changes a threshold, we change one line and its test, not a prompt. When the engine doesn't have a fact, it says `needs_info` rather than guessing; it never fills a gap with an assumption.

---

## 6. Responsible AI, privacy and ethics

Limits, failure modes, fairness tests and a misuse plan are written up in the [model card](../product/model-card.md), along with an honest [What's real vs. demo](../product/model-card.md#9-whats-real-vs-demo) table and a [Not yet measured](../product/model-card.md#10-not-yet-measured) list.

### Privacy and retention

**What leaves the person's phone or computer.**

| Data | Goes to | Why |
|---|---|---|
| Each uploaded document image or PDF | Our backend, then the **model provider** (Anthropic by default, or Google if `LLM_PROVIDER=gemini`) | The model has to see the document to read it. |
| Interview messages, plus the facts collected so far (age, county, yes/no answers about caregiving, pregnancy, disability, substance use treatment, hours, income) | Our backend, then the model provider | The interviewer needs them to choose the next question. |
| Facts sent to `/api/evaluate` and `/api/packet` (including the name typed for the packet) | Our backend only | The rules engine and the PDF builder run on our server. No model sees them. |
| Nothing | DHS, COMPASS or anyone else | CoverageKeeper never submits anything. |

**What our backend keeps: nothing, as far as we can tell from the code.** We read `backend/app/` on Dec 11 2026 to check. There is no database, no file writes, no cache and no analytics. Uploads are read into memory (`await file.read()`), passed to the model, and dropped when the request ends. The packet PDF is built in memory and returned. Two caveats we found:

- FastAPI's upload handling (Starlette) spools uploads larger than 1 MB to a temporary file on the server's disk while the request runs. The file is deleted when the request finishes. A pilot deployment should put temp files on encrypted or memory-backed storage.
- On a failed model call, the server logs a one-line warning with the error message (`extract.py`, `interview.py`). Those messages don't include the document, but a validation error could echo a fact value. For a pilot we'd log error types only.

The frontend keeps everything in page memory: no cookies, no localStorage, no analytics scripts. Closing the tab clears it. Hosting logs (request paths and IP addresses) depend on where we deploy and aren't set up yet.

**What the model providers keep.** Checked Dec 11 2026.

- **Anthropic API (default).** Anthropic's commercial terms say "Anthropic may not train models on Customer Content from Services" ([Commercial Terms](https://www.anthropic.com/legal/commercial-terms), effective Jun 17 2025). Anthropic deletes API inputs and outputs on its backend within 30 days, except when a request is flagged for a Usage Policy violation (inputs and outputs kept up to 2 years), when a zero-data-retention agreement is in place, or when the law requires otherwise ([Anthropic privacy center](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data), updated Jul 1 2026). Anthropic offers a Business Associate Agreement for its HIPAA-ready API configuration through its sales team ([BAA article](https://support.claude.com/en/articles/8114513-business-associate-agreements-baa-for-commercial-customers)).
- **Gemini API, free tier.** Google's terms say that for unpaid services, including the free Gemini API quota, Google uses submitted content and responses "to provide, improve, and develop Google products and services and machine learning technologies," that "human reviewers may read, annotate, and process your API input and output," and: "Do not submit sensitive, confidential, or personal information to the Unpaid Services" ([Gemini API Additional Terms](https://aistudio.google.com/docs/terms), effective Mar 23 2026). **So the free tier is only for our synthetic demo documents. It must never be used with a real person's letters or paystubs.**
- **Gemini API, paid tier.** The same terms say Google doesn't use prompts or responses from paid services to improve its products, and logs them "for a limited period of time" for safety, policy enforcement and legal reasons; no period is stated. Use counts as paid only when the API key belongs to a Cloud project with an active billing account. The terms also require users of the APIs to be 18 or older.

**No training on user data.** We don't train or fine-tune any model on user data. The only model we train is the student SNAP-gap logistic regression in section 5, fit on public Census survey records. On the Anthropic API and on paid Gemini, the providers' terms say they don't either. On free Gemini, Google may, which is why it's demo-only.

**Redaction plan (MVP).** Before a document image goes to the model, the app would let the person black out what the rules don't need: Social Security number, case number, account numbers, a family member's name. The rules need dates, hours, gross pay, enrollment level and caregiving status. We'd also crop to the region the person selects. This isn't built.

**Consent screen plan (MVP).** Before the first upload, one plain-language screen in English and Spanish: what's sent where ("Your photo is sent to Anthropic, an AI company, so it can be read. Anthropic deletes it within 30 days and doesn't use it to train AI."), what we keep (nothing), that answers are optional, and a link to call PHLP instead. The person taps "I understand" to continue. This isn't built.

**What a real pilot would need.**

- **A paid model account, never a free tier,** and ideally a zero-data-retention agreement with the provider.
- **The HIPAA question answered.** If the partner is a covered entity (a health center, for example) and CoverageKeeper handles health information on its behalf, we'd likely be a business associate and need a BAA with the partner, and the partner would need one with the model provider. A legal aid organization or campus office may not be a covered entity at all. We need the partner's counsel to tell us which case we're in.
- **IRB review** through Penn State's Office for Research Protections if we collect data from participants to study or publish (for example, measuring whether users kept coverage). A service pilot with no research use may not need it; we'd ask the IRB rather than decide ourselves.
- **A data agreement with the partner** covering who can see what, retention, deletion and breach notice.
- **Accessibility and language review** of the consent screen itself.

**No auto-submission.** CoverageKeeper never files anything with DHS. The person submits their own packet through COMPASS, by phone or in person. A wrong answer from us can't change anyone's case on its own.

**Information, not legal advice.** Every result says so and tells the person to confirm with DHS or a legal aid office. Each verdict shows the rule and a link to the source, so a navigator can check our reasoning in seconds.

**Human handoff.** "At risk" and "needs info" results show phone numbers for the DHS helpline, the local County Assistance Office and PHLP's helpline, and the MVP lets a user send their packet straight to a navigator.

**Known failure modes and what we do about each:**

| Failure | Mitigation |
|---|---|
| Extraction misreads a number (e.g. gross vs. net pay) | The extracted fields and a confidence bar are shown for every document, and the monthly math is shown as a formula. Per-field confidence and a confirm step before the rules run are in progress (issue #26). |
| The rules change (medical frailty is still undefined in PA) | Rules carry a version and date; the packet prints the version; we review DHS updates weekly through the MVP. |
| An exemption the user doesn't mention | The interviewer walks through every exemption category the engine still marks unknown, not just the ones the user raised. |
| False reassurance ("you're fine") | "Compliant" always comes with the proof needed and the deadline; the tool never says no action is needed. |
| Language and literacy barriers | Text written for about a 6th-grade reading level (not yet scored); Spanish UI and packet in the prototype (not yet reviewed by a native speaker); large tap targets and labeled controls (no screen-reader audit yet). |
| Unequal access (no smartphone, no data plan) | Navigator mode lets a health center or library worker run it for someone. |

**Fairness and bias.** The rules engine treats everyone with the same facts the same way, and anyone can read the rules. The bias risk is in **extraction**: the model may misread handwritten paystubs, photos taken in poor light, cash-income notes, or documents in Spanish more often than clean printed English documents. If it does, the people most likely to lose coverage get the worst service. Mitigations: (1) every extracted field is shown to the user before the rules run (a confirm step is in progress); (2) the interview can establish any fact without a document; (3) the MVP eval set will include handwritten, low-light, gig-platform and Spanish documents, and **we report extraction accuracy separately for each group**, not just overall; (4) the plain-language reading level and Spanish output are tested with real users, not assumed. The test for each risk is listed in the [model card](../product/model-card.md#5-fairness-risks-and-the-test-that-would-catch-each). We also ran our own stability checks on the rules engine: 72 of 72 verdicts stayed the same across 1,512 changes to name, language, county, filenames, fact order and free text, with 0 monotonicity violations ([results](../evaluation/eval-results.md#fairness-and-stability-checks)). These are self-run property checks of our code, not an external audit.

**Misuse.** Someone could enter false facts to get a reassuring answer. CoverageKeeper can't change a case or submit anything; DHS checks its own data, always verifies paid work and requires documentation from 2028. Every packet lists the proof DHS will ask for. The student SNAP-gap model has its own misuse risk: someone could use it to rank or screen students. It runs offline on survey data, CoverageKeeper never calls it on a user, and the model card says it may only guide where outreach goes.

**Broader effects.** We're helping people meet a rule some of us think is a bad policy. We're fine with that. The rule is law now, and the people it hurts most are eligible people who lose coverage over paperwork, which is the specific harm this tool exists to reduce.

---

## 7. Competitive landscape

| Option | What it does | What it misses |
|---|---|---|
| **COMPASS / myCOMPASS PA** (state) | Where Pennsylvanians apply, renew and upload documents. | It takes documents; it doesn't tell you which ones you need or whether you qualify for an exemption. |
| **Fortuna Health** | Works with health plans and health systems to guide their members through Medicaid enrollment and renewal, including which documents the state accepts, and connects members with navigators ([JMIR, Dec 9 2026](https://www.jmir.org/2026/1/e118619)). | Reaches people through their health plan or health system. |
| **State vendor verification tools** (e.g. the CMS-promoted pilots) | Check income against payroll data, on the state side. | Can't verify exemptions or non-work activities ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)). Built for the agency, not the enrollee. |
| **Propel** | Widely used EBT balance app with benefit news; publishes explainers on the Medicaid work rules ([Propel](https://www.propel.app/blog/medicaid-work-requirements-explained/)). | We found no Propel tool that checks an individual's exemptions or builds proof. |
| **Generic screeners** (benefits.gov-style, 211) | Tell you which programs you might qualify for. | Screen for program eligibility, not for this work rule, and don't read documents. |
| **Code for America and state notices** | Plain-language notice templates and implementation guidance for states ([Code for America](https://codeforamerica.org/resources/work-requirements-implementation-toolkit/)). | Helps agencies write better letters; doesn't help one person answer one. |
| **Legal aid and navigators** (PHLP, MidPenn, FQHC staff) | Expert, trusted, free. | Limited staff time. We aim to be their intake tool, not their replacement. |

What's different: CoverageKeeper is free, works from the enrollee's side rather than for one plan or for the agency, and covers SNAP and Medicaid together, with a cited rule behind every answer and a track for students. Unlike COMPASS, the official portal, it tells you which exemption fits and what to say; you still submit through COMPASS yourself. Its verdicts can be audited rule by rule.

---

## 8. Customer-discovery plan

**Evidence so far.** The need is documented in published research and official data: the state's own 310,000 projection for H.R. 1's Medicaid changes, DHS's statement that most losses come from paperwork, about 98,000 Pennsylvanians already off SNAP under the expanded work rules, the 7% response rate on Louisiana's income-verification pilot, GAO's finding that 59% of potentially eligible students don't get SNAP, and our own Census-data estimate that about 50,900 PA college students (±6,000) look SNAP-eligible but aren't in SNAP households (sources in sections 2 and 5).

<!-- TEAM: fill in before submitting, or delete this line. Only list what really happened. -->
**First conversations (Dec 10–11):** [N] conversations with [Penn State students / pantry users / navigators]. What we heard: [1–2 lines]. Outreach sent Dec [date] to [PHLP, Lion's Pantry, ...].

The plan below runs from December through February. Target: 20 conversations before the MVP code freeze.

| Organization | Why them | Ask |
|---|---|---|
| **Pennsylvania Health Law Project (PHLP)** | Statewide Medicaid legal aid; publishes the 310,000 analysis and runs a helpline. | 30-minute call on the questions their helpline gets most; review of our exemption rules; help building the 50-case test set. |
| **Centre County Assistance Office and its community partners** | Where Centre County cases are actually processed. | Which documents get rejected most often, and what a "good" packet looks like to a caseworker. |
| **Penn State Student Affairs and the Lion's Pantry** | Students using the pantry are the students most likely to be on Medicaid or eligible for SNAP. | Permission to run a short survey and a feedback table at the pantry; review of the student enrollment flow. |
| **Penn State Office of Rural Health (PORH)** | Already publishes guidance on the SNAP and Medicaid changes for rural PA. | Introductions to rural health centers and county partners; advice on reaching people with poor connectivity. |
| **MidPenn Legal Services** | Legal aid in 18 central PA counties, with offices in State College (Centre) and Altoona (Blair). | Same as PHLP, with a focus on rural clients and the caregiver and medical-frailty exemptions. |
| **Federally Qualified Health Centers** (via the Pennsylvania Association of Community Health Centers) | Enrollment assisters at FQHCs will field these questions daily. | Pilot the navigator view with one or two centers near State College or Altoona. |

We'll ask every partner the same three questions: what makes people lose coverage today, what would you trust a tool to do, and what would you never let it do.

---

### Gathering user feedback once people use it

- **In the app:** every verdict card gets a "Was this right?" control (yes / no / not sure, plus an optional note). The answer is stored with the rule IDs that fired, never with documents or personal details. A "no" on a rule sends that rule to review.
- **Extraction corrections:** when a user edits a field Claude extracted, we log which field changed and the document type, without the value. That points us at document layouts the model misreads.
- **Pilot sessions:** a navigator sits with a client and notes where they got stuck. We review the notes every two weeks.
- **Turning feedback into changes:** a disputed verdict becomes a new labeled test case, so the eval set grows with real confusion. A misread field becomes a new sample document.

## 9. Roadmap to the MVP (Mar 16 2027) and the pitch (Apr 15 2027)

| When | Milestone |
|---|---|
| Dec 11 2026 | Prototype: four personas, upload → interview → verdict → packet, English and Spanish (Spanish not yet reviewed by a native speaker). |
| Dec 14 – Jan 15 | Customer discovery (above). Rewrite rules against DHS operations memos as they're released. |
| Jan 6 2027 | Prototype results. |
| Jan 15 – Feb 15 | Native-speaker review of the Spanish; SMS reminders; full exemption coverage including medical frailty once PA defines it; 50-case test set with a legal aid reviewer. |
| Feb 15 – Mar 10 | Navigator view; accessibility audit (WCAG 2.1 AA); one supervised pilot session with a partner. |
| **Mar 16 2027** | MVP code and docs for code review, with published accuracy numbers. |
| Mar 17 – 26 | 5-minute video and one-page executive summary. |
| **Apr 15 2027** | Pitch, eleven weeks before PA enforcement starts on July 1. |

### Scaling pathway: navigators

How CoverageKeeper gets bigger without ever submitting anything itself. Each step keeps a human in charge of the submission.

| Level | What CoverageKeeper does | Who submits to DHS |
|---|---|---|
| 0 (prototype) | Verdict, cited rules, proof packet | The person, through COMPASS, the myCOMPASS PA app, mail, fax or their County Assistance Office |
| 1: Guided submit | Tells the person which file goes where in myCOMPASS, and by when | The person |
| 2: Navigator tool (the scaling path) | A legal aid or health center worker sees many clients' facts, verdicts, missing documents and deadlines on one screen, and the packet is ready to send | The navigator, as the client's authorized representative (7 CFR 273.2(n) for SNAP) |

**Why level 2:** navigators at FQHCs and legal aid already do this by hand, one client at a time. A tool that does the prep lets each navigator handle more clients and spend their time on the hard cases. It's also how we'd sell it, to organizations rather than to individuals.

**What we won't do:** CoverageKeeper doesn't log into anyone's COMPASS account or submit for them. That would mean holding the login to someone's benefits account, a wrong upload could cost someone their coverage, and there is no public COMPASS API, so we'd have to drive the website, which breaks whenever the site changes. Automated submission is only worth revisiting with DHS as a partner, for example through an official API.

**Open questions for discovery (§8):** how clients send proof today and where it fails; whether navigators would use a multi-client view; Pennsylvania's authorized-representative process for Medicaid and SNAP.

---

## 10. Success metrics

For the MVP (measured on the test set and in pilot sessions):

- **Verdict accuracy** on the 50-case set, reviewed by legal aid. Target: at least 95% agreement, and zero cases where we say "compliant" or "exempt" when the reviewer says "at risk."
- **Extraction accuracy** per field on the synthetic and redacted document set. Target: at least 95% on dollar amounts and dates.
- **Time to packet:** median under 10 minutes from first upload.
- **Navigator feedback:** at least two partner organizations say they'd use it with clients.

After launch, the number that matters is whether people who used CoverageKeeper kept their coverage through their first renewal after July 1 2027. Measuring that needs a partner and consent, and we'll design it with one.

---

## 11. Costs and keeping it running

Estimates, not measurements; prices checked Dec 11 2026. The packet PDF makes no model calls, so one completed packet costs one session. Full working in the [model card](../product/model-card.md#8-cost-per-completed-packet).

| Item | Cost per completed packet | Basis |
|---|---|---|
| Claude Sonnet 5.5 (default) | **≈ $0.09** (≈ $0.12 if the model uses ~3,000 thinking tokens) | $2 / $10 per million input / output tokens. Assumes 3 document photos (≈3,500 input, ≈600 output tokens each) and a 5-turn interview (≈3,000 input, ≈300 output per turn): ≈25,500 input + ≈3,300 output tokens. |
| Gemini 3.8 Flash, paid tier | **≈ $0.03** now, **≈ $0.06** from Jan 1 2027 | $0.75 / $3.75 per million tokens through Dec 31 2026, then $1.50 / $7.50. Same token assumption; Gemini counts image tokens differently, so this is rougher. |
| Gemini free tier | $0 | Demo with synthetic documents only. Google may use free-tier inputs to improve its products (see section 6). |
| Hosting | $0 to about $50 / month | Small web app and API. Free student tiers for the prototype; Penn State or partner-approved hosting for a pilot. No document database to secure. |
| Rule maintenance | about 2–4 staff hours per DHS update, plus about 1 hour of legal aid review | Change one rule and its test, rerun the 68 regression tests, bump the rules version. |

At 10,000 packets (a large county pilot), model costs come to about $900 on Sonnet 5.5 or about $600 on paid Gemini at 2027 prices. Prompt caching on the fixed instructions would lower both. We haven't logged real token counts yet; that's on the [Not yet measured](../product/model-card.md#10-not-yet-measured) list.

The real ongoing cost is people's time: someone has to update the rules when DHS changes them and keep a legal aid reviewer in the loop. We plan to ask a partner (PHLP, PORH or a health center network) to own rule review, with the team maintaining the code, and to apply for the extra development funding the Alliance offers to teams working with a partner.
