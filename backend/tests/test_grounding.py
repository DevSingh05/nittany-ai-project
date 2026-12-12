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


# ---------- numbers and dates ----------


def test_number_the_person_wrote_is_applied(live, monkeypatch):
    model_says(monkeypatch, "Thanks. Are you in school?", {"monthly_work_hours": 62})
    res = ask("I work 62 hours a month")
    assert res.facts.monthly_work_hours == 62 and res.pending_facts == []
    assert res.guard.facts_accepted == 1 and res.guard.facts_held == 0


def test_weekly_figure_is_converted_here_not_by_the_model(live, monkeypatch):
    # The model rounds to 87. What goes into Facts is our own 20 x 4.33, as in the script.
    model_says(monkeypatch, "Thanks. Are you in school?", {"monthly_work_hours": 87})
    res = ask("about 20 hours a week")
    assert res.facts.monthly_work_hours == 86.6


def test_model_rounding_cannot_cross_the_80_hour_line(live, monkeypatch):
    model_says(monkeypatch, "Thanks. Are you in school?", {"monthly_work_hours": 80})
    assert ask("I work 79.6 hours a month").facts.monthly_work_hours == 79.6
    held = ask("I work 79 hours a month")
    assert held.facts.monthly_work_hours is None
    assert [p.field for p in held.pending_facts] == ["monthly_work_hours"]


def test_unit_must_match_the_fact(live, monkeypatch):
    # "$900" is money: it cannot ground an hours fact, and "62 hours" cannot ground income.
    model_says(
        monkeypatch, "Thanks.", {"monthly_work_hours": 900, "monthly_earned_income": 62}
    )
    res = ask("I make $900 for about 62 hours")
    assert res.facts.monthly_work_hours is None and res.facts.monthly_earned_income is None
    assert res.guard.facts_held == 1 and res.guard.facts_rejected == 1  # 900 hours: out of range


def test_bare_number_counts_only_from_the_latest_message(live, monkeypatch):
    model_says(monkeypatch, "Thanks.", {"monthly_work_hours": 85})
    msgs = [
        ChatMessage(role="user", content="I live at 85 Pine Street"),
        ChatMessage(role="assistant", content="Thanks. Do you work?"),
        ChatMessage(role="user", content="yes at a diner"),
    ]
    res = run_interview(InterviewRequest(messages=msgs, facts=Facts(age=30)))
    assert res.facts.monthly_work_hours is None and res.guard.facts_held == 1


def test_answer_to_a_scripted_question_cannot_be_filed_under_another_fact(live, monkeypatch):
    from app.ai.interview import phrase
    from app.schemas import Lang

    model_says(monkeypatch, "Thanks.", {"age": 85, "monthly_work_hours": 85})
    res = ask("85", Facts(), question=phrase("age", Lang.en))
    assert res.facts.age == 85 and res.facts.monthly_work_hours is None
    assert [p.field for p in res.pending_facts] == ["monthly_work_hours"]


def test_true_is_not_a_number(live, monkeypatch):
    model_says(monkeypatch, "Thanks.", {"monthly_work_hours": True})
    res = ask("I work 1 hour a month")
    assert res.facts.monthly_work_hours is None and res.guard.facts_rejected == 1


def test_date_must_be_in_the_persons_words(live, monkeypatch):
    model_says(monkeypatch, "Thanks.", {"notice_date": "2027-01-08"})
    assert ask("My letter is dated January 8, 2027").facts.notice_date.isoformat() == "2027-01-08"
    held = ask("I got a letter in January")
    assert held.facts.notice_date is None
    assert held.pending_facts[0].value == "2027-01-08"


def test_county_must_be_in_the_persons_words(live, monkeypatch):
    model_says(monkeypatch, "Thanks.", {"county": "Blair"})
    assert ask("I live in Blair County").facts.county == "Blair"
    assert ask("I live near Altoona").facts.county is None


def test_document_value_can_be_restated_but_not_changed(live, monkeypatch):
    from app.demo.personas import PERSONAS

    docs = list(PERSONAS[0].documents)  # pay stub: 61.75 hours, $1,144
    start = Facts(age=34, monthly_work_hours=61.75, monthly_earned_income=1144)
    model_says(monkeypatch, "Thanks.", {"monthly_work_hours": 62, "monthly_earned_income": 1900})
    res = ask("ok", start, documents=docs)
    assert res.facts.monthly_work_hours == 61.75  # restated (rounded): ours is kept
    assert res.facts.monthly_earned_income == 1144  # changed: held, the document value stays
    assert [(p.field, p.value) for p in res.pending_facts] == [("monthly_earned_income", 1900)]


@pytest.mark.parametrize(
    "update",
    [
        {"monthly_work_hours": 5000},
        {"monthly_work_hours": -3},
        {"monthly_work_hours": "lots"},
        {"age": 30.5},
        {"is_eligible": True},
        {"programs": ["snap"]},
        {"school_enrollment_level": "double_time"},
        {"medically_frail": "maybe"},
    ],
)
def test_unusable_values_are_rejected_and_the_turn_goes_on(live, monkeypatch, update):
    model_says(monkeypatch, "Thanks. Are you in school?", update)
    start = Facts(age=30)
    res = ask("I work 5000 hours, age 30.5", start)
    assert res.facts == start and res.pending_facts == []
    assert res.guard.facts_rejected == 1 and res.reply == "Thanks. Are you in school?"


# ---------- yes/no and choices ----------


def test_yes_to_a_scripted_question_is_applied(live, monkeypatch):
    from app.ai.interview import phrase
    from app.schemas import Lang

    model_says(monkeypatch, "Gracias. ¿Estudia ahora?", {"medically_frail": True})
    res = ask("Sí", question=phrase("medically_frail", Lang.es), lang=Lang.es)
    assert res.facts.medically_frail is True and res.pending_facts == []


def test_flipped_answer_is_held(live, monkeypatch):
    from app.ai.interview import phrase
    from app.schemas import Lang

    model_says(monkeypatch, "Thanks.", {"caregiver_of_disabled_person": True})
    res = ask("No", question=phrase("caregiver_of_disabled_person", Lang.en))
    assert res.facts.caregiver_of_disabled_person is None
    assert medicaid(res.facts) == Status.needs_info
    assert [(p.field, p.value, p.reason) for p in res.pending_facts] == [
        ("caregiver_of_disabled_person", True, "differs_from_answer")
    ]


def test_yes_to_the_models_own_wording_is_held(live, monkeypatch):
    # We cannot tell in Python which fact a free-form question was about, so the person confirms.
    model_says(monkeypatch, "Thanks.", {"has_disability": True})
    res = ask("yes", question="And has anyone ever told you that you might have a disability?")
    assert res.facts.has_disability is None and res.pending_facts[0].reason == "answer_unclear"


def test_confirmed_fact_comes_back_as_a_fact(live, monkeypatch):
    """After the tap, the app sends the value in `facts`. It is then the person's, and stays."""
    model_says(monkeypatch, "Thanks.", {"has_disability": True})
    res = ask("ok", Facts(age=30, has_disability=True))
    assert res.facts.has_disability is True and res.pending_facts == []


# ---------- the allowed set and the report ----------


def test_held_number_is_not_in_the_allowed_set(live, monkeypatch):
    model_says(
        monkeypatch,
        "Thanks, I noted 120 hours a month. Are you in school?",
        {"monthly_work_hours": 120},
    )
    res = ask("I work at a diner sometimes")
    assert "120" not in res.reply and res.guard.fallback_used
    assert res.guard.rejected == ["120 hours"] and res.guard.checked == 2
    assert [p.field for p in res.pending_facts] == ["monthly_work_hours"]  # survives the fallback


def test_report_counts_each_bucket(live, monkeypatch):
    model_says(
        monkeypatch,
        "Thanks.",
        {"monthly_work_hours": 62, "monthly_earned_income": 1900, "age": 400},
    )
    g = ask("I work 62 hours a month").guard
    assert (g.facts_accepted, g.facts_held, g.facts_rejected) == (1, 1, 1)


def test_held_facts_are_logged_without_values(live, monkeypatch, caplog):
    model_says(monkeypatch, "Thanks.", {"monthly_earned_income": 1900})
    with caplog.at_level("WARNING", logger="app.ai.guard"):
        ask("I work at a diner")
    assert "guard.facts_not_applied" in caplog.text and "monthly_earned_income" in caplog.text
    assert "1900" not in caplog.text


# ---------- outcome claims never reach the screen ----------


@pytest.mark.parametrize(
    "reply",
    [
        "Good news, you are exempt!",
        "Good news: you’re exempt.",  # typographic apostrophe, which models write
        "That means you are now exempt.",
        "You do not qualify, sorry.",
        "It looks like you are not eligible.",
        "With those hours you meet the work requirement.",
        "Don't worry, you won't lose your coverage.",
        "Entonces usted no califica.",
        "Usted está probablemente exenta.",
        "Con esas horas cumple con el requisito.",
    ],
)
def test_outcome_claims_are_replaced_on_screen(live, monkeypatch, reply):
    model_says(monkeypatch, reply, {})
    res = run_interview(InterviewRequest(messages=[], facts=Facts()))
    assert res.reply != reply and res.reply.endswith("?")


def test_outcome_gate_covers_the_repair_draft_too(live, monkeypatch):
    """The second draft (after a number is rejected) passes the same gate before it is shown."""
    from app.ai import guard

    replies = ["Your deadline is Mar 3, 2027. OK?", "Thanks. You are exempt, by the way?"]
    calls: list = []

    def fake(*a, **k):
        calls.append(k)
        return {"reply": replies[len(calls) - 1], "facts_update": {}, "done": False}

    monkeypatch.setattr(llm, "structured", fake)
    res = run_interview(InterviewRequest(messages=[], facts=Facts()))
    assert len(calls) == 2 and not guard.states_outcome(res.reply) and "Mar 3" not in res.reply


def test_scripted_wording_never_trips_the_outcome_gate():
    from app.ai import guard
    from app.ai import interview as iv
    from app.schemas import Lang

    texts = iv._trusted_texts() + [t for d in (iv.NOTED_HOURS, iv.NOTED_MONEY, iv.KNOWN_WORK,
                                               iv.KNOWN_DEADLINE) for t in d.values()]  # fmt: skip
    texts += [c for f in iv.QUESTIONS for lang in Lang for c in iv.answer_choices(f, lang)]
    assert [t for t in texts if guard.states_outcome(t)] == []


# ---------- the scripted (demo) interviewer is unchanged ----------


def test_demo_path_makes_no_proposals_and_matches_the_script(monkeypatch):
    from app.ai.interview import phrase, scripted_turn
    from app.schemas import Lang

    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("GUARD_TAMPER", raising=False)
    get_settings.cache_clear()

    def boom(*a, **k):
        raise AssertionError("demo mode must not call the model")

    monkeypatch.setattr(llm, "structured", boom)
    try:
        for said, field in [
            ("about 20 a week", "monthly_work_hours"),
            ("Yes", "caregiver_of_disabled_person"),
            ("No", "medically_frail"),
            ("I do not know", "has_disability"),
        ]:
            req = InterviewRequest(
                messages=[
                    ChatMessage(role="assistant", content=phrase(field, Lang.en)),
                    ChatMessage(role="user", content=said),
                ],
                facts=Facts(age=30),
            )
            res, script = run_interview(req), scripted_turn(req)
            assert (res.reply, res.facts, res.done, res.field, res.choices, res.progress) == (
                script.reply, script.facts, script.done, script.field, script.choices,
                script.progress,
            )  # fmt: skip
            assert res.pending_facts == []
            g = res.guard
            assert (g.facts_accepted, g.facts_held, g.facts_rejected) == (0, 0, 0)
        # the script still reads a weekly answer itself
        assert run_interview(
            InterviewRequest(
                messages=[
                    ChatMessage(role="assistant", content=phrase("monthly_work_hours", Lang.en)),
                    ChatMessage(role="user", content="about 20 a week"),
                ],
                facts=Facts(age=30),
            )
        ).facts.monthly_work_hours == 86.6
    finally:
        get_settings.cache_clear()


# ---------- the replay eval ----------


def test_replay_eval_has_no_invented_fact_in_the_engine():
    from evals import run_interview_grounding as ev

    rows = ev.run()
    assert len(rows) >= 20
    assert sum(r.leaked for r in rows) == 0
    assert [r.case.id for r in rows if r.wrong] == []
    assert sum(r.leaked_before for r in rows) > 0  # the same cases do show the old bug
