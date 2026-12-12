<p align="center">
  <img src="frontend/public/brand/logo-512.png" alt="CoverageKeeper logo" width="96" />
</p>

<h1 align="center">CoverageKeeper</h1>

<p align="center">
  Keep your Medicaid and SNAP. Know where you stand under the new work rules, what to tell DHS, and by when.
</p>

<p align="center">
  <a href="https://coveragekeeper.vercel.app"><b>Try the live demo</b></a>
  ·
  <a href="docs/submission/prototype-documentation.md">Prototype write-up</a>
  ·
  <a href="docs/evaluation/eval-results.md">Evaluation results</a>
  ·
  <a href="docs/product/model-card.md">Model card</a>
</p>

<p align="center">
  <a href="https://github.com/DevSingh05/nittany-ai-project/actions/workflows/ci.yml"><img src="https://github.com/DevSingh05/nittany-ai-project/actions/workflows/ci.yml/badge.svg" alt="CI status" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license" /></a>
  <img src="https://img.shields.io/badge/status-prototype-orange" alt="Status: prototype" />
  <img src="https://img.shields.io/badge/not-legal%20advice-red" alt="Not legal advice" />
</p>

---

Our entry for the 2026-27 [Nittany AI Challenge](https://nittanyai.psu.edu/programs/challenge) at Penn State. CoverageKeeper is a student prototype. It is not legal advice, it is not a government website, and it is not part of PA DHS.

| Start with a demo person | A verdict you can check | What to tell DHS |
|---|---|---|
| ![Landing page with demo personas](docs/images/ui-landing.png) | ![Result screen: Medicaid, exempt as a caregiver, with the deadline](docs/images/ui-results.png) | ![The What to tell DHS card with a short script](docs/images/ui-tell-dhs.png) |

## Why this exists

Starting January 1, 2027, many adults on Pennsylvania Medicaid have to show they work, study or volunteer about 80 hours a month, earn at least $580 a month, or qualify for an exemption. SNAP already has expanded work rules. The state expects about 310,000 people to lose Medicaid under the federal changes as a whole, and DHS says most people lose benefits because of paperwork, not because they are ineligible.

Two people this is built for:

- **James, 51, Lock Haven.** He left his job to care for his mother, who has dementia. Caregivers are exempt. The letter he gets will not tell him that.
- **Jordan, 20, Penn State Altoona.** He has a work-study job and was denied SNAP because "college students are not eligible." That is wrong. Work-study is an exemption.

Sources for every number are in the [facts sheet](docs/product/facts.md).

## What it does

1. **Read your documents.** Photograph a DHS letter, a pay stub, a school letter or a financial aid offer. An AI model reads them into fields, shows how sure it is and where on the page it read each one, and asks you to confirm anything shaky.
2. **Ask a few plain questions.** Only what the documents did not answer. Every number the AI writes is checked against your documents before you see it.
3. **Tell you where you stand.** For each program: exempt, meets the rule, at risk, or needs more information. Each result shows the rule that decided it, with a link to the law or DHS page.
4. **Help you act.** A short script of what to tell DHS, the proof to send or keep, your deadline on your calendar, a "what if" view that shows what would change the result, and a packet in English or Spanish. For a SNAP denial that looks wrong, it gives the last day to ask for a fair hearing.

It never submits anything for you. You stay in control.

## How it decides

**Rules decide. AI only reads and asks.** That split is the core of the design, and you can see it in the folder names.

```mermaid
flowchart LR
    P["Person"] --> W["Web app<br/>Next.js"]
    W --> A["API<br/>FastAPI"]
    A --> AI["backend/app/ai<br/>reads documents, asks questions"]
    AI --> M["Claude or Gemini"]
    AI -->|"facts"| R["backend/app/rules<br/>37 cited rules, plain Python"]
    R -->|"verdict + sources"| A
    G["Guard"] -.->|"checks every number the AI writes"| AI
    A --> S["backend/app/services<br/>packet, DHS script, letters"]
```

- `backend/app/ai/` is the only code that talks to a model. It extracts fields and drafts questions.
- `backend/app/rules/` makes every eligibility call. No model is involved. Each rule has an ID, a plain-language reason and a source link.
- A guard rejects any AI-written number that is not in your documents or facts and falls back to a fixed template.
- A fact the AI interviewer writes down is used only if it traces to your own words or a confirmed value. Otherwise you are asked "Did we get this right?" first.

## Evidence

We measured what we could and we publish the misses.

| Check | Result | What it does and does not show |
|---|---|---|
| Document reading, live run | **23 of 24 fields, 9 of 9 document types** | Claude Sonnet 5.5 on our 9 sample documents. These are clean synthetic documents, the easy case. |
| Our own rule tests | **125 of 125**, all 43 rules exercised, 0 false OK | Self-graded. We wrote the rules and the tests. |
| Blind check | **19 of 30**, 0 false OK (first run: 28 of 30, 1 false OK) | A separate reader wrote 30 cases from the official sources without seeing our rules. After we fixed the rules against DHS's own Handbook, the engine asks about facts the reader could not have filled in, so 10 cases now say "need more information" where the reader said at risk. With those answered "no" it is 29 of 30. The labels were never edited. |
| DHS's own worked examples | **16 of 17**, 1 false OK | 17 examples printed in the PA SNAP Handbook and DHS policy clarifications, with the outcome DHS states. We entered the facts. The one miss is published: a parent whose child is already on another SNAP case. |
| Fairness and stability | **129 of 129** verdicts unchanged across 2,709 variations | Name, language and county never change a result. More work hours never make a result worse. |
| Guard | Every planted wrong number caught | Scripted runs. |

Details and how to rerun each one: [evaluation results](docs/evaluation/eval-results.md) · [blind check](docs/evaluation/blind-eval.md) · [guard audit](docs/evaluation/guard-audit.md).

We also estimated the size of the student problem from Census data: about 50,900 Pennsylvania college students look SNAP-eligible under the student rules but live in households that do not receive it. Method and caveats are in [student-snap-gap.md](docs/evaluation/student-snap-gap.md). The model is for planning outreach and is never used to score a person.

## Limits

- No real DHS letter or phone photo has been tested yet. Our sample documents are clean and synthetic.
- No lawyer or caseworker has reviewed our reading of the rules. That review is the next step.
- The Spanish has not been reviewed by a native speaker.
- We have no partner organization yet.
- The live demo runs on built-in demo data. It does not call an AI model.

The full list is in the [model card](docs/product/model-card.md).

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and [pnpm](https://pnpm.io/).

```bash
git clone https://github.com/DevSingh05/nittany-ai-project.git
cd nittany-ai-project
cp .env.example .env     # set DEMO_MODE=true to run with no API key
make setup               # install backend and frontend dependencies
make dev                 # API on http://localhost:8000, web on http://localhost:3000
```

Other commands:

```bash
make test                # backend tests
make lint                # ruff and eslint
cd backend && uv run python -m evals.run_rules      # 125 rule scenarios
cd backend && uv run python -m evals.run_blind      # blind held-out set
cd backend && uv run python -m evals.run_handbook   # DHS's own worked examples
cd backend && uv run python -m evals.run_fairness   # fairness and stability checks
```

With `DEMO_MODE=true` everything works offline with the demo people and sample documents. To use a real model, put `ANTHROPIC_API_KEY` or `GEMINI_API_KEY` in `.env` and set `DEMO_MODE=false`. Use the free Gemini tier only with the synthetic sample documents, because Google may use free-tier inputs to improve its products.

**Limits on the public API.** A chat message can be 2,000 characters, an interview request 60 messages, and any request 12 documents; uploads are capped at 20 MB. With a live key set (and `DEMO_MODE=false`), `/api/documents/extract` and `/api/interview` are rate limited per client address: 6 and 30 requests a minute (`RATE_LIMIT_EXTRACT_PER_MINUTE`, `RATE_LIMIT_INTERVIEW_PER_MINUTE`; `RATE_LIMIT=on` or `off` overrides the automatic choice). The limit is off in demo mode. It is counted in the memory of one server process, and serverless instances on Vercel do not share memory, so it only stops a simple loop. **Before a live key goes on a public host, also add a rate-limit rule in Vercel's firewall for those two paths.** Details: `backend/app/api/limits.py`.

## Project layout

```
backend/
  app/
    ai/          everything that talks to a model: llm, extract, interview, guard
    rules/       everything that decides: cited Medicaid and SNAP rules
    api/         HTTP endpoints
    services/    proof packet, DHS script, letters, insights
    demo/        demo people
  evals/         regression, blind, DHS-example, fairness, guard and extraction evals
  tests/
frontend/
  app/           Next.js routes
  components/    landing, steps (upload, interview, results), results, shared
  lib/           API client, English and Spanish strings, types
  public/        sample documents and brand assets
ml/              student SNAP-gap analysis
docs/            product, evaluation, submission, research
```

A map of the docs is in [docs/README.md](docs/README.md).

## Built with

Next.js, TypeScript and Tailwind on the front end. FastAPI and Python on the back end. Claude for document reading and questions, with Gemini as an option. fpdf2 for the packet. Census ACS 2023 microdata for the student estimate. Hosted on Vercel, deployed on every push to `main`.

## Team

Dev Singh, Rishit, Deekshith and Devaj. Penn State, University Park.

We coordinate through GitHub Issues. The working rules are in [AGENTS.md](AGENTS.md).

## License

[MIT](LICENSE). The sample documents in this repository are synthetic and describe no real person.
