"""Provenance guard tests: extraction, normalization, interview wiring, tamper, repair, packet."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.ai import guard, llm
from app.config import get_settings
from app.demo.personas import PERSONAS
from app.main import app
from app.rules.engine import evaluate
from app.schemas import ExtractedDocument, Facts, InterviewRequest, PacketRequest

client = TestClient(app)
MARIA, JAMES, PRIYA, JORDAN = PERSONAS[:4]


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    monkeypatch.delenv("GUARD_TAMPER", raising=False)
    get_settings.cache_clear()

    def boom(*a, **k):
        raise AssertionError("demo mode must not call the model")

    monkeypatch.setattr(llm, "structured", boom)
    yield
    get_settings.cache_clear()


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    monkeypatch.delenv("GUARD_TAMPER", raising=False)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def kinds(text: str) -> list[tuple[str, object]]:
    return [(q.kind, q.value) for q in guard.extract_quantities(text)]


# ---------- extraction + normalization ----------


@pytest.mark.parametrize(
    "text",
    ["Feb 4 2027", "Feb 4, 2027", "February 4th, 2027", "2027-02-04", "2/4/2027", "02/04/27",
     "4 de febrero de 2027"],
)  # fmt: skip
def test_date_formats_normalize(text):
    assert kinds(text) == [("date", date(2027, 2, 4))]


def test_quantities_of_every_kind():
    text = (
        "You earn $1,150 a month, work 62 hours, have 30 days, a 100% rating, see MA-EX-CAREGIVER."
    )
    assert kinds(text) == [
        ("money", 1150.0),
        ("hours", 62.0),
        ("days", 30.0),
        ("pct", 100.0),
        ("rule", "MA-EX-CAREGIVER"),
    ]


def test_date_ranges_and_month_day():
    assert kinds("Dec 14-27, 2026") == [("date", date(2026, 12, 14)), ("date", date(2026, 12, 27))]
    assert kinds("Jan 11 to May 7, 2027") == [("monthday", (1, 11)), ("date", date(2027, 5, 7))]


def test_list_markers_and_ordinals_ignored():
    text = "1. First, do you have 2 kids? 2) Is the child 13 or younger? One more question."
    assert kinds(text) == []


def test_number_words_with_units():
    assert kinds("eighty hours and thirty days") == [("hours", 80.0), ("days", 30.0)]


@pytest.mark.parametrize(
    "text",
    ["$1,150", "1150 dollars", "$1150.00", "62 hours", "62.0 hours", "61.8 hours",
     "Dec 31 2026", "2026-12-31", "80 hours", "$580", "MA-CE-INCOME"],
)  # fmt: skip
def test_allowed_matches_after_normalization(text):
    allowed = guard.build_allowed(MARIA.facts, documents=MARIA.documents)
    assert guard.check(text, allowed).ok, text


@pytest.mark.parametrize("text", ["$1,950", "97 hours", "Mar 3, 2027", "MA-EX-MADE-UP", "45%"])
def test_unknown_quantities_rejected(text):
    allowed = guard.build_allowed(MARIA.facts, documents=MARIA.documents)
    assert guard.check(text, allowed).rejected == [text]


def test_user_words_and_weekly_conversion_allowed():
    allowed = guard.build_allowed(Facts(), user_texts=["I work 15 a week"])
    assert guard.check("So about 65 hours a month, or 15 hours a week.", allowed).ok


def test_pass_case_counts_checked():
    allowed = guard.build_allowed(MARIA.facts)
    res = guard.check("You work about 62 hours and earn $1,150. Deadline: Dec 31, 2026.", allowed)
    assert res.ok and res.checked == 3


# ---------- interview wiring ----------


def _first_turn(persona, **kw) -> dict:
    missing = [f for r in evaluate(persona.facts).results for f in r.missing_facts]
    body = {
        "messages": [],
        "facts": persona.facts.model_dump(mode="json"),
        "missing_facts": missing,
        "documents": [d.model_dump(mode="json") for d in persona.documents],
        **kw,
    }
    res = client.post("/api/interview", json=body)
    assert res.status_code == 200
    return res.json()


@pytest.mark.parametrize("persona", PERSONAS, ids=lambda p: p.id)
def test_persona_interview_has_zero_rejections(demo, persona):
    body = _first_turn(persona)
    g = body["guard"]
    assert g["rejected"] == [] and not g["fallback_used"] and not g["tampered"]
    assert g["checked"] == g["verified"]


def test_tampered_number_is_caught_and_falls_back(demo, monkeypatch):
    clean = _first_turn(MARIA)
    monkeypatch.setenv("GUARD_TAMPER", "true")
    get_settings.cache_clear()
    body = _first_turn(MARIA)
    g = body["guard"]
    assert g["tampered"] and g["fallback_used"] and len(g["rejected"]) == 1
    assert g["rejected"][0] not in clean["reply"]
    assert g["rejected"][0] not in body["reply"]
    assert body["done"] == clean["done"]


def test_tamper_env_switch(demo, monkeypatch):
    monkeypatch.setenv("GUARD_TAMPER", "true")
    get_settings.cache_clear()
    body = _first_turn(PRIYA)
    assert body["guard"]["fallback_used"] and body["reply"].startswith("Hi!")
    assert "Work-Study" in body["reply"]


def test_caller_cannot_turn_tamper_on(demo):
    """`tamper` is not a request field. Sending it changes nothing: only GUARD_TAMPER does."""
    assert "tamper" not in InterviewRequest.model_fields
    clean = _first_turn(MARIA)
    body = _first_turn(MARIA, tamper=True)
    assert body == clean
    assert not body["guard"]["tampered"] and not body["guard"]["fallback_used"]
    schema = client.get("/openapi.json").json()["components"]["schemas"]["InterviewRequest"]
    assert "tamper" not in schema["properties"]


def test_tamper_without_numbers_injects_a_date():
    allowed = guard.build_allowed(Facts())
    out = guard.tamper("Are you in school right now?", allowed)
    assert not guard.check(out, allowed).ok


def test_repair_succeeds_on_second_try(live, monkeypatch):
    calls: list = []
    replies = [
        "You earn $9,999 a month. Are you in school?",
        "Thanks. You earn $1,150 a month. Are you in school?",
    ]

    def fake(*a, **k):
        calls.append(k)
        return {"reply": replies[len(calls) - 1], "facts_update": {}, "done": False}

    monkeypatch.setattr(llm, "structured", fake)
    req = InterviewRequest(messages=[], facts=Facts(monthly_earned_income=1150))
    from app.ai.interview import run_interview

    res = run_interview(req)
    assert len(calls) == 2 and '"$9,999"' in calls[1]["system"]
    assert res.reply == replies[1]
    assert res.guard.repaired and not res.guard.fallback_used
    assert res.guard.rejected == ["$9,999"] and res.guard.verified == 1


def test_live_repair_fails_then_template(live, monkeypatch):
    monkeypatch.setattr(
        llm,
        "structured",
        lambda *a, **k: {
            "reply": "Your deadline is Mar 3, 2027. OK?",
            "facts_update": {},
            "done": False,
        },
    )
    from app.ai.interview import run_interview

    res = run_interview(InterviewRequest(messages=[], facts=Facts()))
    assert res.guard.fallback_used and "Mar 3" not in res.reply and res.reply.endswith("?")


# ---------- packet + schema ----------


def test_packet_document_summary_is_guarded():
    from app.services.packet import S, safe_summary

    doc = MARIA.documents[0]
    bad = doc.model_copy(update={"summary": "Pay statement: 99 hours and $4,000 gross."})
    req = PacketRequest(facts=MARIA.facts, results=evaluate(MARIA.facts).results, documents=[doc])
    assert safe_summary(doc, req, req.lang) == doc.summary
    assert safe_summary(bad, req, req.lang) == S["summary_unverified"][req.lang]


def test_needs_confirmation_from_field_confidence():
    doc = ExtractedDocument(
        doc_type="paystub",
        summary="x",
        facts_update=Facts(),
        confidence=0.9,
        field_confidence={"period_hours": 0.6, "employer": 0.95},
    )
    assert doc.needs_confirmation == ["period_hours"]
    assert any(d.needs_confirmation for p in PERSONAS for d in p.documents)


def test_evaluate_says_rules_engine_decided():
    body = client.post("/api/evaluate", json={"facts": JAMES.facts.model_dump(mode="json")}).json()
    assert body["decided_by"] == "rules-engine"
    assert "MA-EX-CAREGIVER" in body["decision_note"] and "not by AI" in body["decision_note"]
