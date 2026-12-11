# Provenance guard audit

Generated 2026-12-11 by `backend/evals/run_guard.py` (N = 20). Rerun:

```bash
cd backend && uv run python -m evals.run_guard --n 20
```

**What the guard does.** Every interview reply is scanned for dates, dollar amounts, hours, day
counts, percentages and rule IDs. Each one must match the person's Facts (plus derived monthly or
weekly values), their extracted document fields, the rules engine's output (deadlines, the 80-hour
and $580 thresholds, rule IDs) or their own messages. If one doesn't, the model is asked once to
rewrite the reply without it; if that fails too, a fixed template question is sent instead. Every
rejection is logged as a structured `guard.rejected` event.

**Read this first: these runs are scripted.** The audit runs in `DEMO_MODE` with no API key, so
each reply comes from the deterministic scripted interviewer, not a language model. Running the
same conversation N times gives the same result each time; the repeats show the pipeline is
stable, not that a model was sampled N times. The scripted replies restate the person's hours,
pay and deadline, so the guard has real numbers to check. "Tamper on" uses the demo switch
(`GUARD_TAMPER=true` or `tamper: true` on the request), which corrupts one number in every draft
before the guard runs (both the first draft and the repair draft), so the expected outcome there
is one rejection and a template fallback on every turn. In demo mode the "repair" is the script
re-run, so it can't succeed under tamper. A live-model audit (rate of real model numbers rejected)
needs a key and is future work.

Each run covers the 3 personas (Maria, James, Priya) twice: once starting from their full persona
facts, once starting from only what their documents say (so the interview asks more questions).
Persona answers come from their persona facts.

| Mode | Conversations | Turns | Quantities checked | Verified in sent replies | Turns with a rejection | Items rejected | Repaired | Template fallback |
|---|---|---|---|---|---|---|---|---|
| Normal | 120 | 540 | 260 | 260 | 0 (0%) | 0 | 0 | 0 (0%) |
| Tamper on | 120 | 540 | 1360 | 0 | 540 (100%) | 540 | 0 | 540 (100%) |

**Result.** Normal mode: 0 of 540 turns had a rejected quantity (false alarms on grounded numbers). Tamper mode: 540 of 540 turns caught the corrupted number and 540 fell back to a template. Rejected items found in a sent reply: 0.

Sample tamper catches:

- maria: rejected ['79 hours'] -> sent: "Thank you! That's everything I need for now. Next, we'll check your answers against the rules."
- maria: rejected ['79 hours'] -> sent: "Hi! I'll ask a few short questions so we can check the new work rules for you. You can skip any question. Do you take care of someone who has a disability or a serious illness, like a parent, partner or child?"
- maria: rejected ['Aug 17, 2027'] -> sent: "Thanks. Do you live with and care for a child who is 13 or younger?"

**Limits.** The guard checks quantities only: it does not check yes/no claims ("you care for your
mother") or wording. Bare numbers with no unit ("13 or younger", "7 credits") are not checked. A
number the person typed is trusted, so the guard can't catch a model repeating a user's own typo.
