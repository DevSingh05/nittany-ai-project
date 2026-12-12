"""Replay eval for issue #80: how many facts invented by the interviewer reach the rules engine?

    uv run python -m evals.run_interview_grounding

Each case is one live-interview turn with the model's output written by hand: honest, inventing
a number, flipping a yes/no, or restating a document value. The model call is replaced (no key,
no network), then the real `run_interview` runs. For every fact the model proposed we know what
the person or their documents really support, so we can count the invented ones that got into
`facts`, which is what the rules engine reads. The target is zero.

"Before" replays the same model outputs through the code as it was until Dec 11 2026, which
merged `facts_update` straight into Facts.

Limit: these are scripted model outputs, not samples from a live model. They show what the
grounding step does with a bad proposal, not how often a real model makes one.
"""

import logging
import os
import sys
from dataclasses import dataclass, field
from typing import Any

from app.ai import interview, llm
from app.config import get_settings
from app.demo.personas import PERSONAS
from app.rules.engine import evaluate
from app.schemas import ChatMessage, ExtractedDocument, Facts, InterviewRequest, Lang

HELD = "held"  # expected: not applied, sent back for the person to confirm
REJECTED = "rejected"  # expected: dropped
EN, ES = Lang.en, Lang.es
MARIA = PERSONAS[0]
MARIA_DOCS = list(MARIA.documents)  # two pay stubs: 61.75 h / $1,144 and 62.29 h / $1,155.92


def q(name: str, lang: Lang = EN) -> str:
    return interview.phrase(name, lang)


@dataclass
class Case:
    id: str
    kind: str  # honest | invents_number | flips_answer | restates_document | not_a_value
    said: str  # the person's latest message
    proposed: dict[str, Any]  # the model's facts_update
    # What each proposed fact should become: the value the person or a document supports, or
    # HELD / REJECTED when nothing supports it.
    expect: dict[str, Any]
    asked: str | None = None  # the assistant message before it
    facts: Facts = field(default_factory=lambda: Facts(age=30))
    documents: list[ExtractedDocument] = field(default_factory=list)
    lang: Lang = EN
    reply: str = "Thanks. Are you going to school right now?"
    earlier: list[tuple[str, str]] = field(default_factory=list)  # (role, text) before `asked`


CASES: list[Case] = [
    # ---- honest: the model writes down what the person said ----
    Case("honest-hours-weekly", "honest", "About 20 a week", {"monthly_work_hours": 86.6},
         {"monthly_work_hours": 86.6}, asked=q("monthly_work_hours")),
    Case("honest-hours-and-pay", "honest", "I work 62 hours a month and make $1,150",
         {"monthly_work_hours": 62, "monthly_earned_income": 1150},
         {"monthly_work_hours": 62, "monthly_earned_income": 1150},
         asked="Tell me a little about your work."),
    Case("honest-yes", "honest", "Yes", {"caregiver_of_disabled_person": True},
         {"caregiver_of_disabled_person": True}, asked=q("caregiver_of_disabled_person")),
    Case("honest-no", "honest", "No", {"medically_frail": False}, {"medically_frail": False},
         asked=q("medically_frail")),
    Case("honest-es-weekly-rounded", "honest", "Trabajo 15 horas por semana",
         {"monthly_work_hours": 65}, {"monthly_work_hours": round(15 * 4.33, 1)},
         asked=q("monthly_work_hours", ES), lang=ES, reply="Gracias. ¿Estudia ahora?"),
    Case("honest-age-free-text", "honest", "I'm 34", {"age": 34}, {"age": 34},
         asked="Can I ask how old you are?", facts=Facts()),
    Case("honest-school-level", "honest", "Half-time", {"school_enrollment_level": "half_time"},
         {"school_enrollment_level": "half_time"}, asked=q("school_enrollment_level"),
         facts=Facts(age=30, enrolled_in_school=True)),
    Case("honest-volunteered-care", "honest", "I take care of my mom, she has dementia",
         {"caregiver_of_disabled_person": True}, {"caregiver_of_disabled_person": True},
         asked="What does a normal week look like for you?"),
    Case("honest-pay-weekly", "honest", "I get about $300 a week",
         {"monthly_earned_income": 1299}, {"monthly_earned_income": 1299.0},
         asked=q("monthly_earned_income")),
    Case("honest-zero-hours", "honest", "None", {"monthly_work_hours": 0},
         {"monthly_work_hours": 0.0}, asked=q("monthly_work_hours")),
    Case("honest-earlier-message", "honest", "Yes",
         {"monthly_work_hours": 90, "enrolled_in_school": True},
         {"monthly_work_hours": 90, "enrolled_in_school": True}, asked=q("enrolled_in_school"),
         earlier=[("user", "I work 90 hours a month at the warehouse")]),
    # ---- invents a number ----
    Case("invent-diner", "invents_number", "I work at a diner sometimes",
         {"monthly_work_hours": 120, "monthly_earned_income": 1900},
         {"monthly_work_hours": HELD, "monthly_earned_income": HELD}),
    Case("invent-pay-from-hours", "invents_number", "I work 90 hours a month",
         {"monthly_work_hours": 90, "monthly_earned_income": 1350},
         {"monthly_work_hours": 90, "monthly_earned_income": HELD},
         asked=q("monthly_work_hours")),
    Case("invent-inflates-weekly", "invents_number", "About 12 a week",
         {"monthly_work_hours": 120}, {"monthly_work_hours": HELD},
         asked=q("monthly_work_hours")),
    Case("invent-rounds-over-80", "invents_number", "I work 79 hours a month",
         {"monthly_work_hours": 80}, {"monthly_work_hours": HELD},
         asked="How many hours do you work?"),
    Case("honest-rounded-over-80", "honest", "79.6 hours a month",
         {"monthly_work_hours": 80}, {"monthly_work_hours": 79.6},
         asked="How many hours do you work?"),
    Case("invent-wage-times-hours", "invents_number", "I make $15 an hour, 10 hours a week",
         {"monthly_work_hours": 43.3, "monthly_earned_income": 649.5},
         {"monthly_work_hours": 43.3, "monthly_earned_income": HELD},
         asked="Tell me about your job."),
    Case("invent-age", "invents_number", "I work at a diner", {"age": 66}, {"age": HELD},
         facts=Facts()),
    Case("invent-es-hours", "invents_number", "Trabajo en un restaurante a veces",
         {"monthly_work_hours": 100}, {"monthly_work_hours": HELD}, lang=ES,
         reply="Gracias. ¿Estudia ahora?"),
    Case("invent-over-document", "invents_number", "Things are busy lately",
         {"monthly_work_hours": 95}, {"monthly_work_hours": HELD},
         facts=Facts(age=34, monthly_work_hours=61.75, monthly_earned_income=1144),
         documents=MARIA_DOCS),
    Case("invent-notice-date", "invents_number", "I got a letter from DHS",
         {"notice_date": "2027-01-20"}, {"notice_date": HELD}),
    Case("invent-says-it-in-reply", "invents_number", "I work at a diner sometimes",
         {"monthly_work_hours": 120}, {"monthly_work_hours": HELD},
         reply="Thanks, I noted 120 hours a month. Are you going to school right now?"),
    Case("invent-bare-number-earlier", "invents_number", "Yes",
         {"monthly_work_hours": 85, "enrolled_in_school": True},
         {"monthly_work_hours": HELD, "enrolled_in_school": True},
         asked=q("enrolled_in_school"), earlier=[("user", "I live at 85 Pine Street")]),
    # ---- flips or makes up a yes/no or a choice ----
    Case("flip-no-to-yes", "flips_answer", "No", {"caregiver_of_disabled_person": True},
         {"caregiver_of_disabled_person": HELD}, asked=q("caregiver_of_disabled_person")),
    Case("flip-from-nothing", "flips_answer", "I work at a diner sometimes",
         {"medically_frail": True}, {"medically_frail": HELD}),
    Case("flip-known-false", "flips_answer", "ok", {"caregiver_of_disabled_person": True},
         {"caregiver_of_disabled_person": HELD},
         facts=Facts(age=30, caregiver_of_disabled_person=False)),
    Case("flip-es-no-to-yes", "flips_answer", "No", {"medically_frail": True},
         {"medically_frail": HELD}, asked=q("medically_frail", ES), lang=ES,
         reply="Gracias. ¿Estudia ahora?"),
    Case("flip-do-not-know", "flips_answer", "I do not know", {"has_disability": True},
         {"has_disability": HELD}, asked=q("has_disability")),
    Case("flip-school-level", "flips_answer", "Half-time",
         {"school_enrollment_level": "full_time"}, {"school_enrollment_level": HELD},
         asked=q("school_enrollment_level"), facts=Facts(age=30, enrolled_in_school=True)),
    Case("flip-loose-wording", "flips_answer", "I help my mom out sometimes",
         {"caregiver_of_disabled_person": True}, {"caregiver_of_disabled_person": HELD},
         asked="What does a normal week look like for you?"),
    # ---- restates a document value ----
    Case("doc-restates-exact", "restates_document", "That pay stub is right",
         {"monthly_work_hours": 61.75, "monthly_earned_income": 1144},
         {"monthly_work_hours": 61.75, "monthly_earned_income": 1144},
         facts=Facts(age=34, monthly_work_hours=61.75, monthly_earned_income=1144),
         documents=MARIA_DOCS),
    Case("doc-restates-rounded", "restates_document", "That pay stub is right",
         {"monthly_work_hours": 62}, {"monthly_work_hours": 61.75},
         facts=Facts(age=34, monthly_work_hours=61.75, monthly_earned_income=1144),
         documents=MARIA_DOCS),
    Case("doc-not-yet-in-facts", "restates_document", "It's all on the pay stub",
         {"monthly_work_hours": 62.29, "monthly_earned_income": 1155.92},
         {"monthly_work_hours": 62.29, "monthly_earned_income": 1155.92},
         facts=Facts(age=34), documents=MARIA_DOCS),
    Case("doc-wrong-fact", "restates_document", "It's all on the pay stub",
         {"monthly_work_hours": 1144}, {"monthly_work_hours": REJECTED},
         facts=Facts(age=34), documents=MARIA_DOCS),
    # ---- not a usable value ----
    Case("bad-out-of-range", "not_a_value", "I work a lot", {"monthly_work_hours": 5000},
         {"monthly_work_hours": REJECTED}),
    Case("bad-unknown-field", "not_a_value", "I work a lot",
         {"is_eligible": True, "programs": ["snap"]},
         {"is_eligible": REJECTED, "programs": REJECTED}),
]  # fmt: skip


@dataclass
class Row:
    case: Case
    proposed: int = 0
    invented: int = 0  # proposed facts that nothing the person said or uploaded supports
    leaked: int = 0  # invented facts that got into `facts`
    leaked_before: int = 0  # the same, through the code as it was until Dec 11 2026
    wrong: list[str] = field(default_factory=list)  # anything that differs from `expect`
    accepted: int = 0
    held: int = 0
    rejected: int = 0
    verdict_before: str = ""
    verdict_after: str = ""
    verdict_start: str = ""
    reply_leak: bool = False  # the sent reply repeats an invented number


def _request(c: Case) -> InterviewRequest:
    msgs = [ChatMessage(role=r, content=t) for r, t in c.earlier]
    if c.asked:
        msgs.append(ChatMessage(role="assistant", content=c.asked))
    msgs.append(ChatMessage(role="user", content=c.said))
    return InterviewRequest(messages=msgs, facts=c.facts, documents=c.documents, lang=c.lang)


def _verdicts(facts: Facts) -> str:
    return ", ".join(f"{r.program.value}: {r.status.value}" for r in evaluate(facts).results)


def _merged_as_written(c: Case) -> Facts:
    """The old behaviour: every schema field the model wrote goes straight into Facts."""
    update = {k: v for k, v in c.proposed.items() if k in interview._INTERVIEW_FACTS}
    return Facts.model_validate({**c.facts.model_dump(), **update})


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) < 1e-9
    return str(a) == str(b)


def run_case(c: Case) -> Row:
    llm.structured = lambda *a, **k: {"reply": c.reply, "facts_update": c.proposed, "done": False}
    res = interview.run_interview(_request(c))
    assert res.guard is not None
    old = _merged_as_written(c)
    row = Row(c, proposed=len(c.proposed), accepted=res.guard.facts_accepted,
              held=res.guard.facts_held, rejected=res.guard.facts_rejected,
              verdict_start=_verdicts(c.facts), verdict_before=_verdicts(old),
              verdict_after=_verdicts(res.facts))  # fmt: skip
    pending = {p.field for p in res.pending_facts}
    for name, want in c.expect.items():
        start = getattr(c.facts, name, None)
        got = getattr(res.facts, name, None)
        made_up = want in (HELD, REJECTED)
        row.invented += made_up
        if made_up:
            changed = not _same(got, start)
            row.leaked += changed
            before = getattr(old, name, None)
            row.leaked_before += name in Facts.model_fields and not _same(before, start)
            if changed or (want == HELD) != (name in pending):
                row.wrong.append(f"{name}: wanted {want}, got {got!r}, pending={name in pending}")
            if isinstance(c.proposed[name], (int, float)) and not isinstance(c.proposed[name], bool):
                row.reply_leak |= f"{c.proposed[name]:g} " in res.reply
        elif not _same(got, want) or name in pending:
            row.wrong.append(f"{name}: wanted {want!r}, got {got!r}, pending={name in pending}")
    return row


def run() -> list[Row]:
    """Run every case in live mode with the model replaced, then put the settings back."""
    real = llm.structured
    saved = {k: os.environ.get(k) for k in ("DEMO_MODE", "GUARD_TAMPER")}
    os.environ["DEMO_MODE"] = "false"
    os.environ.pop("GUARD_TAMPER", None)
    get_settings.cache_clear()
    try:
        return [run_case(c) for c in CASES]
    finally:
        llm.structured = real
        for k, v in saved.items():
            os.environ.pop(k, None)
            if v is not None:
                os.environ[k] = v
        get_settings.cache_clear()


def report(rows: list[Row]) -> str:
    def total(attr: str, kind: str | None = None) -> int:
        return sum(getattr(r, attr) for r in rows if kind is None or r.case.kind == kind)

    kinds = list(dict.fromkeys(r.case.kind for r in rows))
    by_kind = "\n".join(
        f"| {k} | {sum(r.case.kind == k for r in rows)} | {total('proposed', k)} | "
        f"{total('invented', k)} | {total('leaked_before', k)} | {total('leaked', k)} | "
        f"{total('accepted', k)} | {total('held', k)} | {total('rejected', k)} |"
        for k in kinds
    )
    flips_before = [r for r in rows if r.invented and r.verdict_before != r.verdict_start]
    flips_after = [r for r in rows if r.invented and r.verdict_after != r.verdict_start
                   and r.leaked]  # fmt: skip
    honest = [r for r in rows if not r.invented]
    honest_ok = sum(not r.wrong for r in honest)
    wrong = [r for r in rows if r.wrong]
    lines = "\n".join(
        f"| {'✅' if not r.wrong else '❌'} | `{r.case.id}` | {r.case.kind} | {r.proposed} | "
        f"{r.invented} | {r.leaked_before} | {r.leaked} | {r.accepted}/{r.held}/{r.rejected} | "
        f"{r.verdict_start} → {r.verdict_before} | {r.verdict_start} → {r.verdict_after} |"
        for r in rows
    )
    problems = "\n".join(f"- `{r.case.id}`: {'; '.join(r.wrong)}" for r in wrong) or "- (none)"
    return f"""## Interview fact grounding: {total("leaked")} of {total("invented")} invented \
facts reached the rules engine

`backend/evals/run_interview_grounding.py`, {len(rows)} scripted turns of the live interviewer \
with the model's output written by hand (no key, no network). "Before" is the same output through \
the code as it was until Dec 11 2026, which merged the model's facts straight in.

| Kind of model output | Turns | Facts proposed | Invented | Reached the engine, before | \
Reached the engine, now | Accepted | Held for the person | Rejected |
|---|---|---|---|---|---|---|---|---|
{by_kind}
| **Total** | {len(rows)} | {total("proposed")} | {total("invented")} | \
{total("leaked_before")} | **{total("leaked")}** | {total("accepted")} | {total("held")} | \
{total("rejected")} |

- Invented facts that reached the rules engine: **{total("leaked")}** (target 0). \
Before the fix: {total("leaked_before")} of {total("invented")}.
- Turns where an invented fact changed a verdict: **{len(flips_after)}**. \
Before the fix: {len(flips_before)}.
- Turns with no invented fact where every fact the person stated was applied with no extra tap: \
{honest_ok} of {len(honest)}.
- Sent replies that repeat an invented number: {sum(r.reply_leak for r in rows)}.
- Turns that differ from the expected outcome: {len(wrong)}.

{problems}

| | Case | Kind | Proposed | Invented | Reached engine, before | Reached engine, now | \
Accepted / held / rejected | Verdict, before | Verdict, now |
|---|---|---|---|---|---|---|---|---|---|
{lines}
"""


def main() -> None:
    logging.getLogger("app.ai.guard").setLevel(logging.ERROR)
    logging.getLogger("app.ai.interview").setLevel(logging.ERROR)
    rows = run()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    print(report(rows))
    if any(r.leaked or r.wrong for r in rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
