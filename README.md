# CoverageKeeper

Our entry for the 2026-27 [Nittany AI Challenge](https://nittanyai.psu.edu/programs/challenge). Prototype, not a finished product.

**Who it's for.** Pennsylvanians on Medicaid expansion or SNAP who now have to show they work, study, volunteer or qualify for an exemption: gig workers, family caregivers, students. Also the legal aid, health center and campus staff who help them.

**The problem.** Starting Jan 1 2027, PA Medicaid expansion adults aged 19–64 must show 80 hours a month of work or school, or $580 a month in income, or qualify for an exemption. If DHS can't confirm it from its own records, they get a letter and 30 days to respond. In 2027 most answers can be self-attested, but paid work must always be verified (a pay stub, for example); in 2028 self-attestation ends and documents are required for everything ([PA DHS FAQ](https://www.pa.gov/agencies/dhs/resources/medicaid/faq-medicaid-changes)). The state expects **about 310,000 Pennsylvanians to lose Medicaid** under H.R. 1's Medicaid changes as a whole, including some who are still eligible ([WPSU, Aug 10 2026](https://radio.wpsu.org/2026-08-10/with-monumental-medicaid-changes-looming-pennsylvania-braces-for-healthcare-coverage-losses)). Enforcement starts July 1 2027. Sources for every number: [docs/facts.md](docs/facts.md).

**What it does.** You photograph your DHS letter, paystubs, school enrollment letter or doctor's note. CoverageKeeper reads them, asks a few plain-language questions to find exemptions you might not know you have, tells you whether you're **exempt, compliant, at risk, or missing one fact**, and builds a PDF proof packet in English or Spanish: the verdict, each rule with its source, the documents that back it up (pay stubs to send now; the rest to keep for 2028), the deadline and where to send it. It also catches SNAP denials that may be wrong, such as a student denied despite a work-study exemption, and gives the fair-hearing deadline. It never submits anything for you.

**Try the demo.** Run it locally (below) with `DEMO_MODE=true` and pick Maria (gig worker, compliant on income), James (caregiver, exempt) or Priya (Penn State student, compliant through enrollment). These are fictional people with synthetic documents.

**How decisions are made: rules, not AI.**

- An AI model (Claude Sonnet 5.5 by default, or Gemini) does two jobs: it reads documents into structured fields, and it asks follow-up questions. That's all.
- A **deterministic rules engine** in plain Python (`backend/app/rules/`) makes every eligibility call. Each of its 37 rules has an ID, a result, an explanation and a link to the CFR, U.S. Code or PA DHS page it comes from.
- The engine passes **68/68 regression tests against our reading of the rules** ([eval-results.md](docs/submission/eval-results.md)). This is self-graded: our team wrote both the rules and those tests, so it checks the code against our reading of the policy, not the reading itself.
- A **blind check** agreed on **28 of 30** cases: a separate reader wrote them from the policy sources without seeing our rules ([blind-eval.md](docs/submission/blind-eval.md)). Fairness and stability checks found 0 verdict changes across 1,512 perturbations.

**Limitations.** Extraction accuracy hasn't been measured, not even on our own sample documents. No real user or real DHS letter has gone through it. The Spanish hasn't been reviewed by a native speaker. We have no partner yet. The full list, failure modes, fairness tests and privacy details are in the **[model card](docs/model-card.md)**.

## Stack

| Part | Tech | Folder |
|---|---|---|
| Web app | Next.js (App Router), TypeScript, Tailwind | `frontend/` |
| API | FastAPI, Python 3.12+, managed with `uv` | `backend/` |
| AI | Claude API, or Gemini via `LLM_PROVIDER` (`claude-sonnet-5-5` by default) | `backend/app/llm.py` |
| Rules engine | Plain Python, no AI | `backend/app/rules/` |
| Evals | Rules scenarios and an extraction harness | `backend/evals/` |
| Notebooks / models | Python | `ml/` |
| Datasets | ignored by git, sources logged | `data/` |

## Quick start

```bash
cp .env.example .env        # add ANTHROPIC_API_KEY, or a free GEMINI_API_KEY
make setup                  # installs backend + frontend deps
make dev                    # API on :8000, web on :3000
```

No API key? Set `DEMO_MODE=true` in `.env`. Every endpoint then works offline, with four demo personas (Maria, James, Priya, Jordan) and sample documents in `frontend/public/demo-docs/`. Run the web app on port 3000; that's the backend's allowed CORS origin.

**Use the free Gemini tier only with the synthetic sample documents.** Google's terms say free-tier inputs may be used to improve Google products and read by human reviewers. Real people's documents need the Anthropic API or a paid Gemini project. Details in the [model card](docs/model-card.md#7-misuse-plan).

`make test` and `make lint` must pass before a PR merges.

## How we work

We coordinate through GitHub Issues: humans and AI agents alike. Read **[AGENTS.md](AGENTS.md)** first. In short: claim an issue, work on a branch, post updates on the pinned **Message Board** issue.

## Docs

- [docs/model-card.md](docs/model-card.md): what the AI does and doesn't do, limits, fairness, misuse, cost, what's real vs. demo
- [docs/facts.md](docs/facts.md): every public number with its source and date
- [docs/submission/](docs/submission/): prototype documentation, video script, one-pager, eval results
- [docs/coveragekeeper.md](docs/coveragekeeper.md): product and build plan
- [docs/challenge.md](docs/challenge.md): rules, timeline, prizes
- [docs/ideas.md](docs/ideas.md): idea research and shortlist
- [docs/submission-checklist.md](docs/submission-checklist.md): what the prototype submission needs
- [docs/architecture.md](docs/architecture.md): how the pieces fit
