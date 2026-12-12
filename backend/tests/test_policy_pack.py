"""State policy packs: PA pack drives the engine without changing any answer, the loader
handles other packs, and an unverified field never becomes a confident verdict."""

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import policy_pack
from app.main import app
from app.policy_pack import PackError, load_pack, metadata
from app.rules import medicaid, snap
from app.rules.base import Kind
from app.rules.engine import RULES, evaluate
from app.schemas import Facts, Program, Status

from .engine_snapshot import snapshot

client = TestClient(app)
GOLDEN = Path(__file__).parent / "golden" / "engine_snapshot.json"
BOTH = [Program.medicaid, Program.snap]


# ---------- Pennsylvania pack: answers pinned (see tests/engine_snapshot.py) ----------


def test_every_rule_result_matches_the_snapshot():
    """Every persona (as given and with document facts merged) and boundary probe: status,
    deadline, missing facts, each rule's met value, and a hash of the whole response."""
    before = json.loads(GOLDEN.read_text(encoding="utf-8"))
    after = snapshot()
    assert before.keys() == after.keys()
    assert len(before) >= 20
    for name in before:
        assert after[name]["programs"] == before[name]["programs"], name
        assert after[name]["sha256"] == before[name]["sha256"], name


def test_pa_constants_come_from_the_pack_with_the_same_values():
    assert policy_pack.active_pack().state == "PA"
    assert medicaid.INCOME_THRESHOLD == 580
    assert medicaid.NOTICE_RESPONSE_DAYS == 30
    assert (medicaid.AGE_MIN, medicaid.AGE_MAX) == (19, 64)
    assert snap.NOTICE_RESPONSE_DAYS == 10
    assert snap.SNAP_FAIR_HEARING_DAYS == 90
    assert (snap.AGE_MIN, snap.AGE_MAX) == (18, 64)
    assert (snap.STUDENT_AGE_MIN, snap.STUDENT_AGE_MAX) == (18, 49)
    assert snap.MAX_MEAL_PLAN_MEALS_PER_WEEK == 10
    assert snap.EXEMPT_MONTHLY_EARNINGS == 935.25
    assert snap.EXEMPT_MONTHLY_HOURS == 129


def test_pa_pack_is_fully_verified_and_sourced():
    pack = load_pack("PA")
    assert pack.as_of.isoformat() == "2026-12-12"
    assert pack.unverified_fields() == []
    meta = metadata(pack)
    assert meta.all_verified and meta.verified_count == meta.field_count > 20
    # The PA SNAP Handbook is served over http only (https times out).
    handbook = "http://services.dpw.state.pa.us/oimpolicymanuals/snap/"
    assert all(s.url.startswith(("https://", handbook)) for s in meta.sources)


def test_pack_exemption_list_matches_the_engine_rules():
    pack = load_pack("PA")
    for program, key in ((Program.medicaid, "medicaid"), (Program.snap, "snap")):
        in_pack = {e.rule_id for e in pack.programs[key].exemptions}
        in_engine = {r.rule_id for r in RULES[program] if r.kind == Kind.exemption}
        assert in_pack == in_engine, key


def test_pa_results_have_no_unverified_fields():
    res = evaluate(Facts(age=34, programs=BOTH, monthly_earned_income=1150))
    assert res.unverified_fields == []


# ---------- endpoint ----------


def test_policy_pack_endpoint():
    r = client.get("/api/policy-pack")
    assert r.status_code == 200
    body = r.json()
    assert body["state"] == "PA"
    assert body["as_of"] == "2026-12-12"
    assert body["all_verified"] is True
    assert body["unverified_fields"] == []
    paths = {f["path"] for f in body["fields"]}
    assert "medicaid.notice_deadlines.notice_response_days" in paths
    assert {s["id"] for s in body["sources"]} >= {"hr1", "pa_dhs_medicaid"}


# ---------- a second pack: loader and the unverified rule ----------


def _example_pack() -> dict:
    """Placeholder state. Never shipped: it lives only in these tests."""
    raw = copy.deepcopy(json.loads((policy_pack.PACK_DIR / "PA.json").read_text("utf-8")))
    raw["state"] = "EXAMPLE"
    raw["state_name"] = "Example State (placeholder)"
    raw["as_of"] = "2026-01-01"
    raw["programs"]["medicaid"]["parameters"]["age_max"] = {
        "value": 60,
        "verified": False,
        "source": "pa_dhs_medicaid",
    }
    return raw


@pytest.fixture
def example_dir(tmp_path):
    (tmp_path / "EXAMPLE.json").write_text(json.dumps(_example_pack()), encoding="utf-8")
    return tmp_path


def test_loader_reads_a_second_pack_and_flags_unverified(example_dir):
    pack = load_pack("example", example_dir)
    assert pack.state == "EXAMPLE"
    assert pack.param("medicaid", "age_max") == 60
    assert pack.unverified_fields() == ["medicaid.parameters.age_max"]
    assert pack.unverified_fields("snap") == []
    meta = metadata(pack)
    assert not meta.all_verified
    assert meta.verified_count == meta.field_count - 1
    flag = next(f for f in meta.fields if f.path == "medicaid.parameters.age_max")
    assert flag.verified is False


def test_unverified_field_is_surfaced_and_never_a_confident_verdict(example_dir, monkeypatch):
    facts = Facts(age=34, programs=BOTH, monthly_earned_income=1150, monthly_work_hours=100)
    baseline = evaluate(facts)
    assert [r.status for r in baseline.results] == [Status.compliant, Status.exempt]  # Medicaid, SNAP

    pack = load_pack("EXAMPLE", example_dir)
    monkeypatch.setattr(policy_pack, "active_pack", lambda: pack)
    held = evaluate(facts)

    assert held.unverified_fields == ["medicaid.parameters.age_max"]
    by_program = {r.program: r for r in held.results}
    assert by_program[Program.medicaid].status == Status.needs_info
    assert by_program[Program.snap].status == Status.exempt  # its own fields are verified
    assert "not verified" in held.decision_note
    assert "medicaid.parameters.age_max" in held.decision_note
    # The rule hits are untouched: only the verdict is held back.
    assert [h.met for h in by_program[Program.medicaid].hits] == [
        h.met for h in baseline.results[0].hits
    ]


def test_unverified_shared_field_holds_every_program(example_dir, monkeypatch):
    raw = _example_pack()
    raw["shared"]["federal_min_wage_usd"]["verified"] = False
    (example_dir / "EXAMPLE.json").write_text(json.dumps(raw), encoding="utf-8")
    pack = load_pack("EXAMPLE", example_dir)
    monkeypatch.setattr(policy_pack, "active_pack", lambda: pack)
    res = evaluate(Facts(age=34, programs=BOTH, monthly_earned_income=1150))
    assert {r.status for r in res.results} == {Status.needs_info}


def test_loader_rejects_bad_packs(tmp_path):
    with pytest.raises(PackError):
        load_pack("ZZ", tmp_path)  # no file
    with pytest.raises(PackError):
        load_pack("../PA")  # not a state code
    raw = _example_pack()
    raw["programs"]["snap"]["parameters"]["age_min"]["source"] = "nowhere"
    (tmp_path / "EXAMPLE.json").write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(PackError, match="not listed"):
        load_pack("EXAMPLE", tmp_path)
    raw = _example_pack()
    raw["state"] = "OTHER"
    (tmp_path / "EXAMPLE.json").write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(PackError, match="says state"):
        load_pack("EXAMPLE", tmp_path)
    (tmp_path / "EXAMPLE.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(PackError, match="not valid JSON"):
        load_pack("EXAMPLE", tmp_path)


def test_the_example_pack_is_not_shipped():
    assert not (policy_pack.PACK_DIR / "EXAMPLE.json").exists()
