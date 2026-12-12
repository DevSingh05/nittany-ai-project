"""Issues #82 and #83: honest demo mode, upload limits, and pay stubs with a missing value.

No network: app.ai.llm is mocked or must not be called at all.
"""

import hashlib
import struct
import zlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.ai import extract, llm
from app.ai.extract import monthly_from_paystub, parse_model_output
from app.ai.interview import engine_missing
from app.config import get_settings
from app.demo.personas import PERSONAS, canned_extract
from app.demo.sample_hashes import SAMPLE_SHA256
from app.main import app
from app.rules.engine import RULES_VERSION
from app.schemas import DocType, Facts

client = TestClient(app)
DEMO_DOCS = Path(__file__).resolve().parents[2] / "frontend" / "public" / "demo-docs"
ORIGIN = "http://localhost:3000"  # the default CORS_ORIGINS


def _chunk(kind: bytes, body: bytes) -> bytes:
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def blank_png() -> bytes:
    """A real, valid 1x1 white PNG: the file from the bug report."""
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\xff\xff")
    return (
        b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")
    )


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


@pytest.fixture
def live(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    get_settings.cache_clear()

    def boom(*a, **k):
        raise AssertionError("unexpected model call")

    monkeypatch.setattr(llm, "structured", boom)
    yield
    get_settings.cache_clear()


def upload(name: str, data: bytes, ctype: str = "image/png", **kw):
    return client.post("/api/documents/extract", files={"file": (name, data, ctype)}, **kw)


# ---------- #82: demo mode never hands a demo person's numbers to a real upload ----------


def test_demo_blank_image_named_paystub_gets_no_demo_numbers(demo):
    """The bug: a blank image named my-paystub.png came back as Maria's pay stub."""
    res = upload("my-paystub.png", blank_png())
    assert res.status_code == 200
    body = res.json()
    assert body["demo"] is True
    assert body["doc_type"] == "other"
    assert body["confidence"] <= 0.2
    assert "demo mode" in body["fields"]["error"].lower()
    assert body["filename"] == "my-paystub.png"
    facts = body["facts_update"]
    assert facts["monthly_work_hours"] is None
    assert facts["monthly_earned_income"] is None
    text = res.text
    for leaked in ("61.75", "1144", "1,144", "TidyNow", "Maria"):
        assert leaked not in text, leaked


@pytest.mark.parametrize(
    "name",
    [
        "maria-paystub-1.png",  # the exact sample name, but not the sample's bytes
        "my-financial-aid-offer.jpg",
        "snap_denial.png",
        "doctor-note.png",
        "dhs-notice.png",
        "school-enrollment.png",
    ],
)
def test_demo_filename_alone_never_matches(demo, name):
    body = upload(name, blank_png()).json()
    assert body["doc_type"] == "other" and body["demo"] is True
    assert body["facts_update"] == Facts().model_dump(mode="json")


def test_demo_sample_file_matches_by_content_under_any_name(demo):
    data = (DEMO_DOCS / "maria-paystub-1.png").read_bytes()
    body = upload("IMG_0042.png", data).json()
    assert body["demo"] is True
    assert body["doc_type"] == "paystub"
    assert body["facts_update"]["monthly_work_hours"] == pytest.approx(61.75)
    assert body["facts_update"]["monthly_earned_income"] == pytest.approx(1144.0)
    assert body["filename"] == "IMG_0042.png"


def test_demo_one_changed_byte_is_not_a_sample(demo):
    data = bytearray((DEMO_DOCS / "maria-paystub-1.png").read_bytes())
    data[-1] ^= 0x01
    body = upload("maria-paystub-1.png", bytes(data)).json()
    assert body["doc_type"] == "other" and body["demo"] is True


def test_sample_hash_table_matches_the_bundled_files():
    """Fails when the sample images are regenerated without updating app/demo/sample_hashes.py.

    Fix: cd backend && uv run python scripts/make_demo_docs.py (it rewrites the table).
    """
    on_disk = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(DEMO_DOCS.glob("*"))
    }
    assert on_disk == SAMPLE_SHA256


def test_every_sample_file_returns_its_own_persona_document(demo):
    docs = {d.filename: d for p in PERSONAS for d in p.documents}
    assert set(docs) == set(SAMPLE_SHA256)
    for name, truth in docs.items():
        got = canned_extract((DEMO_DOCS / name).read_bytes(), "upload.png")
        assert got.demo is True
        assert got.doc_type == truth.doc_type
        assert got.facts_update == truth.facts_update
        assert got.fields == truth.fields
    # the persona's own copy is not changed by handing out a flagged copy
    assert all(d.demo is False for d in docs.values())


def test_live_mode_extract_is_not_flagged_demo(live, monkeypatch):
    monkeypatch.setattr(
        llm,
        "structured",
        lambda *a, **k: {
            "doc_type": "dhs_notice",
            "summary": "A notice.",
            "fields": [],
            "facts_update": {},
            "confidence": 0.9,
        },
    )
    body = upload("maria-paystub-1.png", blank_png()).json()
    assert body["demo"] is False and body["doc_type"] == "dhs_notice"


def test_live_mode_model_failure_is_not_flagged_demo(live, monkeypatch):
    def fail(*a, **k):
        raise llm.LLMError("down")

    monkeypatch.setattr(llm, "structured", fail)
    body = upload("x.png", blank_png()).json()
    assert body["doc_type"] == "other" and body["demo"] is False


def test_interview_demo_flag(demo):
    req = {"messages": [], "facts": Facts().model_dump(mode="json")}
    assert client.post("/api/interview", json=req).json()["demo"] is True


def test_interview_live_flag(live, monkeypatch):
    monkeypatch.setattr(
        llm,
        "structured",
        lambda *a, **k: {"reply": "How old are you?", "facts_update": {}, "done": False},
    )
    req = {"messages": [], "facts": Facts().model_dump(mode="json")}
    assert client.post("/api/interview", json=req).json()["demo"] is False


def test_health_reports_rules_version_and_demo_mode(demo):
    body = client.get("/health").json()
    assert body["rules_version"] == RULES_VERSION
    assert body["demo_mode"] is True


# ---------- #83: size and type limits, with CORS headers on the error ----------


@pytest.mark.parametrize("mode", ["demo", "live"])
def test_too_large_is_413_json_with_cors(mode, request):
    request.getfixturevalue(mode)
    big = blank_png() + b"\x00" * extract.MAX_BYTES
    res = upload("big.png", big, headers={"Origin": ORIGIN})
    assert res.status_code == 413
    assert res.headers["content-type"].startswith("application/json")
    assert res.headers["access-control-allow-origin"] == ORIGIN
    assert "too large" in res.json()["detail"].lower()


@pytest.mark.parametrize("mode", ["demo", "live"])
@pytest.mark.parametrize(
    ("name", "data", "ctype"),
    [
        ("notes.txt", b"hello", "text/plain"),
        ("photo.heic", b"\x00\x00\x00\x18ftypheic\x00\x00\x00\x00mif1heic", "image/heic"),
        ("fake.png", b"GIF89a" + b"\x00" * 32, "image/png"),  # content decides, not the label
        ("empty.png", b"", "image/png"),
    ],
)
def test_unsupported_type_is_415_json_with_cors(mode, request, name, data, ctype):
    request.getfixturevalue(mode)
    res = upload(name, data, ctype, headers={"Origin": ORIGIN})
    assert res.status_code == 415
    assert res.headers["content-type"].startswith("application/json")
    assert res.headers["access-control-allow-origin"] == ORIGIN
    assert isinstance(res.json()["detail"], str) and res.json()["detail"]


def test_ok_response_and_validation_error_also_carry_cors(demo):
    ok = upload("x.png", blank_png(), headers={"Origin": ORIGIN})
    assert ok.status_code == 200 and ok.headers["access-control-allow-origin"] == ORIGIN
    missing = client.post("/api/documents/extract", headers={"Origin": ORIGIN})
    assert missing.status_code == 422
    assert missing.headers["access-control-allow-origin"] == ORIGIN


def test_error_for_unknown_origin_has_no_allow_origin(demo):
    res = upload("notes.txt", b"hello", "text/plain", headers={"Origin": "https://evil.example"})
    assert res.status_code == 415
    assert "access-control-allow-origin" not in res.headers


# ---------- #83: a missing pay stub value stays unknown ----------


def _stub(**paystub) -> dict:
    return {
        "doc_type": "paystub",
        "summary": "Pay stub.",
        "fields": [],
        "facts_update": {},
        "paystub": {"pay_frequency": "biweekly", **paystub},
        "confidence": 0.9,
    }


def test_paystub_missing_hours_stays_unknown():
    doc = parse_model_output(_stub(period_gross_pay=528.0), "stub.png")
    assert doc.doc_type == DocType.paystub
    assert doc.facts_update.monthly_work_hours is None
    assert doc.facts_update.monthly_earned_income == pytest.approx(1144.0)
    assert "monthly_hours_estimate" not in doc.fields
    assert doc.fields["monthly_income_estimate"] == pytest.approx(1144.0)
    assert "0 hours" not in doc.summary and "$1,144.00" in doc.summary


def test_paystub_missing_hours_is_asked_in_the_interview():
    """With pay too low to settle it, unknown hours must be a question, not "0 hours"."""
    doc = parse_model_output(_stub(period_gross_pay=100.0), "stub.png")
    assert doc.facts_update.monthly_work_hours is None
    update = doc.facts_update.model_dump(exclude_none=True, exclude={"programs"})
    facts = Facts(age=30).model_copy(update=update)
    assert "monthly_work_hours" in engine_missing(facts)
    # the old behavior: 0 hours was written, so the engine had nothing left to ask
    zero = facts.model_copy(update={"monthly_work_hours": 0.0})
    assert "monthly_work_hours" not in engine_missing(zero)


def test_paystub_missing_pay_stays_unknown():
    doc = parse_model_output(_stub(period_hours=28.5), "stub.png")
    assert doc.facts_update.monthly_work_hours == pytest.approx(61.75)
    assert doc.facts_update.monthly_earned_income is None
    assert "monthly_income_estimate" not in doc.fields
    assert doc.fields["monthly_hours_estimate"] == pytest.approx(61.75)
    assert "$0" not in doc.summary and "61.75 hours" in doc.summary


def test_paystub_both_present():
    doc = parse_model_output(_stub(period_hours=28.5, period_gross_pay=528.0), "stub.png")
    assert doc.facts_update.monthly_work_hours == pytest.approx(61.75)
    assert doc.facts_update.monthly_earned_income == pytest.approx(1144.0)
    assert "61.75 hours and $1,144.00 a month" in doc.summary


def test_paystub_both_missing_sets_nothing():
    doc = parse_model_output(_stub(), "stub.png")
    assert doc.facts_update.monthly_work_hours is None
    assert doc.facts_update.monthly_earned_income is None


def test_paystub_a_real_zero_is_kept():
    doc = parse_model_output(_stub(period_hours=0, period_gross_pay=120.0), "stub.png")
    assert doc.facts_update.monthly_work_hours == 0
    assert doc.facts_update.monthly_earned_income == pytest.approx(260.0)


@pytest.mark.parametrize("blank", [None, "", "n/a", "--"])
def test_paystub_unreadable_value_is_missing_not_zero(blank):
    doc = parse_model_output(_stub(period_hours=blank, period_gross_pay=528.0), "stub.png")
    assert doc.facts_update.monthly_work_hours is None
    assert doc.facts_update.monthly_earned_income == pytest.approx(1144.0)


def test_paystub_model_cannot_fill_the_gap_through_facts_update():
    """The model's own monthly figures are never used for a pay stub; only our arithmetic is."""
    raw = _stub(period_gross_pay=528.0)
    raw["facts_update"] = {"monthly_work_hours": 0, "monthly_earned_income": 9999}
    doc = parse_model_output(raw, "stub.png")
    assert doc.facts_update.monthly_work_hours is None
    assert doc.facts_update.monthly_earned_income == pytest.approx(1144.0)


def test_monthly_from_paystub_keeps_missing_values_as_none():
    assert monthly_from_paystub({"pay_frequency": "weekly", "period_gross_pay": 120})[:2] == (
        None,
        520.0,
    )
    assert monthly_from_paystub({"pay_frequency": "weekly", "period_hours": 12})[:2] == (52.0, None)
    assert monthly_from_paystub({"pay_frequency": "weekly"}) is None
