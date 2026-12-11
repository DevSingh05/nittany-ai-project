# CoverageKeeper

A free, bilingual tool that helps Pennsylvanians show they meet the new Medicaid and SNAP work rules, and builds the proof packet they bring to DHS.

![Status: prototype](https://img.shields.io/badge/status-prototype-orange) ![Not legal advice](https://img.shields.io/badge/not-legal%20advice-red) ![Demo data only](https://img.shields.io/badge/data-synthetic%20demo%20only-blue)

Our entry for the 2026-27 [Nittany AI Challenge](https://nittanyai.psu.edu/programs/challenge). This is a student prototype. It is not legal advice, it is not a government website, and it is not part of PA DHS.

## Screenshots

All screenshots come from the running app in `DEMO_MODE=true` with fictional people and synthetic documents.

| | |
|---|---|
| ![Landing page with the four demo personas](docs/images/01-landing.png) | ![Interview screen where Maria answers short questions next to a panel of what the app knows so far](docs/images/02-interview.png) |
| Landing page and demo personas | Plain-language interview, with numbers checked against her documents |
| ![Maria's result: Medicaid, meets the rule through income](docs/images/03-results-maria.png) | ![James's result: Medicaid, exempt as a caregiver](docs/images/04-results-james.png) |
| Maria: compliant on income | James: exempt as a caregiver |
| ![Priya's result: compliant through half-time school enrollment](docs/images/05-results-priya.png) | ![Jordan's result: Medicaid compliant and SNAP exempt through work-study](docs/images/06-results-jordan.png) |
| Priya: compliant through enrollment | Jordan: SNAP exempt through work-study |
| ![Expanded result card showing the rule that decided the verdict, its explanation, proof to keep and a link to the source](docs/images/07-rule-citations.png) | ![First page of the generated PDF proof packet with the verdict and the rule by rule list](docs/images/10-proof-packet-pdf.png) |
| Every verdict shows the rule that decided it and a link to its source | First page of the PDF proof packet |
| ![Results screen in Spanish](docs/images/08-results-spanish.png) | ![Results screen on a phone-width viewport](docs/images/09-mobile-results.png) |
| Spanish view (not yet reviewed by a native speaker) | Phone width |

## The problem and who it is for

Starting Jan 1 2027, Pennsylvania Medicaid expansion adults aged 19 to 64 must show 80 hours a month of work or school, or $580 a month in income, or qualify for an exemption. If DHS can't confirm it from its own records, they get a letter and 30 days to respond. In 2027 most answers can be self-attested, but paid work must always be verified (a pay stub, for example). In 2028 self-attestation ends and documents are required for everything ([PA DHS FAQ](https://www.pa.gov/agencies/dhs/resources/medicaid/faq-medicaid-changes)). Enforcement starts July 1 2027.

The state expects **about 310,000 Pennsylvanians to lose Medicaid** under H.R. 1's Medicaid changes as a whole, including some who are still eligible ([WPSU, Aug 10 2026](https://radio.wpsu.org/2026-08-10/with-monumental-medicaid-changes-looming-pennsylvania-braces-for-healthcare-coverage-losses)). That figure is not an estimate for the work requirement alone. Sources for every number are in [docs/product/facts.md](docs/product/facts.md).

CoverageKeeper is for three kinds of readers:

- **Pennsylvanians on Medicaid expansion or SNAP** who now have to show they work, study, volunteer or qualify for an exemption: gig workers, family caregivers, students.
- **Legal aid, health center and campus staff** who help them. Every verdict can be checked rule by rule.
- **Engineers and judges** who want to see where the AI stops and the rules start. See the next sections.

## What it does

1. **Upload.** Photograph a DHS letter, pay stubs, a school enrollment letter or a doctor's note. An AI model reads them into structured fields, and the person confirms or fixes each one.
2. **Interview.** A few plain-language questions find exemptions the person might not know they have. Numbers in the questions are checked against the person's own documents and facts.
3. **Verdict.** For each program the rules engine returns one of four answers: **exempt, compliant, at risk, or needs info** (missing one fact).
4. **Proof packet.** A PDF in English or Spanish with the verdict, each rule with its source, the documents that back it up (pay stubs to send now, the rest to keep for 2028), the deadline and where to send it.

It also catches SNAP denials that may be wrong, such as a student denied despite a work-study exemption, and gives the fair-hearing deadline. It never submits anything for the person.

## How decisions are made

**Rules decide. AI only reads documents and asks questions.** A deterministic rules engine in plain Python (`backend/app/rules/`) makes every eligibility call. Each of its 37 rules has an ID, a result, an explanation and a link to the CFR, U.S. Code or PA DHS page it comes from. The same facts always give the same answer.

```mermaid
flowchart LR
    U["Person in browser"] --> FE["Next.js web app"]
    FE -->|"photos and answers"| API["FastAPI backend"]
    API --> EX["Document extraction (AI reads)"]
    API --> IV["Interviewer (AI asks)"]
    EX --> LLM["llm.py, the only place that calls the model"]
    IV --> LLM
    LLM --> M["Claude or Gemini"]
    EX -->|"structured facts"| F["Facts"]
    IV -->|"structured facts"| F
    F --> R["Rules engine, plain Python, no AI"]
    R -->|"verdict and cited rules"| API
    R --> G["Provenance guard"]
    G -.->|"checks numbers in AI text"| IV
    API --> P["PDF proof packet builder"]
    API --> FE
```

One request, from upload to verdict to packet:

```mermaid
sequenceDiagram
    actor Person
    participant Web as Web app
    participant API as FastAPI
    participant AI as AI model
    participant Rules as Rules engine
    Person->>Web: Upload letter or pay stub
    Web->>API: POST /api/documents/extract
    API->>AI: Read the image into fields
    AI-->>API: Structured fields
    API-->>Web: Fields to confirm
    Person->>Web: Confirm or fix each field
    Web->>API: POST /api/interview
    API->>AI: Draft the next question
    AI-->>API: Draft text
    API->>API: Guard checks every number in the draft
    API-->>Web: Question
    Person->>Web: Answer
    Web->>API: POST /api/evaluate with all facts
    API->>Rules: Evaluate every rule
    Rules-->>API: Verdict plus cited rules
    API-->>Web: Verdict, deadline, proof list
    Person->>Web: Download packet
    Web->>API: POST /api/packet
    API-->>Web: PDF in English or Spanish
```

How one rule is evaluated:

```mermaid
flowchart TD
    A["Rule gets the current facts"] --> B{"Are the facts it needs known?"}
    B -->|"No"| C["Result is unknown"]
    B -->|"Yes"| D{"Does the rule fire?"}
    D -->|"No"| E["Result is not met"]
    D -->|"Yes"| F["Result is met"]
    C --> H["Attach rule ID, explanation, proof list and source link"]
    E --> H
    F --> H
    H --> I{"Combine all rules for the program"}
    I -->|"An exemption rule met"| J["Verdict: exempt"]
    I -->|"A compliance rule met"| K["Verdict: compliant"]
    I -->|"Nothing met and nothing unknown"| L["Verdict: at risk"]
    I -->|"Nothing met and an unknown could still decide"| M["Verdict: needs info"]
```

Exemptions are checked first, then ways of complying, then unknowns. For SNAP, a college student gate rule can then lower an exempt or compliant verdict to needs info or at risk.

The engine passes **68/68 regression tests against our reading of the rules** ([eval-results.md](docs/evaluation/eval-results.md)). This is self-graded. Our team wrote both the rules and those tests, so it checks the code against our reading of the policy, not the reading itself.

A **blind check** agreed on **28 of 30** cases. A separate reader wrote them from the policy sources without seeing our rules, and we publish the two disagreements ([blind-eval.md](docs/evaluation/blind-eval.md)). Fairness and stability checks found 0 verdict changes across 1,512 perturbations ([eval-results.md](docs/evaluation/eval-results.md)).

## Demo personas

These are fictional people with synthetic documents (sample files are in `frontend/public/demo-docs/`).

- **Maria, 34, Altoona.** Gig worker with about 62 hours a month. Fails on hours, but about $1,150 a month passes the $580 income test. She uploads two pay stubs because paid work must always be verified. Result: **compliant** on income.
- **James, 51, Lock Haven.** Full-time caregiver for his mother, who has dementia. The interview surfaces the caregiver exemption. Result: **exempt**, with a draft letter to get his mother's doctor to document her condition for 2028.
- **Priya, 22, Penn State Altoona.** Half-time student with a 10-hour-a-month campus job. Ten hours fails the hours test, but half-time school meets the requirement. Result: **compliant through enrollment**.
- **Jordan, 20, Penn State Altoona.** Denied SNAP with the line "College students are not eligible for SNAP." Has a $2,500 Federal Work-Study award and works 8 hours a week. SNAP result: **exempt** through work-study, so the packet says the denial may be wrong, with a fair-hearing deadline of Mar 1 2027. Medicaid result: **compliant** through half-time school.

## Student track and the Pennsylvania gap model

Students are a current case, not a 2028 one, because SNAP's student rules, denials and fair hearings apply today. The rules engine checks each PA college-student SNAP exemption as its own cited rule, including work-study at any hours, 20 hours a week of paid work, a child under 6, a DHS-approved program and the PA meal-plan rule. Jordan's persona exercises this path.

Separately, we ran an outreach-targeting analysis on public Census data (ACS 2023 1-year PUMS). About 66,500 Pennsylvania college students look SNAP-eligible under the student rules, and about 76% of them live in households that did not receive SNAP. This is a proxy, not a count of eligible students, and ACS under-reports SNAP. A small logistic regression on the same data reaches a holdout AUC of 0.76 against a 0.50 baseline. It is for choosing where to do outreach, never for judging individuals. Details and caveats are in [docs/evaluation/student-snap-gap.md](docs/evaluation/student-snap-gap.md).

## Evaluation

Read from [docs/evaluation/eval-results.md](docs/evaluation/eval-results.md), regenerated Dec 11 2026.

| What | Result | Caveat |
|---|---|---|
| Rules engine scenarios | **68 of 68** correct, rules version `2026-12-11` | Regression tests against our reading of the rules. Self-graded. Our team wrote the rules and the expected answers from the same reading of the policy. |
| Rule coverage | **37 of 37** rules fired at least once | Shows every rule is exercised, not that each is correct. |
| Extraction accuracy | **23 of 24 fields, 9 of 9 document types** (Claude Sonnet 5.5, live) | Measured on our 9 clean synthetic sample documents, which is the easy case. The one miss is a label of ours that is not on the page. Real letters and phone photos are not measured. |
| Legal review of the rules | **Not done** | A 50-case set reviewed by a legal aid partner is planned for the MVP. |
| Provenance guard audit | Scripted runs only | Run in demo mode with no model, so it shows the pipeline is stable, not model behavior. See [guard-audit.md](docs/evaluation/guard-audit.md). |

## Limitations

- Extraction accuracy hasn't been measured, not even on our own sample documents.
- No real user and no real DHS letter has gone through it.
- The Spanish has not been reviewed by a native speaker.
- We have no partner yet. Outreach is planned, and no one has agreed to anything.
- The 68/68 result is self-graded, as described above.
- Live AI extraction and the live interviewer are built but barely exercised. Without an API key the app runs on canned demo output.
- It never submits anything to DHS. The person submits their own packet through COMPASS, by phone or in person.

The full list, failure modes, fairness tests and privacy details are in the [model card](docs/product/model-card.md).

**How it differs from other tools.** PA's official portal, COMPASS, takes documents but doesn't tell you which ones you need or whether you qualify for an exemption. Fortuna Health works with health plans and health systems to guide their members through Medicaid enrollment and renewal ([JMIR, Dec 9 2026](https://www.jmir.org/2026/1/e118619)), so it reaches people through their plan. CoverageKeeper is free, works from the enrollee's side, covers SNAP and Medicaid together, and puts a cited rule behind every answer. You still submit through COMPASS yourself. More in [prototype documentation](docs/submission/prototype-documentation.md).

## Tech stack

| Part | Tech | Folder |
|---|---|---|
| Web app | Next.js (App Router), TypeScript, Tailwind | `frontend/` |
| API | FastAPI, Python 3.12 or newer, managed with `uv` | `backend/` |
| AI | Claude API, or Gemini via `LLM_PROVIDER` (`claude-sonnet-5-5` by default) | `backend/app/ai/llm.py` |
| Rules engine | Plain Python, no AI | `backend/app/rules/` |
| Proof packet | fpdf2, English and Spanish | `backend/app/services/packet.py` |
| Evals | Rules scenarios, extraction harness, guard audit | `backend/evals/` |
| Notebooks and models | Python | `ml/` |
| Datasets | Ignored by git, sources logged | `data/` |

## Quick start

The project defaults are `uv` for the backend and `pnpm` for the frontend. The Makefile uses them:

```bash
cp .env.example .env        # add ANTHROPIC_API_KEY or a free GEMINI_API_KEY, or set DEMO_MODE=true
make setup                  # uv sync and pnpm install
make dev                    # API on :8000, web on :3000
make test                   # backend tests
```

If `uv` and `pnpm` are not installed, plain `pip` and `npm` work. These commands were run and pass on Windows with Python 3.12 and Node 24 (on macOS or Linux, activate with `source .venv/bin/activate`):

```bash
# Backend (from the repo root)
python -m venv .venv
.venv\Scripts\activate
pip install "fastapi>=0.115" "uvicorn[standard]>=0.32" "anthropic>=0.75" "pydantic-settings>=2.6" "httpx>=0.28" "python-multipart>=0.0.34" "fpdf2>=2.9.0" "pillow>=13.0.0" "pytest>=8" "ruff>=0.8"
cd backend
python -m pytest -q                                   # 252 passed
DEMO_MODE=true python -m uvicorn app.main:app --port 8000
```

On Windows PowerShell set the variable first with `$env:DEMO_MODE = "true"`. Note that `pip install -e backend` does not work, because the backend has no installable package layout. Install the dependencies listed above instead.

```bash
# Frontend, in a second terminal
cd frontend
npm install
npm run dev                                           # http://localhost:3000
```

With `DEMO_MODE=true` every endpoint works offline with the demo personas and sample documents, so no API key is needed. The backend allows the web origin `http://localhost:3000` by default, so run the web app on port 3000. To use a different API port, start the web app with `NEXT_PUBLIC_API_URL=http://localhost:8040` and start the API with `--port 8040`.

**Use the free Gemini tier only with the synthetic sample documents.** Google's terms say free-tier inputs may be used to improve Google products and read by human reviewers. Real people's documents need the Anthropic API or a paid Gemini project. Details in the [model card](docs/product/model-card.md#7-misuse-plan).

Live extraction and interview behavior needs an API key and was not exercised in the demo mode run above. `make test` and `make lint` must pass before a PR merges.

## Repo layout

```
.
├── AGENTS.md                  team coordination rules
├── Makefile                   setup, dev, test, lint
├── backend/
│   ├── app/
│   │   ├── api/               HTTP endpoints
│   │   ├── ai/                everything that talks to a model
│   │   │   ├── llm.py         the only model client (Claude or Gemini)
│   │   │   ├── extract.py     document reading
│   │   │   ├── interview.py   follow-up questions
│   │   │   └── guard.py       checks every number the model writes
│   │   ├── rules/             everything that decides: cited Medicaid and SNAP rules
│   │   ├── services/          proof packet PDF, "what to tell DHS" script, insights
│   │   ├── demo/              demo personas
│   │   └── schemas.py         the API contract
│   ├── evals/                 regression, blind, fairness, guard and extraction evals
│   ├── scripts/               sample document generator
│   └── tests/
├── frontend/
│   ├── app/                   Next.js app router
│   ├── components/
│   │   ├── CoverageApp.tsx    the three-step flow
│   │   ├── landing/           landing page and PA insights panel
│   │   ├── steps/             upload, interview, results
│   │   ├── results/           script card, calendar and read-aloud
│   │   └── shared/            buttons, chips, facts panel
│   ├── lib/                   API client, EN/ES strings, types
│   └── public/demo-docs/      synthetic sample documents
├── ml/                        student SNAP-gap analysis
├── data/                      dataset notes (raw data is git-ignored)
└── docs/
    ├── product/               build plan, architecture, model card, facts
    ├── evaluation/            eval results, blind eval, guard audit, SNAP-gap method
    ├── submission/            prototype documentation, video script, one-pager
    ├── research/              challenge notes and idea research
    └── images/                README screenshots
```

## How we work

We coordinate through GitHub Issues, humans and AI agents alike. Read **[AGENTS.md](AGENTS.md)** first. In short: claim an issue, work on a branch, open a PR that says `Closes #n`, and post updates on the pinned Message Board issue. Keep `main` working.

## Docs

- [docs/product/model-card.md](docs/product/model-card.md): what the AI does and doesn't do, limits, fairness, misuse, cost, what's real vs. demo
- [docs/product/facts.md](docs/product/facts.md): every public number with its source and date
- [docs/submission/prototype-documentation.md](docs/submission/prototype-documentation.md): full prototype documentation
- [docs/evaluation/eval-results.md](docs/evaluation/eval-results.md): the 68 rules scenarios and the extraction status
- [docs/evaluation/guard-audit.md](docs/evaluation/guard-audit.md): provenance guard audit
- [docs/submission/one-pager.md](docs/submission/one-pager.md): one-page summary
- [docs/submission/video-script.md](docs/submission/video-script.md): demo video script
- [docs/evaluation/student-snap-gap.md](docs/evaluation/student-snap-gap.md): student SNAP gap analysis and model
- [docs/product/build-plan.md](docs/product/build-plan.md): product and build plan
- [docs/product/architecture.md](docs/product/architecture.md): how the pieces fit
- [docs/research/challenge.md](docs/research/challenge.md): rules, timeline, prizes
- [docs/research/ideas.md](docs/research/ideas.md): idea research and shortlist
- [docs/submission/checklist.md](docs/submission/checklist.md): what the prototype submission needs
