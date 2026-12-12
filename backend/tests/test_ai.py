"""AI layer tests: extract, interview, packet, personas. app.ai.llm is mocked; no network."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.ai import llm
from app.ai.interview import open_questions, parse_answer, phrase
from app.config import get_settings
from app.demo.personas import PERSONAS
from app.main import app
from app.schemas import Facts, Lang, Program, ProgramResult, RuleHit, Status

client = TestClient(app)
REPO = Path(__file__).resolve().parents[2]
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
PDF = b"%PDF-1.7\n" + b"\x00" * 64


@pytest.fixture
def live(monkeypatch):
    """Non-demo mode. Any un-mocked model call fails loudly."""
    monkeypatch.setenv("DEMO_MODE", "false")
    get_settings.cache_clear()

    def boom(*a, **k):
        raise AssertionError("unexpected model call")

    monkeypatch.setattr(llm, "structured", boom)
    yield
    get_settings.cache_clear()


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    get_settings.cache_clear()

    def boom(*a, **k):
        raise AssertionError("demo mode must not call the model")

    monkeypatch.setattr(llm, "structured", boom)
    monkeypatch.setattr(llm, "get_client", boom)
    yield
    get_settings.cache_clear()


def mock_structured(monkeypatch, result: Any, calls: list | None = None):
    def fake(*args, **kwargs):
        if calls is not None:
            calls.append((args, kwargs))
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(llm, "structured", fake)


def upload(name: str, data: bytes = PNG, ctype: str = "image/png"):
    return client.post("/api/documents/extract", files={"file": (name, data, ctype)})


# ---------- extract ----------


@pytest.mark.parametrize(
    "bad",
    [
        {"doc_type": "banana", "summary": "x", "fields": [], "facts_update": {}, "confidence": 1},
        {"doc_type": "paystub", "facts_update": {"age": "not a number"}, "confidence": 0.9},
        ["not", "a", "dict"],
        {"doc_type": "dhs_notice", "confidence": "high"},
    ],
)
def test_extract_bad_model_output_falls_back(live, monkeypatch, bad):
    mock_structured(monkeypatch, bad)
    res = upload("x.png")
    assert res.status_code == 200
    body = res.json()
    assert body["doc_type"] == "other"
    assert body["confidence"] <= 0.2
    assert body["filename"] == "x.png"


def test_extract_model_error_falls_back(live, monkeypatch):
    mock_structured(monkeypatch, llm.LLMError("refused"))
    body = upload("x.png").json()
    assert body["doc_type"] == "other" and body["confidence"] <= 0.2


def test_extract_paystub_converts_to_monthly(live, monkeypatch):
    calls: list = []
    mock_structured(
        monkeypatch,
        {
            "doc_type": "paystub",
            "summary": "Pay stub from TidyNow for two weeks.",
            "fields": [{"name": "employer", "value": "TidyNow"}],
            "facts_update": {"monthly_work_hours": 999},  # ignored in favor of our math
            "paystub": {
                "pay_frequency": "biweekly",
                "period_hours": 28.5,
                "period_gross_pay": 528.0,
            },
            "confidence": 0.9,
        },
        calls,
    )
    body = upload("stub.png").json()
    assert body["doc_type"] == "paystub"
    assert body["facts_update"]["monthly_work_hours"] == pytest.approx(61.75)
    assert body["facts_update"]["monthly_earned_income"] == pytest.approx(1144.0)
    assert "26 / 12" in body["summary"]
    assert body["fields"]["employer"] == "TidyNow"
    # image went to the model as a base64 image block
    content = calls[0][0][0]
    assert content[0]["type"] == "image" and content[0]["source"]["media_type"] == "image/png"


def test_extract_paystub_from_period_dates(live, monkeypatch):
    mock_structured(
        monkeypatch,
        {
            "doc_type": "paystub",
            "summary": "Weekly stub.",
            "fields": [],
            "facts_update": {},
            "paystub": {
                "period_start": "2027-01-04",
                "period_end": "2027-01-10",
                "period_hours": 10,
                "period_gross_pay": 100,
            },
            "confidence": 0.8,
        },
    )
    fu = upload("stub.png").json()["facts_update"]
    assert fu["monthly_work_hours"] == pytest.approx(43.48, abs=0.01)


def test_extract_pdf_uses_document_block(live, monkeypatch):
    calls: list = []
    mock_structured(
        monkeypatch,
        {
            "doc_type": "dhs_notice",
            "summary": "A DHS notice.",
            "fields": [{"name": "case_number", "value": "123"}],
            "facts_update": {"notice_date": "2027-01-08", "county": "Clinton"},
            "confidence": 0.95,
        },
        calls,
    )
    body = upload("notice.pdf", PDF, "application/pdf").json()
    assert body["doc_type"] == "dhs_notice"
    assert body["facts_update"]["notice_date"] == "2027-01-08"
    assert calls[0][0][0][0]["type"] == "document"


def test_extract_rejects_unsupported_file(live):
    assert upload("notes.txt", b"hello", "text/plain").status_code == 415


# ---------- llm.structured with a fake client ----------


def _fake_client(text: str, stop_reason: str = "end_turn"):
    msg = SimpleNamespace(
        content=[SimpleNamespace(type="text", text=text)], stop_reason=stop_reason
    )
    create = lambda **kw: msg
    return SimpleNamespace(
        beta=SimpleNamespace(messages=SimpleNamespace(create=create)),
        messages=SimpleNamespace(create=create),
    )


def test_llm_structured_parses_json(monkeypatch):
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client('```json\n{"a": 1}\n```'))
    assert llm.structured("hi", schema={"type": "object"}) == {"a": 1}


@pytest.mark.parametrize(
    ("text", "stop"), [("not json", "end_turn"), ('{"a": 1}', "refusal"), ("{", "max_tokens")]
)
def test_llm_structured_raises_on_bad_output(monkeypatch, text, stop):
    monkeypatch.setattr(llm, "get_client", lambda: _fake_client(text, stop))
    with pytest.raises(llm.LLMError):
        llm.structured("hi", schema={"type": "object"})


# ---------- interview ----------


def test_interview_updates_facts(live, monkeypatch):
    calls: list = []
    mock_structured(
        monkeypatch,
        {
            "reply": "Thanks for telling me. Are you in school right now?",
            "facts_update": {"monthly_work_hours": 20, "age": None},
            "done": False,
        },
        calls,
    )
    res = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": "How many hours do you work?"},
                {"role": "user", "content": "About 20 a month"},
            ],
            "facts": {"age": 30},
            "lang": "en",
        },
    )
    body = res.json()
    assert res.status_code == 200
    assert body["facts"]["monthly_work_hours"] == 20
    assert body["facts"]["age"] == 30  # null in update does not erase a known fact
    assert body["done"] is False
    kwargs = calls[0][1]
    assert "ONE question" in kwargs["system"] and "English" in kwargs["system"]
    msgs = kwargs["messages"]
    assert msgs[0]["role"] == "user" and msgs[-1]["role"] == "user"


def test_interview_spanish_prompt(live, monkeypatch):
    calls: list = []
    mock_structured(
        monkeypatch, {"reply": "¿Estudia ahora?", "facts_update": {}, "done": False}, calls
    )
    body = client.post("/api/interview", json={"messages": [], "facts": {}, "lang": "es"}).json()
    assert body["reply"] == "¿Estudia ahora?"
    assert "Spanish" in calls[0][1]["system"]


def test_interview_never_states_eligibility(live, monkeypatch):
    mock_structured(
        monkeypatch,
        {"reply": "Good news, you are exempt!", "facts_update": {}, "done": False},
    )
    body = client.post("/api/interview", json={"messages": [], "facts": {}, "lang": "en"}).json()
    assert "exempt" not in body["reply"].lower()
    assert body["reply"].endswith("?")


def test_interview_done_when_exemption_found(live, monkeypatch):
    mock_structured(
        monkeypatch,
        {
            "reply": "Thank you. That's all I need.",
            "facts_update": {"caregiver_of_disabled_person": True},
            "done": False,
        },
    )
    question = "Do you look after a family member who has a disability or a serious illness?"
    body = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": f"Thanks. {question}"},
                {"role": "user", "content": "Yes, I care for my mom"},
            ],
            "facts": {"age": 51},
        },
    ).json()
    # The answer parser reads the same yes from the person's words, so the fact is applied.
    assert body["facts"]["caregiver_of_disabled_person"] is True
    assert body["done"] is True
    assert body["pending_facts"] == [] and body["guard"]["facts_accepted"] == 1


def test_interview_exemption_without_a_clear_answer_waits_for_the_person(live, monkeypatch):
    """Issue #80: a yes/no the model inferred from loose wording is held, not applied."""
    mock_structured(
        monkeypatch,
        {
            "reply": "Thank you. That's all I need.",
            "facts_update": {"caregiver_of_disabled_person": True},
            "done": False,
        },
    )
    body = client.post(
        "/api/interview",
        json={"messages": [{"role": "user", "content": "I care for my mom"}], "facts": {"age": 51}},
    ).json()
    assert body["facts"]["caregiver_of_disabled_person"] is None
    assert body["done"] is False
    assert body["pending_facts"] == [
        {"field": "caregiver_of_disabled_person", "value": True, "reason": "answer_unclear"}
    ]


def test_interview_model_failure_uses_script(live, monkeypatch):
    mock_structured(monkeypatch, llm.LLMError("boom"))
    body = client.post("/api/interview", json={"messages": [], "facts": {}}).json()
    assert body["done"] is False and body["reply"].endswith("?")


def test_open_questions_priority():
    q = open_questions(Facts())
    assert q[0] == "caregiver_of_disabled_person"
    assert (
        q.index("medically_frail") < q.index("enrolled_in_school") < q.index("monthly_work_hours")
    )
    assert open_questions(Facts(age=40, monthly_work_hours=90)) == []


# ---------- packet ----------


def _results() -> list[dict]:
    return [
        ProgramResult(
            program=Program.medicaid,
            status=Status.exempt,
            hits=[
                RuleHit(
                    rule_id="MA-EX-CAREGIVER",
                    title="Caregiver of a person with a disability",
                    met=True,
                    explanation="You care for someone with a disability \u2014 that\u2019s an exemption.",
                    citation_url="https://example.gov/rule",
                    evidence_needed=["Statement from the person's doctor", "Pay stubs"],
                )
            ],
            deadline="2027-02-08",
        ).model_dump(mode="json")
    ]


@pytest.mark.parametrize("lang", ["en", "es"])
def test_packet_pdf(live, lang):
    james = PERSONAS[1]
    res = client.post(
        "/api/packet",
        json={
            "facts": james.facts.model_dump(mode="json"),
            "results": _results(),
            "documents": [d.model_dump(mode="json") for d in james.documents],
            "lang": lang,
            "name": "José Núñez",
        },
    )
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert res.content.startswith(b"%PDF")
    assert len(res.content) > 2000


def test_packet_minimal_request(live):
    res = client.post("/api/packet", json={"facts": {}, "results": [], "lang": "es"})
    assert res.status_code == 200 and res.content.startswith(b"%PDF")


def test_packet_text_and_letter():
    from app.schemas import ExtractedDocument
    from app.services.packet import build_checklist, needs_clinician_letter

    results = [ProgramResult.model_validate(r) for r in _results()]
    docs = [ExtractedDocument.model_validate(d.model_dump()) for d in PERSONAS[1].documents]
    items = dict(build_checklist(results, docs))
    assert items["Statement from the person's doctor"] is True  # medical note uploaded
    assert items["Pay stubs"] is False
    assert needs_clinician_letter(PERSONAS[1].facts, results) == "caregiver"
    assert needs_clinician_letter(Facts(medically_frail=True), []) == "frail"
    assert needs_clinician_letter(Facts(), []) is None


# ---------- personas ----------


def test_personas(live):
    res = client.get("/api/personas")
    assert res.status_code == 200
    body = res.json()
    assert [p["id"] for p in body] == [
        "maria",
        "james",
        "priya",
        "jordan",
        "keisha",
        "marcus",
        "luis",
        "sam",
    ]
    counts = {p["id"]: len(p["documents"]) for p in body}
    assert counts == {
        "maria": 2,
        "james": 2,
        "priya": 3,
        "jordan": 2,
        "keisha": 0,
        "marcus": 0,
        "luis": 0,
        "sam": 0,
    }
    for p in body:
        assert p["facts"]["renewal_date"].startswith("2027")
        assert len(p["sample_files"]) == len(p["documents"])
        for path in p["sample_files"]:
            assert path.startswith("/demo-docs/")
            assert (REPO / "frontend" / "public" / path.lstrip("/")).is_file(), path


# ---------- demo mode: every endpoint, no network ----------


def test_demo_extract_matches_sample_bytes_not_filename(demo):
    docs = REPO / "frontend" / "public" / "demo-docs"
    body = upload("photo.png", (docs / "maria-paystub-2.png").read_bytes()).json()
    assert body["doc_type"] == "paystub" and body["demo"] is True
    assert body["facts_update"]["monthly_earned_income"] == pytest.approx(1155.92)
    # A sample's name on other bytes, or a keyword in the name, matches nothing (issue #82).
    for name in ("maria-paystub-2.png", "priya-enrollment-letter.png", "my_doctor_note.jpg"):
        other = upload(name).json()
        assert other["doc_type"] == "other" and other["demo"] is True


def test_demo_extract_generic(demo):
    body = upload("IMG_0001.png").json()
    assert body["doc_type"] == "other"
    assert body["filename"] == "IMG_0001.png"


def test_demo_interview_scripted_conversation(demo):
    messages: list[dict] = []
    facts: dict = {"age": 34}
    answers = iter(["62", "1150", "no", "no", "no", "no", "no", "no", "no", "no"])
    asked = 0
    for _ in range(15):
        body = client.post(
            "/api/interview", json={"messages": messages, "facts": facts, "lang": "en"}
        ).json()
        facts = body["facts"]
        messages.append({"role": "assistant", "content": body["reply"]})
        if body["done"]:
            break
        asked += 1
        messages.append({"role": "user", "content": next(answers)})
    assert body["done"] is True
    assert facts["monthly_work_hours"] == 62
    assert facts["monthly_earned_income"] == 1150  # 1,150 is over $580, so the engine can decide
    # Two questions decide the status. The third asks for the renewal month (issue #85): it
    # says which months count. "no" is not a month, so it stays unknown and is not asked again.
    assert asked == 3
    assert facts["renewal_month"] is None
    assert messages[0]["content"].startswith("Hi!")


def test_demo_interview_spanish_and_early_stop(demo):
    first = client.post("/api/interview", json={"messages": [], "facts": {}, "lang": "es"}).json()
    assert first["reply"].startswith("¡Hola!") and first["field"] == "age"
    second = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": first["reply"]},
                {"role": "user", "content": "51"},
            ],
            "facts": {},
            "lang": "es",
        },
    ).json()
    assert second["facts"]["age"] == 51 and second["field"] == "monthly_work_hours"
    third = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": second["reply"]},
                {"role": "user", "content": "Cuido a mi mamá que tiene demencia"},
            ],
            "facts": second["facts"],
            "lang": "es",
        },
    ).json()
    assert third["facts"]["caregiver_of_disabled_person"] is True
    assert third["done"] is True


def test_demo_packet_and_personas(demo):
    assert client.get("/api/personas").status_code == 200
    res = client.post("/api/packet", json={"facts": {}, "results": _results(), "lang": "en"})
    assert res.status_code == 200 and res.content.startswith(b"%PDF")


# ---------- targeted interview (missing_facts from /api/evaluate) ----------


def _priya_facts() -> dict:
    priya = next(p for p in PERSONAS if p.id == "priya")
    return priya.facts.model_dump(mode="json")


@pytest.mark.parametrize(
    "answer,expected",
    [
        ("yes", True),
        ("Yes, it's federal work-study", True),
        ("yes, work-study, not a regular job", True),
        ("Sí", True),
        ("¡Sí! Es estudio y trabajo", True),
        ("It's a work study job", True),
        ("no, just a regular job", False),
        ("No", False),
        ("not sure", None),
    ],
)
def test_parse_work_study(answer, expected):
    assert parse_answer("work_study", answer) is expected


def test_open_questions_missing_facts_first():
    q = open_questions(Facts(), priority=["work_study", "veteran", "medically_frail"])
    assert q[:2] == ["work_study", "medically_frail"]  # no question for veteran: skipped
    assert q.count("medically_frail") == 1
    # Asked first even when an exemption seems settled.
    assert open_questions(Facts(age=40, monthly_work_hours=90), priority=["work_study"]) == [
        "work_study"
    ]


@pytest.mark.parametrize("lang,answer", [("en", "yes"), ("es", "sí")])
def test_demo_interview_asks_missing_facts_first(demo, lang, answer):
    facts = _priya_facts()
    first = client.post(
        "/api/interview",
        json={"messages": [], "facts": facts, "lang": lang, "missing_facts": ["work_study"]},
    ).json()
    assert "Work-Study" in first["reply"] and first["done"] is False
    second = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": first["reply"]},
                {"role": "user", "content": answer},
            ],
            "facts": first["facts"],
            "lang": lang,
            "missing_facts": ["work_study"],
        },
    ).json()
    assert second["facts"]["work_study"] is True
    assert second["done"] is True


def test_demo_interview_without_missing_facts_still_asks_work_study_for_priya(demo):
    body = client.post("/api/interview", json={"messages": [], "facts": _priya_facts()}).json()
    assert "Work-Study" in body["reply"]


def test_live_interview_prompt_lists_missing_facts(live, monkeypatch):
    calls: list = []
    mock_structured(
        monkeypatch,
        {"reply": "Is your campus job Work-Study?", "facts_update": {}, "done": False},
        calls,
    )
    body = client.post(
        "/api/interview",
        json={"messages": [], "facts": _priya_facts(), "missing_facts": ["work_study"]},
    ).json()
    system = calls[0][1]["system"]
    assert "FIRST" in system and "work_study" in system
    # The prompt gives the model our exact wording, so a yes or no to it can be read in Python.
    assert phrase("work_study", Lang.en) in system
    assert body["done"] is False
    # The model reports the answer, and the answer parser reads the same yes: accepted.
    mock_structured(
        monkeypatch, {"reply": "Thanks!", "facts_update": {"work_study": True}, "done": True}
    )
    body = client.post(
        "/api/interview",
        json={
            "messages": [
                {"role": "assistant", "content": phrase("work_study", Lang.en)},
                {"role": "user", "content": "yes it is"},
            ],
            "facts": _priya_facts(),
            "missing_facts": ["work_study"],
        },
    ).json()
    assert body["facts"]["work_study"] is True and body["done"] is True


def test_live_interview_prompt_without_missing_facts_has_no_priority_note(live, monkeypatch):
    calls: list = []
    mock_structured(monkeypatch, {"reply": "Hi?", "facts_update": {}, "done": False}, calls)
    client.post("/api/interview", json={"messages": [], "facts": {}})
    assert "could not decide yet" not in calls[0][1]["system"]


def test_bad_model_output_is_logged_without_what_the_model_read(caplog):
    """The privacy page says the log holds no document text. pydantic's own error message
    quotes the bad value, so the log line names only the field and the kind of error."""
    from app.ai.extract import parse_model_output

    raw = {
        "doc_type": "paystub",
        "summary": "A pay stub.",
        "facts_update": {"age": "thirty four, JANE ROE, 123 Main St"},
        "confidence": 0.9,
    }
    with caplog.at_level("WARNING", logger="app.ai.extract"):
        doc = parse_model_output(raw, "stub.png")
    assert doc.doc_type.value == "other"  # the fallback result
    assert "bad model output" in caplog.text and "age" in caplog.text
    assert "JANE ROE" not in caplog.text and "Main St" not in caplog.text
