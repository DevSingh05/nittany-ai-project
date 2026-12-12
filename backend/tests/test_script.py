"""Issue #48: "What to tell DHS" script. Deterministic templates built from met rule hits."""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.demo.personas import JORDAN, PERSONAS
from app.main import app
from app.rules.engine import evaluate
from app.schemas import Lang, PacketRequest, Program, RuleHit, Status
from app.services.script import SAY, T, _line, build_script

client = TestClient(app)
BY_ID = {p.id: p for p in PERSONAS}
MA, SNAP = Program.medicaid, Program.snap


def scripts_for(persona_id: str, lang: Lang = Lang.en):
    p = BY_ID[persona_id]
    req = PacketRequest(facts=p.facts, results=evaluate(p.facts).results, lang=lang)
    return {s.program: s for s in build_script(req).scripts}


def test_jordan_says_school_and_work_study():
    out = scripts_for("jordan")
    ma, sn = out[MA], out[SNAP]

    assert ma.ready and [ln.rule_id for ln in ma.lines] == ["MA-CE-SCHOOL"]
    assert ma.lines[0].say == "I am enrolled in school at least half-time."
    # School is not paid work: nothing to attach in 2027, keep the letter for 2028.
    assert ma.attach_now == []
    assert "self-attestation" in ma.attach_note
    assert any("Enrollment verification" in e for e in ma.keep_for_later)
    assert "30 days" in ma.deadline_text and "2027" in ma.deadline_text

    ids = [ln.rule_id for ln in sn.lines]
    assert "SNAP-STU-WORKSTUDY" in ids and "SNAP-EX-STUDENT" in ids
    assert "SNAP-STUDENT-ELIG" not in ids  # summary rule: the specific exemption says it
    assert any("Work-Study award" in ln.say for ln in sn.lines)
    assert any("Work-Study" in e for e in sn.attach_now)
    assert sn.keep_for_later == []  # the 2027/2028 split is a Medicaid rule
    assert sn.deadline == date(2027, 3, 1) and "fair hearing" in sn.deadline_text


def test_maria_paid_work_must_be_attached_in_2027():
    ma = scripts_for("maria")[MA]
    assert ma.status == Status.compliant and ma.ready
    assert [ln.rule_id for ln in ma.lines] == ["MA-CE-INCOME"]
    assert "$580" in ma.lines[0].say
    assert any("Pay stubs" in e for e in ma.attach_now)
    assert "paid work must always be verified" in ma.attach_note
    assert ma.keep_for_later == [] and ma.keep_note == ""


def test_james_caregiver_self_attests_and_keeps_proof_for_2028():
    ma = scripts_for("james")[MA]
    assert ma.status == Status.exempt and ma.ready
    assert [ln.rule_id for ln in ma.lines] == ["MA-EX-CAREGIVER"]
    assert ma.attach_now == []
    assert any("Doctor" in e for e in ma.keep_for_later)
    assert "2028" in ma.keep_note


@pytest.mark.parametrize("persona_id", ["jordan", "maria", "james", "priya"])
@pytest.mark.parametrize("lang", list(Lang))
def test_every_line_has_a_rule_and_citation(persona_id, lang):
    for s in scripts_for(persona_id, lang).values():
        assert s.intro and s.text.startswith(s.intro)
        for ln in s.lines:
            assert ln.rule_id and ln.say and ln.citation_url.startswith("http")
            assert ln.say in s.text


def test_spanish_templates_cover_every_rule_and_differ_from_english():
    for rule_id, tpl in SAY.items():
        assert tpl[Lang.es] and tpl[Lang.en], rule_id
    assert all(v[Lang.es] and v[Lang.en] for v in T.values())
    ma = scripts_for("james", Lang.es)[MA]
    assert ma.lines[0].say.startswith("Cuido")
    assert "30 días" in ma.deadline_text


def test_unknown_rule_uses_generic_fallback_from_the_rule_text():
    hit = RuleHit(
        rule_id="MA-EX-NEW",
        title="Some new exemption",
        met=True,
        explanation="You qualify because of a new rule.",
        citation_url="https://example.gov/rule",
    )
    for lang in Lang:
        ln = _line(hit, lang)
        assert not ln.templated and "Some new exemption" in ln.say
        assert ln.detail == hit.explanation and ln.citation_url == hit.citation_url


def test_not_ready_program_says_so():
    sn = scripts_for("priya")[SNAP]  # needs_info: student rule still open
    assert sn.status == Status.needs_info and not sn.ready
    assert "could not confirm" in sn.intro


def test_endpoint_returns_script_and_disclaimer():
    body = {
        "facts": JORDAN.facts.model_dump(mode="json"),
        "results": [r.model_dump(mode="json") for r in evaluate(JORDAN.facts).results],
        "lang": "en",
    }
    res = client.post("/api/script", json=body)
    assert res.status_code == 200
    data = res.json()
    assert data["generated_by"] == "templates"
    assert data["disclaimer"] == "This is a guide, not legal advice. DHS makes the final decision."
    assert {s["program"] for s in data["scripts"]} == {"medicaid", "snap"}
