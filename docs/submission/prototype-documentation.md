# CoverageKeeper: prototype documentation

Nittany AI Challenge 2026-27, Prototype Phase. Submitted Dec 11 2026.

> **Format note for the team.** The [Phase 2 page](https://nittanyai.psu.edu/programs/challenge/challenge-phases/phase-2-prototype-design-and-presentation) asks for five pieces of supporting information: **Team information, Problem/Opportunity Statement, MVP Use Case, Data availability, Technology.** Sections 1–5 below use those exact names, in that order, so the portal fields can be filled by copy and paste. Sections 6 onward are extra material aimed at the [judging rubric](https://nittanyai.psu.edu/assets/uploads/documents/NAIC_New_Judge_Sheet_Prototype.v2.pdf) (Innovation and Technical Merit, Impact and Relevance, User Experience and Accessibility, Ethical Considerations, Feasibility and Implementation; 10 points each). No template or page limit is given. Delete this note before submitting.

---

## 1. Team information

**Project title:** CoverageKeeper

| Name | Role | Email | Campus | College |
|---|---|---|---|---|
| Dev Singh | [role] | [email]@psu.edu | [campus] | [college] |
| Rishit [last name] | [role] | [email]@psu.edu | [campus] | [college] |
| Deekshith [last name] | [role] | [email]@psu.edu | [campus] | [college] |
| Devaj [last name] | [role] | [email]@psu.edu | [campus] | [college] |

**Primary point of contact:** [name], [email]@psu.edu, [phone]

**Faculty/staff adviser (optional):** [name or "none"]

**Repository:** https://github.com/DevSingh05/nittany-ai-project

---

## 2. Problem/Opportunity Statement

### The problem

On January 1 2027, adults aged 19 to 64 who get Pennsylvania Medicaid through the expansion have to show 80 hours a month of work, volunteering, job training or school, or $580 a month in income, unless they qualify for an exemption ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). They also move from yearly to six-month renewals. Pennsylvania DHS puts the group at about 700,000 people ([WFMZ, Dec 7 2026](https://www.wfmz.com/news/area/pennsylvania/pa-nj-opt-in-to-six-month-hold-harmless-period-as-medicaid-work-rules-take/article_c3baea7d-955a-40fb-981c-a9b0ff3162c3.html)), and the state expects about 310,000 Pennsylvanians to lose Medicaid from these changes, including some who are still eligible ([WPSU, Aug 2026](https://radio.wpsu.org/2026-08-10/with-monumental-medicaid-changes-looming-pennsylvania-braces-for-healthcare-coverage-losses); [PHLP](https://www.phlp.org/en/news/historic-medicaid-cuts-coming-to-pennsylvania-310-000-could-lose-coverage)).

Most of those people won't lose coverage because they fail the test. They'll lose it because they can't prove they pass. DHS Deputy Secretary Hoa Pham told WPSU that people lose benefits "more often than not for failure to work through the administrative processes" rather than for failing the work rule itself.

SNAP already shows how this goes. H.R. 1 widened SNAP work rules to adults up to age 64, to parents whose youngest child is 14 or older, and to veterans, people experiencing homelessness and former foster youth, starting in Pennsylvania on Nov 1 2025 ([Penn State Office of Rural Health](https://www.porh.psu.edu/help-available-in-pennsylvania-for-navigating-the-snap-changes/)). By July 2026, DHS estimated that roughly 98,000 Pennsylvanians no longer received SNAP because of those requirements ([Pennsylvania Capital-Star via PhillyVoice, Jul 12 2026](https://www.phillyvoice.com/year-later-one-big-beautiful-bill-act-pennsylvanians-snap/)).

### Who has it

- **Medicaid expansion adults**, especially people with irregular work: gig drivers, seasonal workers, people paid in cash, and people who care for a family member and don't know that caregiving can be an exemption.
- **SNAP adults** under the expanded work rules, many of whom are the same people.
- **Penn State students.** Half-time enrollment meets the Medicaid requirement in full, but only if the student reports it and DHS can see it ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). Students also miss food help they could get: GAO found that 59% of college students who were potentially eligible for SNAP did not report receiving it ([GAO-24-107074](https://www.gao.gov/products/gao-24-107074), 2020 data).
- **Navigators** (legal aid, health center enrollment staff, campus basic-needs staff), who will see far more people than they can sit down with one by one.

### Why now

| Date | What happens | Source |
|---|---|---|
| Jul 4 2025 | H.R. 1 signed. | |
| Nov 1 2025 | Expanded SNAP work rules start in PA. | [PORH](https://www.porh.psu.edu/help-available-in-pennsylvania-for-navigating-the-snap-changes/) |
| Jun 1 2026 | CMS interim final rule on Medicaid community engagement. | [CMS](https://cms.gov/newsroom/fact-sheets/medicaid-community-engagement-requirement-certain-individuals-interim-final-rule-comment-period-cms) |
| Dec 1 2026 | PA opts into the federal six-month "hold harmless" period. | [RCPA](https://www.paproviders.org/pa-dhs-opts-in-to-cms-hold-harmless-period-for-medicaid-work-requirement-implementation) |
| **Jan 1 2027** | Work requirement, six-month renewals and one-month retroactive coverage start. DHS begins screening applications and renewals. | [PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) |
| Jan 1 – Jun 30 2027 | Hold harmless: nobody is denied or disenrolled *solely* for not meeting the work requirement. Other paperwork failures can still end coverage. | [PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) |
| **Jul 1 2027** | Full enforcement. People who don't meet the requirement or show an exemption can be denied or lose coverage. | [PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) |

The hold-harmless window is the opportunity. For six months, people get screened and get letters but can't lose coverage over the work rule, so it's a practice round. Our April 15 pitch lands eleven weeks before enforcement.

### The gap

States and CMS are spending on verification tools, but those tools check what's easy to check. KFF Health News reported in October 2025 that pilots in Louisiana and Arizona "can verify only income," and that neither could confirm other qualifying activities "or any of the numerous exemptions" ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)). In Louisiana, about 13,000 enrollees got a text with a link to confirm their income, and 894 completed it, just under 7%.

Exemptions are where eligible people fall through. PA's list runs to ten categories: caregiving for a child under 14 or a person with a disability, medical frailty, substance use treatment, pregnancy and postpartum, recent incarceration, former foster youth under 26, tribal membership, a 100% VA disability rating, and people already meeting TANF or SNAP work rules ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). DHS says it will first check the data it already has; if that isn't enough, it sends a letter and the person has 30 days to respond with documents. A data match won't know that James spends his days caring for his mother. Someone has to ask him, and then help him prove it inside 30 days.

### Our method

CoverageKeeper does the asking. You photograph your DHS letter, paystubs, school enrollment letter or doctor's note. Claude reads them, asks short follow-up questions to find exemptions you didn't know you had, and hands the facts to a rules engine written in plain Python, where every rule cites a DHS or federal source. You get one of four answers (exempt, compliant, at risk, or "we need one more thing") and a PDF proof packet: the verdict, the rule behind it, the documents that prove it, the deadline, and how to submit through COMPASS, by phone or at the County Assistance Office.

---

## 3. MVP Use Case

These are the three demo personas. They're composites built from the rules, not real people.

**Maria, 34, Altoona. DoorDash and house cleaning.** She works about 62 hours a month, so on hours alone she fails. She uploads three paystubs and a screenshot of her DoorDash earnings. Claude extracts the pay periods and totals; the rules engine finds $1,150 a month against the $580 income test and returns **Compliant**, citing the income rule. Her packet lists the paystubs as evidence and reminds her that her first renewal after January will check this, and that renewals then come every six months.

**James, 51, Lock Haven. Full-time caregiver for his mother, who has dementia.** No paid work. He uploads his DHS notice. The interview asks who lives with him and whether he looks after anyone; his answer triggers the caregiver-of-a-person-with-a-disability exemption. Result: **Exempt**, pending proof. CoverageKeeper drafts a short letter he can take to his mother's doctor asking for a statement of her condition and care needs, and puts the 30-day response window on his checklist.

**Priya, 22, Penn State Altoona.** Half-time enrollment and a 10-hour-a-month campus job. Ten hours fails the hours test, but half-time school meets the requirement in full. Result: **Compliant through school enrollment**, flagged because she still has to report it. The packet tells her how to get an enrollment verification letter from the Registrar and upload it to COMPASS. A second card checks her against SNAP's student rules and points her to the Lion's Pantry and campus basic-needs staff if she might qualify.

**What the MVP adds by March 16:** a Spanish interface and packets (the API already carries a language field), SMS reminders before each renewal, a navigator view where a legal aid or health center worker sees a client's facts, verdict and missing documents on one screen, and a 50-case test set reviewed by a legal aid partner.

**Benefit:** someone at risk spends ten minutes with their phone instead of waiting for a caseworker, and arrives at the County Assistance Office or COMPASS with the right documents already in order. Navigators spend their time on the hard cases.

---

## 4. Data availability

**Used in the prototype**

- **Rules:** PA DHS's [Medicaid changes page](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes) and [Medicaid toolkit](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-toolkit), the [CMS interim final rule](https://www.federalregister.gov/documents/2026/06/03/2026-11094/medicaid-program-community-engagement-requirement-for-certain-individuals) (June 2026), PA DHS's SNAP work-requirement pages, and USDA SNAP student eligibility rules. We hand-encode these into rules with a version number and a source link on every rule.
- **Documents:** synthetic DHS notices, paystubs, an enrollment letter and a doctor's note made for the three personas. No real person's documents were used.
- **No personal data is stored.** Uploads are processed in memory and discarded after extraction.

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
- **Claude (Anthropic API):** two jobs only. (1) Vision extraction turns a photo of a document into structured fields plus a confidence score. (2) The interviewer looks at which facts the rules engine still needs and asks for them in plain language, one question at a time.
- **Rules engine:** deterministic Python with no LLM in it. Each rule has an ID (e.g. `MA-EX-CAREGIVER`), a met/not met/unknown result, an explanation, a citation URL and the evidence that would prove it. Unit tests cover the three personas.
- **Measured accuracy (Dec 10):** the rules engine returns the expected result on **51 of 51 labeled policy scenarios** covering every Medicaid and SNAP exemption, both ways to comply, the boundaries ($579 vs. $580, 79 vs. 80 hours, ages 18/19/64/65) and the "needs more information" cases. All 27 rules fire at least once ([eval-results.md](eval-results.md); `backend/evals/`). Our team wrote both the rules and the labels, so this shows the code matches our reading of the policy. A legal aid partner will check that reading on the 50-case MVP set. Extraction accuracy on the sample documents is measured with the same harness (see eval-results.md).
- **Packet:** server-generated PDF.
- **Demo mode:** every Claude endpoint has a `DEMO_MODE` path that returns canned output, so the demo runs without a network connection.

**Planned for the MVP:** SMS reminders (Twilio or similar), Spanish output, a navigator dashboard with role-based access, an evaluation harness that scores extraction and verdicts against the 50-case set, and hosting on Penn State-approved infrastructure if a campus partner signs on.

### Why the LLM never decides eligibility

Claude is good at reading a crumpled paystub and at asking a nervous person the right question. It is not a reliable judge of whether 62 hours plus $1,150 meets a federal rule, and when it's wrong it sounds just as confident as when it's right. So we split the work. Claude turns messy input into facts, the rules engine turns facts into a verdict, and a human can read the rule and its source. If DHS changes a threshold, we change one line and its test, not a prompt. When the engine doesn't have a fact, it says `needs_info` rather than guessing; it never fills a gap with an assumption.

---

## 6. Responsible AI, privacy and ethics

**Minimal retention.** Documents are processed in memory and thrown away once fields are extracted. The prototype has no accounts and no database. For the MVP, anything we keep (facts, verdicts) stays on the user's device or, for navigator use, in a partner-controlled store with consent. We won't sell or share data, and we won't use it to train models.

**No auto-submission.** CoverageKeeper never files anything with DHS. The person submits their own packet through COMPASS, by phone or in person. A wrong answer from us can't change anyone's case on its own.

**Information, not legal advice.** Every result says so and tells the person to confirm with DHS or a legal aid office. Each verdict shows the rule and a link to the source, so a navigator can check our reasoning in seconds.

**Human handoff.** "At risk" and "needs info" results show phone numbers for the DHS helpline, the local County Assistance Office and PHLP's helpline, and the MVP lets a user send their packet straight to a navigator.

**Known failure modes and what we do about each:**

| Failure | Mitigation |
|---|---|
| Extraction misreads a number (e.g. gross vs. net pay) | Extracted fields are shown to the user to confirm before the rules run; low-confidence fields are flagged. |
| The rules change (medical frailty is still undefined in PA) | Rules carry a version and date; the packet prints the version; we review DHS updates weekly through the MVP. |
| An exemption the user doesn't mention | The interviewer walks through every exemption category the engine still marks unknown, not just the ones the user raised. |
| False reassurance ("you're fine") | "Compliant" always comes with the proof needed and the deadline; the tool never says no action is needed. |
| Language and literacy barriers | Plain-language output at about a 6th-grade reading level; Spanish in the MVP; screen-reader-friendly HTML and large tap targets. |
| Unequal access (no smartphone, no data plan) | Navigator mode lets a health center or library worker run it for someone. |

**Fairness and bias.** The rules engine treats everyone with the same facts the same way, and anyone can read the rules. The bias risk is in **extraction**: Claude may misread handwritten paystubs, photos taken in poor light, cash-income notes, or documents in Spanish more often than clean printed English documents. If it does, the people most likely to lose coverage get the worst service. Mitigations: (1) every extracted field is shown to the user to confirm before the rules run; (2) the interview can establish any fact without a document; (3) the MVP eval set will include handwritten, low-light, gig-platform and Spanish documents, and **we report extraction accuracy separately for each group**, not just overall; (4) the plain-language reading level and Spanish output are tested with real users, not assumed.

**Misuse.** Someone could enter false facts to get a reassuring answer. CoverageKeeper can't change a case, and DHS still verifies everything, so the harm is limited to the person misleading themselves. Every packet lists the proof DHS will ask for.

**Broader effects.** We're helping people meet a rule some of us think is a bad policy. We're fine with that. The rule is law now, and the people it hurts most are eligible people who lose coverage over paperwork, which is the specific harm this tool exists to reduce.

---

## 7. Competitive landscape

| Option | What it does | What it misses |
|---|---|---|
| **COMPASS / myCOMPASS PA** (state) | Where Pennsylvanians apply, renew and upload documents. | It takes documents; it doesn't tell you which ones you need or whether you qualify for an exemption. |
| **State vendor verification tools** (e.g. the CMS-promoted pilots) | Check income against payroll data, on the state side. | Can't verify exemptions or non-work activities ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)). Built for the agency, not the enrollee. |
| **Propel** | Widely used EBT balance app with benefit news; publishes explainers on the Medicaid work rules ([Propel](https://www.propel.app/blog/medicaid-work-requirements-explained/)). | We found no Propel tool that checks an individual's exemptions or builds proof. |
| **Generic screeners** (benefits.gov-style, 211) | Tell you which programs you might qualify for. | Screen for program eligibility, not for this work rule, and don't read documents. |
| **Code for America and state notices** | Plain-language notice templates and implementation guidance for states ([Code for America](https://codeforamerica.org/resources/work-requirements-implementation-toolkit/)). | Helps agencies write better letters; doesn't help one person answer one. |
| **Legal aid and navigators** (PHLP, MidPenn, FQHC staff) | Expert, trusted, free. | Limited staff time. We aim to be their intake tool, not their replacement. |

What's different: CoverageKeeper works from the enrollee's side, focuses on exemptions and proof, and its verdicts can be audited rule by rule.

---

## 8. Customer-discovery plan

**Evidence so far.** The need is documented in published research and official data: the state's own 310,000 projection, DHS's statement that most losses come from paperwork, about 98,000 Pennsylvanians already off SNAP under the expanded work rules, the 7% response rate on Louisiana's income-verification pilot, and GAO's finding that 59% of potentially eligible students don't get SNAP (sources in section 2).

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
| Dec 11 2026 | Prototype: three personas, upload → interview → verdict → packet, English. |
| Dec 14 – Jan 15 | Customer discovery (above). Rewrite rules against DHS operations memos as they're released. |
| Jan 6 2027 | Prototype results. |
| Jan 15 – Feb 15 | Spanish; SMS reminders; full exemption coverage including medical frailty once PA defines it; 50-case test set with a legal aid reviewer. |
| Feb 15 – Mar 10 | Navigator view; accessibility audit (WCAG 2.1 AA); one supervised pilot session with a partner. |
| **Mar 16 2027** | MVP code and docs for code review, with published accuracy numbers. |
| Mar 17 – 26 | 5-minute video and one-page executive summary. |
| **Apr 15 2027** | Pitch, eleven weeks before PA enforcement starts on July 1. |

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

| Item | Estimate | Basis |
|---|---|---|
| Claude per session | **about $0.10** | Claude Sonnet 5.5 at $2 per million input tokens and $10 per million output. Assumes 3 document photos (about 3,500 input tokens each with instructions, about 600 output) and a 5-turn interview (about 3,000 input and 300 output per turn). That's ≈26k input + ≈3.5k output ≈ $0.09. This is an estimate; the extraction eval logs real token counts. |
| 10,000 sessions (a large county pilot) | about $1,000 in API costs | The same estimate scaled up. Prompt caching on the fixed instructions lowers it. |
| Hosting | $0 to about $50/month | Small web app and API. Free student tiers for the prototype; Penn State or partner-approved hosting for a pilot. No database of documents to secure. |
| Rule maintenance | about 2–4 staff hours per DHS update, plus 1 hour of legal aid review | Change one rule and its test, rerun the 51-scenario eval, bump the rules version. |

The real ongoing cost is people's time: someone has to update the rules when DHS changes them and keep a legal aid reviewer in the loop. We plan to ask a partner (PHLP, PORH or a health center network) to own rule review, with the team maintaining the code, and to apply for the extra development funding the Alliance offers to teams working with a partner.
