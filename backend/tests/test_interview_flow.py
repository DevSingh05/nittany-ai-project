"""The demo interview behaves like a short conversation driven by the rules engine's missing facts.

Every persona is walked through the real /api/interview route in DEMO_MODE, answering from what is
true for that person (quick replies, so the buttons are exercised too). The final facts are then
checked against /api/evaluate.
"""

import pytest
from fastapi.testclient import TestClient

from app.ai.interview import (
    DEMO_ORDER,
    MAX_QUESTIONS,
    QUESTIONS,
    VARIANTS,
    engine_missing,
    parse_answer,
    phrase,
    pool,
)
from app.config import get_settings
from app.demo.personas import ALL_PERSONAS as PERSONAS
from app.main import app
from app.rules.engine import evaluate
from app.schemas import Facts, Lang, Program

client = TestClient(app)

PERSONA_IDS = [p.id for p in PERSONAS]
LEVEL_INDEX = {"full_time": 0, "half_time": 1, "less_than_half_time": 2}


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("GUARD_TAMPER", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def start_facts(persona) -> dict:
    """What the app knows before the first question: who they are, plus what their documents say."""
    f = Facts(age=persona.facts.age, county=persona.facts.county, programs=persona.facts.programs)
    for doc in persona.documents:
        update = doc.facts_update.model_dump(exclude_none=True)
        programs = update.pop("programs", None) or []
        f = f.model_copy(update=update)
        f = f.model_copy(update={"programs": list(dict.fromkeys([*f.programs, *programs]))})
    return f.model_dump(mode="json")


def answer_for(persona, step: dict) -> str:
    """The quick reply a person would tap. Unknown facts get the last choice (I do not know)."""
    field, choices = step["field"], step["choices"]
    truth = getattr(persona.facts, field)
    if truth is None:
        return choices[-1]
    if isinstance(truth, bool):
        return choices[0] if truth else choices[1]
    if field == "school_enrollment_level":
        return choices[LEVEL_INDEX[truth]]
    return str(int(truth)) if truth == int(truth) else str(truth)


def walk(persona, lang: str = "en") -> tuple[list[dict], dict]:
    messages: list[dict] = []
    facts = start_facts(persona)
    steps: list[dict] = []
    for _ in range(MAX_QUESTIONS + 3):
        body = client.post(
            "/api/interview", json={"messages": messages, "facts": facts, "lang": lang}
        ).json()
        facts = body["facts"]
        messages.append({"role": "assistant", "content": body["reply"]})
        steps.append(body)
        if body["done"]:
            return steps, facts
        messages.append({"role": "user", "content": answer_for(persona, body)})
    raise AssertionError("the interview did not finish")


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("persona", PERSONAS, ids=PERSONA_IDS)
def test_persona_walk(demo, persona, lang):
    steps, facts = walk(persona, lang)
    questions = [s for s in steps if not s["done"]]
    fields = [s["field"] for s in questions]

    # The provenance guard let every reply through untouched.
    assert all(s["guard"]["rejected"] == [] and not s["guard"]["fallback_used"] for s in steps)

    # Short, and no question repeats.
    assert len(questions) <= MAX_QUESTIONS
    assert len(fields) == len(set(fields)), fields
    assert all("?" in s["reply"] for s in questions)

    # One plain question per reply, never a wall of text.
    assert all(s["reply"].count("?") == 1 and len(s["reply"]) < 220 for s in questions)

    # The progress hint counts up and never claims fewer questions than were asked.
    for i, s in enumerate(questions, start=1):
        assert s["progress"]["asked"] == i
        assert s["progress"]["total"] >= i
        assert s["progress"]["total"] <= MAX_QUESTIONS
    assert steps[-1]["progress"] is None and steps[-1]["choices"] == []

    # Answers are stored as given, and what the person did not know stays unknown.
    for field in fields:
        truth = getattr(persona.facts, field)
        got = facts[field]
        if truth is None:
            assert got is None, f"{field} was guessed"
        elif isinstance(truth, bool | str):
            assert got == truth
        else:
            assert got == pytest.approx(truth)

    # The verdict is the rules engine's verdict on exactly these facts.
    res = client.post("/api/evaluate", json={"facts": facts}).json()
    direct = evaluate(Facts.model_validate(facts))
    assert [(r["program"], r["status"]) for r in res["results"]] == [
        (r.program.value, r.status.value) for r in direct.results
    ]
    # Finished means the engine can decide, or what is left is unknown to the person or cut off.
    if steps[-1]["reply"] and engine_missing(Facts.model_validate(facts)):
        assert len(questions) == MAX_QUESTIONS or any(
            getattr(persona.facts, f) is None for f in fields
        )


EXPECTED = {
    # id: (medicaid status, most questions the walk may take)
    "maria": ("compliant", 1),
    "james": ("exempt", 1),
    "jordan": ("compliant", 2),
    "keisha": ("exempt", 4),
    "marcus": ("exempt", 7),
    "luis": ("compliant", 3),
    # Sam is asked about household income and TANF since issue #84 (both now decide Medicaid).
    "sam": ("needs_info", 12),
}


@pytest.mark.parametrize("pid", EXPECTED)
def test_persona_paths(demo, pid):
    persona = next(p for p in PERSONAS if p.id == pid)
    steps, facts = walk(persona)
    status, most = EXPECTED[pid]
    medicaid = next(
        r for r in evaluate(Facts.model_validate(facts)).results if r.program.value == "medicaid"
    )
    assert medicaid.status.value == status
    assert len([s for s in steps if not s["done"]]) <= most


def test_new_parent_ends_the_medicaid_questions(demo):
    keisha = next(p for p in PERSONAS if p.id == "keisha")
    steps, facts = walk(keisha)
    fields = [s["field"] for s in steps if not s["done"]]
    assert fields[-1] == "parent_of_child_under_14" and facts["parent_of_child_under_14"] is True
    assert "medically_frail" not in fields and "in_sud_treatment" not in fields


def test_hours_below_80_lead_to_an_income_question(demo):
    luis = next(p for p in PERSONAS if p.id == "luis")
    steps, _ = walk(luis)
    fields = [s["field"] for s in steps if not s["done"]]
    assert fields[:2] == ["monthly_work_hours", "monthly_earned_income"]


def test_unknown_stays_unknown_and_is_not_asked_again(demo):
    sam = next(p for p in PERSONAS if p.id == "sam")
    steps, facts = walk(sam)
    fields = [s["field"] for s in steps if not s["done"]]
    assert "has_disability" in fields and facts["has_disability"] is None
    assert steps[-1]["done"] and "stays unknown" in steps[-1]["reply"]
    assert (
        next(
            r
            for r in evaluate(Facts.model_validate(facts)).results
            if r.program == Program.medicaid
        ).status.value
        == "needs_info"
    )


def test_student_answer_leads_to_student_questions(demo):
    facts = Facts(
        age=22,
        programs=[Program.medicaid, Program.snap],
        monthly_work_hours=10,
        monthly_earned_income=120,
        parent_of_child_under_14=False,
        caregiver_of_disabled_person=False,
        medically_frail=False,
        has_disability=False,
        in_sud_treatment=False,
    ).model_dump(mode="json")
    body = client.post("/api/interview", json={"messages": [], "facts": facts}).json()
    messages: list[dict] = []
    seen: list[str] = []
    for _ in range(MAX_QUESTIONS):
        if body["done"]:
            break
        seen.append(body["field"])
        answer = {"school_enrollment_level": "Half-time"}.get(body["field"], "Yes")
        messages += [
            {"role": "assistant", "content": body["reply"]},
            {"role": "user", "content": answer},
        ]
        body = client.post(
            "/api/interview", json={"messages": messages, "facts": body["facts"]}
        ).json()
    assert seen[0] == "enrolled_in_school"
    assert "school_enrollment_level" in seen and "higher_education_student" in seen
    assert len(seen) == len(set(seen))
    assert body["done"] is True


def test_free_text_can_change_the_path(demo):
    facts = Facts(age=51).model_dump(mode="json")
    first = client.post("/api/interview", json={"messages": [], "facts": facts}).json()
    assert first["field"] == "monthly_work_hours"
    body = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": first["reply"]},
                {"role": "user", "content": "I take care of my mother, she has dementia"},
            ],
            "facts": first["facts"],
        },
    ).json()
    assert body["facts"]["caregiver_of_disabled_person"] is True
    assert body["done"] is True  # the engine now has enough
    assert body["facts"]["monthly_work_hours"] is None  # and nothing was invented


def test_hours_per_week_are_turned_into_a_month(demo):
    assert parse_answer("number", "about 20 hours a week", "monthly_work_hours") == pytest.approx(
        86.6
    )
    assert parse_answer("number", "62", "monthly_work_hours") == 62
    assert parse_answer("number", "5 meals a week", "meal_plan_meals_per_week") == 5


@pytest.mark.parametrize(
    "text",
    ["I do not know", "Not sure", "I don't know", "No lo sé", "No sé", "no estoy seguro"],
)
def test_do_not_know_variants_stay_unknown(text):
    for kind in ("bool", "number", "level", "work_study"):
        assert parse_answer(kind, text) is None


def test_wording_is_deterministic_and_varies_by_question():
    for lang in Lang:
        assert [phrase(f, lang) for f in QUESTIONS] == [phrase(f, lang) for f in QUESTIONS]
    chosen = [phrase(f, Lang.en) == QUESTIONS[f][Lang.en] for f in VARIANTS]
    assert any(chosen) and not all(chosen)  # a mix of main and alternate wording
    for f in VARIANTS:
        for lang in Lang:
            options = pool(f, lang)
            assert len(options) == len(set(options)) >= 2
            # no phrasing sits inside another, so a reply maps back to one question
            assert not any(a in b for a in options for b in options if a is not b)


def test_phrasings_do_not_collide_across_questions():
    every = [(f, t) for f in QUESTIONS for lang in Lang for t in pool(f, lang)]
    for f, t in every:
        assert not any(t in other for g, other in every if g != f and other != t)


def test_demo_order_only_names_asked_fields():
    assert set(DEMO_ORDER) <= set(QUESTIONS)


def test_same_request_gives_the_same_reply(demo):
    facts = Facts(age=40).model_dump(mode="json")
    a = client.post("/api/interview", json={"messages": [], "facts": facts}).json()
    b = client.post("/api/interview", json={"messages": [], "facts": facts}).json()
    assert a == b


def test_tamper_still_caught_on_a_question(demo, monkeypatch):
    monkeypatch.setenv("GUARD_TAMPER", "true")
    get_settings.cache_clear()
    facts = Facts(age=40).model_dump(mode="json")
    body = client.post("/api/interview", json={"messages": [], "facts": facts}).json()
    assert body["guard"]["tampered"] and body["guard"]["fallback_used"]
    assert body["field"] == "monthly_work_hours" and body["choices"]


def test_offline_copy_is_in_step_with_the_backend():
    from app.ai.interview_export import TARGET, render

    assert TARGET.read_text(encoding="utf-8") == render(), (
        "run `python -m app.ai.interview_export` from backend/ to refresh frontend/lib/interview-copy.ts"
    )
