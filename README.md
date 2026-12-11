# CoverageKeeper

Our entry for the 2026-27 [Nittany AI Challenge](https://nittanyai.psu.edu/programs/challenge).

**CoverageKeeper helps Pennsylvanians keep their Medicaid and SNAP under the new work requirements.** Upload your DHS letter, paystubs or school enrollment letter. CoverageKeeper tells you whether you're exempt, already compliant, or at risk, explains why with a source for every rule, and builds a PDF proof packet before your deadline.

- Claude reads documents and runs a plain-language interview (English/Spanish).
- A **deterministic rules engine** (`backend/app/rules/`) makes every eligibility call. The LLM never decides.
- Build plan: [docs/coveragekeeper.md](docs/coveragekeeper.md) · Submission materials: [docs/submission/](docs/submission/)

## Stack

| Part | Tech | Folder |
|---|---|---|
| Web app | Next.js (App Router), TypeScript, Tailwind | `frontend/` |
| API | FastAPI, Python 3.12+, managed with `uv` | `backend/` |
| AI | Claude API, or Gemini's free tier via `LLM_PROVIDER`; (`claude-sonnet-5-5` by default, `claude-opus-5-5` for heavy reasoning) | `backend/app/llm.py` |
| Notebooks / models | Python | `ml/` |
| Datasets | ignored by git, sources logged | `data/` |

## Quick start

```bash
cp .env.example .env        # add ANTHROPIC_API_KEY, or a free GEMINI_API_KEY
make setup                  # installs backend + frontend deps
make dev                    # API on :8000, web on :3000
```

No API key? Set `DEMO_MODE=true` in `.env`. Every endpoint then works offline, with three demo personas (Maria, James, Priya) and sample documents in `frontend/public/demo-docs/`. Run the web app on port 3000; that's the backend's allowed CORS origin.

`make test` and `make lint` must pass before a PR merges.

## How we work

We coordinate through GitHub Issues: humans and AI agents alike. Read **[AGENTS.md](AGENTS.md)** first. In short: claim an issue, work on a branch, post updates on the pinned **Message Board** issue.

## Docs

- [docs/challenge.md](docs/challenge.md): rules, timeline, prizes
- [docs/coveragekeeper.md](docs/coveragekeeper.md): product and build plan
- [docs/submission/](docs/submission/): prototype documentation, video script, one-pager
- [docs/ideas.md](docs/ideas.md): idea research and shortlist
- [docs/submission-checklist.md](docs/submission-checklist.md): what the prototype submission needs
- [docs/architecture.md](docs/architecture.md): how the pieces fit
