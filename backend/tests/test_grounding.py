"""Issue #80: a fact written by the model is a proposal until it traces to the person.

The live interviewer is mocked (no network, no key). The first test is the bug as it was found on
Dec 11 2026: a model that invents hours and pay from "I work at a diner sometimes".
"""

import pytest

from app.ai import llm
from app.ai.interview import run_interview
from app.config import get_settings
from app.rules.engine import evaluate
from app.schemas import ChatMessage, Facts, InterviewRequest, Program, Status


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.delenv("GUARD_TAMPER", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def model_says(monkeypatch, reply: str, facts_update: dict, done: bool = False) -> None:
    monkeypatch.setattr(
        llm,
        "structured",
        lambda *a, **k: {"reply": reply, "facts_update": facts_update, "done": done},
    )


def ask(text: str, facts: Facts | None = None, question: str | None = None, **kw):
    msgs = [ChatMessage(role="assistant", content=question)] if question else []
    msgs.append(ChatMessage(role="user", content=text))
    return run_interview(InterviewRequest(messages=msgs, facts=facts or Facts(age=30), **kw))


def medicaid(facts: Facts) -> Status:
    return next(r.status for r in evaluate(facts).results if r.program == Program.medicaid)


def test_invented_hours_and_pay_do_not_reach_the_engine(live, monkeypatch):
    """The reproduction. Before the fix this returned 120 hours and $1,900 and flipped the
    verdict from needs_info to compliant, with 0 quantities checked."""
    start = Facts(age=30)
    assert medicaid(start) == Status.needs_info
    model_says(
        monkeypatch,
        "Thanks for sharing. Are you in school right now?",
        {"monthly_work_hours": 120, "monthly_earned_income": 1900},
    )
    res = ask("I work at a diner sometimes", start)

    assert res.facts.monthly_work_hours is None
    assert res.facts.monthly_earned_income is None
    assert medicaid(res.facts) == Status.needs_info  # the model did not change the verdict
    assert [(p.field, p.value) for p in res.pending_facts] == [
        ("monthly_work_hours", 120),
        ("monthly_earned_income", 1900),
    ]
    assert (res.guard.facts_accepted, res.guard.facts_held, res.guard.facts_rejected) == (0, 2, 0)
