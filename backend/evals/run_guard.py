"""Guard audit: run the 3 personas' demo interviews N times, with and without the tamper switch.

uv run python -m evals.run_guard            # N=20, writes docs/evaluation/guard-audit.md
uv run python -m evals.run_guard --n 50

Runs in DEMO_MODE (no API key, no network). Demo replies come from the scripted interviewer, so
every run of the same conversation is identical: N repeats show the result is stable, not that a
model was sampled N times. A live-model audit needs a key and is listed as future work.
"""

import argparse
import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

os.environ["DEMO_MODE"] = "true"
os.environ.pop("GUARD_TAMPER", None)

from app.ai.interview import QUESTION_ORDER, _field_for_question, run_interview
from app.config import get_settings
from app.demo.personas import PERSONAS
from app.rules.engine import evaluate
from app.schemas import ChatMessage, Facts, InterviewRequest, Persona

OUT = Path(__file__).resolve().parents[2] / "docs" / "evaluation" / "guard-audit.md"
MAX_TURNS = 20


def answer(persona: Persona, field_name: str) -> str:
    """What the persona would say, taken from their full persona facts."""
    if field_name == "work_study":
        return "No, it's a regular campus dining job."
    val = getattr(persona.facts, field_name, None)
    kind = dict(QUESTION_ORDER).get(field_name)
    if kind == "number":
        return f"About {val or 0:g}" if field_name != "monthly_earned_income" else f"${val or 0:g}"
    if kind == "level":
        return {"half_time": "half-time", "full_time": "full-time"}.get(val, "less than half")
    return "Yes" if val else "No"


@dataclass
class Tally:
    conversations: int = 0
    turns: int = 0
    checked: int = 0
    verified: int = 0
    turns_with_rejection: int = 0
    rejected_items: int = 0
    repaired: int = 0
    fallbacks: int = 0
    leaked: int = 0  # rejected items that still appear in the sent reply (should be 0)
    samples: list[str] = field(default_factory=list)


def conversation(persona: Persona, start: Facts, tamper: bool, t: Tally) -> None:
    msgs: list[ChatMessage] = []
    facts = start
    t.conversations += 1
    for _ in range(MAX_TURNS):
        missing = [f for r in evaluate(facts).results for f in r.missing_facts]
        res = run_interview(
            InterviewRequest(
                messages=msgs,
                facts=facts,
                missing_facts=missing,
                documents=persona.documents,
            ),
            tamper=tamper,
        )
        g = res.guard
        assert g is not None
        t.turns += 1
        t.checked += g.checked
        t.verified += g.verified
        t.rejected_items += len(g.rejected)
        t.turns_with_rejection += bool(g.rejected)
        t.repaired += g.repaired
        t.fallbacks += g.fallback_used
        t.leaked += sum(r in res.reply for r in g.rejected)
        if g.rejected and len(t.samples) < 3:
            t.samples.append(f'{persona.id}: rejected {g.rejected} -> sent: "{res.reply}"')
        facts = res.facts
        msgs.append(ChatMessage(role="assistant", content=res.reply))
        if res.done:
            return
        asked = _field_for_question(res.reply)
        msgs.append(ChatMessage(role="user", content=answer(persona, asked) if asked else "OK"))


def doc_facts(persona: Persona) -> Facts:
    """Start from only what the documents say, so the interview has to ask more."""
    merged: dict = {}
    for d in persona.documents:
        merged.update(d.facts_update.model_dump(exclude_unset=True))
    return Facts(
        programs=persona.facts.programs, **{k: v for k, v in merged.items() if k != "programs"}
    )


def run(n: int) -> dict[bool, Tally]:
    get_settings.cache_clear()
    out = {False: Tally(), True: Tally()}
    for tamper in (False, True):
        for _ in range(n):
            for p in PERSONAS:
                conversation(p, p.facts, tamper, out[tamper])
                conversation(p, doc_facts(p), tamper, out[tamper])
    return out


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%" if b else "-"


def report(n: int, res: dict[bool, Tally]) -> str:
    rows = []
    for tamper, label in ((False, "Normal"), (True, "Tamper on")):
        t = res[tamper]
        rows.append(
            f"| {label} | {t.conversations} | {t.turns} | {t.checked} | {t.verified} | "
            f"{t.turns_with_rejection} ({pct(t.turns_with_rejection, t.turns)}) | "
            f"{t.rejected_items} | {t.repaired} | {t.fallbacks} ({pct(t.fallbacks, t.turns)}) |"
        )
    samples = "\n".join(f"- {s}" for s in res[True].samples) or "- (none)"
    return f"""# Provenance guard audit

Generated {date.today().isoformat()} by `backend/evals/run_guard.py` (N = {n}). Rerun:

```bash
cd backend && uv run python -m evals.run_guard --n {n}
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
(`GUARD_TAMPER=true` on the server; a request cannot set it), which corrupts one number in every draft
before the guard runs (both the first draft and the repair draft), so the expected outcome there
is one rejection and a template fallback on every turn. In demo mode the "repair" is the script
re-run, so it can't succeed under tamper. A live-model audit (rate of real model numbers rejected)
needs a key and is future work.

Each run covers the 3 personas (Maria, James, Priya) twice: once starting from their full persona
facts, once starting from only what their documents say (so the interview asks more questions).
Persona answers come from their persona facts.

| Mode | Conversations | Turns | Quantities checked | Verified in sent replies | Turns with a rejection | Items rejected | Repaired | Template fallback |
|---|---|---|---|---|---|---|---|---|
{chr(10).join(rows)}

**Result.** Normal mode: {res[False].turns_with_rejection} of {res[False].turns} turns had a \
rejected quantity (false alarms on grounded numbers). Tamper mode: \
{res[True].turns_with_rejection} of {res[True].turns} turns caught the corrupted number and \
{res[True].fallbacks} fell back to a template. Rejected items found in a sent reply: \
{res[False].leaked + res[True].leaked}.

Sample tamper catches:

{samples}

**Limits.** The guard checks quantities only: it does not check yes/no claims ("you care for your
mother") or wording. Bare numbers with no unit ("13 or younger", "7 credits") are not checked. A
number the person typed is trusted, so the guard can't catch a model repeating a user's own typo.
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=20)
    args = ap.parse_args()
    logging.getLogger("app.ai.guard").setLevel(logging.ERROR)  # rejections are counted below
    res = run(args.n)
    text = report(args.n, res)
    OUT.write_text(text, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    print(text)


if __name__ == "__main__":
    main()
