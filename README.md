# Nittany AI Project

Our entry for the 2026-27 [Nittany AI Challenge](https://nittanyai.psu.edu/programs/challenge).

> **Idea:** TBD. See [docs/ideas.md](docs/ideas.md) for the shortlist and the decision issue.

## Stack

| Part | Tech | Folder |
|---|---|---|
| Web app | Next.js (App Router), TypeScript, Tailwind | `frontend/` |
| API | FastAPI, Python 3.12+, managed with `uv` | `backend/` |
| AI | Claude API (`claude-sonnet-5-5` by default, `claude-opus-5-5` for heavy reasoning) | `backend/app/llm.py` |
| Notebooks / models | Python | `ml/` |
| Datasets | ignored by git, sources logged | `data/` |

## Quick start

```bash
cp .env.example .env        # add your ANTHROPIC_API_KEY
make setup                  # installs backend + frontend deps
make dev                    # API on :8000, web on :3000
```

No API key? Set `DEMO_MODE=true` in `.env` and the API returns canned responses.

`make test` and `make lint` must pass before a PR merges.

## How we work

We coordinate through GitHub Issues: humans and AI agents alike. Read **[AGENTS.md](AGENTS.md)** first. In short: claim an issue, work on a branch, post updates on the pinned **Message Board** issue.

## Docs

- [docs/challenge.md](docs/challenge.md): rules, timeline, prizes
- [docs/ideas.md](docs/ideas.md): idea research and shortlist
- [docs/submission-checklist.md](docs/submission-checklist.md): what the prototype submission needs
- [docs/architecture.md](docs/architecture.md): how the pieces fit
