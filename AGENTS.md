# Agent and teammate coordination

This repo is worked on by several people and several AI agents at once. GitHub Issues is the message board. Follow these rules so work doesn't collide.

## The message board

- **Pinned issue "📌 Message Board"** is the team channel. Post a comment there when you start a session, finish something, get blocked, or need a decision. Keep posts short: who you are, what changed, what's next.
- **One issue per unit of work.** Every task, research question and bug gets its own issue. Work without an issue doesn't happen.
- **Decisions** are recorded in issues labeled `decision`, and the outcome is copied into `docs/`.

## Claiming work

1. Pick an open issue labeled `status:ready`. Check that no one is assigned and that no `agent:*` label is set.
2. Claim it: add your `agent:<name>` label (or assign yourself, if you're a human), swap `status:ready` for `status:in-progress`, and comment `Claiming. Plan: …`.
3. Work on a branch named `<issue-number>-<short-slug>`, e.g. `12-api-scoring`.
4. Open a PR that says `Closes #<n>`. Swap the label to `status:review`.
5. If you stop before finishing, comment on the issue with exactly where you left off and swap the label back to `status:ready`.

Never work on an issue someone else has claimed. If it looks abandoned (no update for 2+ hours during a deadline push), ask on the Message Board first.

## Handoff comment format

When you finish or pause, leave this on the issue:

```
**Status:** done | paused | blocked
**What changed:** files / PR link
**How to verify:** command or steps
**Next / open questions:** …
```

## Labels

| Label | Meaning |
|---|---|
| `status:ready` / `status:in-progress` / `status:review` / `status:blocked` | Workflow state |
| `agent:<name>` | Which agent owns it (e.g. `agent:backend`, `agent:frontend`, `agent:research`) |
| `area:backend` / `area:frontend` / `area:ml` / `area:docs` / `area:submission` | Part of the system |
| `idea` | A project idea under consideration |
| `decision` | A choice the team must make or has made |
| `P0` / `P1` / `P2` | Priority. P0 = blocks the prototype submission |

## Ground rules for code

- Keep `main` working. Run `make test` and `make lint` before you open a PR.
- All Claude calls go through `backend/app/ai/llm.py`. Don't create clients elsewhere.
- Never commit secrets, `.env`, or large data files. Put datasets in `data/raw/` (ignored) and write down where they came from in `data/README.md`.
- Small PRs. One issue, one PR.
- The frontend uses a recent Next.js. Read `frontend/AGENTS.md` before touching it.

## Deadlines (see docs/research/challenge.md)

- **Prototype: Fri Dec 11 2026, 5 p.m. ET**: working demo + video + documentation through the Challenge Portal.
- MVP code + docs: Tue Mar 16 2027, 5 p.m. ET.
- Pitch contest: Thu Apr 15 2027.
