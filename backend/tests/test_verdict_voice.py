"""The verdict copy says the answer plainly, says once that DHS has the final say, and flags a
rule only when its source is not settled (policy pack `status`)."""

import re

import pytest
from fastapi.testclient import TestClient

from app.demo.personas import PERSONAS
from app.main import app
from app.policy_pack import active_pack
from app.rules import engine
from app.rules.explain import explain
from app.schemas import Facts, Lang, PacketRequest, Program, ProgramResult, Status
from app.services import packet, ring2, script
from tests.pdf_util import pdf_text

client = TestClient(app)
MA = [Program.medicaid]
SNAP = [Program.snap]
PERSONA = {p.id: p.facts for p in PERSONAS}

FRAIL = Facts(age=40, programs=MA, medically_frail=True)
FRAIL_AND_CAREGIVER = Facts(
    age=40, programs=MA, medically_frail=True, caregiver_of_disabled_person=True
)
HOMELESS = Facts(age=30, programs=SNAP, homeless=True, higher_education_student=False)

HEDGES = re.compile(
    r"\b(appears?|looks like|looks|seems?|may|might|based on what you told us|"
    r"parece|puede que|según lo que nos dijo|posible)\b",
    re.IGNORECASE,
)


def _one(facts: Facts) -> ProgramResult:
    (res,) = engine.evaluate(facts).results
    return res


def _hit(res: ProgramResult, rule_id: str):
    return next(h for h in res.hits if h.rule_id == rule_id)


# ---------- source status on the hit, caveats on the result ----------


def test_every_hit_carries_the_policy_pack_status_of_its_rule():
    pack = active_pack()
    for facts in PERSONA.values():
        for res in engine.evaluate(facts).results:
            for h in res.hits:
                assert h.source_status == pack.rule_status(h.rule_id)
    assert pack.rule_status("MA-EX-FRAIL") == "contested"
    assert pack.rule_status("SNAP-EX-HOMELESS") == "state-discretionary"
    assert pack.rule_status("SNAP-EX-RETURN-60") == "state-discretionary"
    assert pack.rule_status("MA-EX-CAREGIVER") == "current"
    assert pack.rule_status("MA-CE-HOURS") == "current"  # not listed in the pack


def test_exempt_only_through_the_contested_rule_is_flagged():
    res = _one(FRAIL)
    assert res.status == Status.exempt
    assert _hit(res, "MA-EX-FRAIL").source_status == "contested"
    assert res.caveats == ["contested"]


def test_a_settled_rule_that_also_decides_removes_the_flag():
    res = _one(FRAIL_AND_CAREGIVER)
    assert res.status == Status.exempt
    assert _hit(res, "MA-EX-FRAIL").source_status == "contested"  # still marked on the rule
    assert res.caveats == []


def test_state_discretionary_exemption_is_flagged():
    res = _one(HOMELESS)
    assert res.status == Status.exempt
    assert res.caveats == ["state-discretionary"]


@pytest.mark.parametrize("pid", sorted(PERSONA))
def test_demo_people_rest_on_settled_rules(pid):
    for res in engine.evaluate(PERSONA[pid]).results:
        assert res.caveats == []


def test_no_caveat_without_an_exempt_or_compliant_verdict():
    at_risk = _one(
        Facts(
            age=30,
            programs=MA,
            monthly_work_hours=0,
            monthly_volunteer_hours=0,
            monthly_job_training_hours=0,
            monthly_earned_income=0,
            household_monthly_income=0,
            enrolled_in_school=False,
            medically_frail=False,
            has_disability=False,
        )
    )
    assert at_risk.status in (Status.at_risk, Status.needs_info)
    assert at_risk.caveats == []
    assert _one(Facts(age=30, programs=MA)).caveats == []


def test_caveats_are_read_from_the_pack_not_from_what_a_client_sends():
    res = _one(FRAIL)
    res.caveats = []
    for h in res.hits:
        h.source_status = "current"
    assert engine.result_caveats(res) == ["contested"]
    assert packet.caveat_lines(res, Lang.en) == [packet.S["caveat_contested"][Lang.en]]


def test_adding_the_fields_did_not_change_a_status_or_rule_result():
    """Same facts with and without the fields in play: status and every `met` are equal."""
    for facts in (FRAIL, FRAIL_AND_CAREGIVER, HOMELESS, *PERSONA.values()):
        for res in engine.evaluate(facts).results:
            again = ProgramResult.model_validate(
                res.model_dump(exclude={"caveats": True, "hits": {"__all__": {"source_status"}}})
            )
            assert again.status == res.status
            assert [h.met for h in again.hits] == [h.met for h in res.hits]
            assert again.caveats == [] and {h.source_status for h in again.hits} == {"current"}


def test_explain_trace_carries_both_fields():
    trace = explain(FRAIL)
    assert trace.programs[0].caveats == ["contested"]
    frail = next(r for r in trace.rules if r.rule_id == "MA-EX-FRAIL")
    assert frail.source_status == "contested"
    api = client.post("/api/explain", json={"facts": FRAIL.model_dump(mode="json")}).json()
    assert api["programs"][0]["caveats"] == ["contested"]


def test_evaluate_api_returns_both_fields():
    body = client.post("/api/evaluate", json={"facts": FRAIL.model_dump(mode="json")}).json()
    (res,) = body["results"]
    assert res["caveats"] == ["contested"]
    assert {h["source_status"] for h in res["hits"]} == {"current", "contested"}


# ---------- the wording ----------


def test_chips_are_short_and_definite():
    en = {s: packet.STATUS_LABEL[s][Lang.en] for s in Status}
    es = {s: packet.STATUS_LABEL[s][Lang.es] for s in Status}
    assert en == {
        Status.exempt: "Exempt",
        Status.compliant: "Meets the rule",
        Status.at_risk: "At risk",
        Status.needs_info: "Need more info",
    }
    assert es == {
        Status.exempt: "Exento/a",
        Status.compliant: "Cumple la regla",
        Status.at_risk: "En riesgo",
        Status.needs_info: "Falta información",
    }


@pytest.mark.parametrize("lang", list(Lang))
def test_exempt_and_compliant_copy_does_not_hedge_or_repeat_the_dhs_line(lang):
    for status in (Status.exempt, Status.compliant):
        for text in (packet.STATUS_LABEL[status][lang], packet.STATUS_ADVICE[status][lang]):
            assert not HEDGES.search(text), text
            assert "DHS" not in text
    assert "DHS" not in packet.STATUS_ADVICE[Status.at_risk][lang]
    assert "DHS" not in packet.S["reasons_note"][lang]


def test_sentence_under_the_chip_says_what_then_why():
    james = _one(PERSONA["james"])
    text = packet.status_text(james, Lang.en)
    assert text.startswith(
        "You are exempt from the work rule. You give regular care to a person with a disability. "
    )
    assert packet.deciding_hit(james).rule_id == "MA-EX-CAREGIVER"
    assert "{why}" not in text
    for facts in PERSONA.values():
        for res in engine.evaluate(facts).results:
            for lang in Lang:
                assert "{" not in packet.status_text(res, lang)


def test_lead_sentences_keeps_numbers_and_abbreviations_whole():
    text = "You earn at least $217.50 a week (about $935.25 a month). People like you are exempt."
    assert (
        packet.lead_sentences(text) == "You earn at least $217.50 a week (about $935.25 a month)."
    )
    assert packet.lead_sentences("Since H.R. 1, you are exempt. More.") == (
        "Since H.R. 1, you are exempt."
    )
    assert packet.lead_sentences("One. Two. Three.", 2) == "One. Two."


def test_decision_note_says_decided_by_the_rules_not_ai():
    res = engine.evaluate(PERSONA["james"])
    version = engine.RULES_VERSION
    assert res.decision_note == (
        f"Decided by the CoverageKeeper rules engine v{version} (MA-EX-CAREGIVER), not by AI. "
        "DHS makes the final decision."
    )
    es = engine.decision_note(res.results, Lang.es)
    assert es == (
        f"Decidido por el motor de reglas de CoverageKeeper v{version} (MA-EX-CAREGIVER), "
        "no por IA. El DHS toma la decisión final."
    )
    short = engine.decision_note(res.results, Lang.en, final=False)
    assert short.endswith("not by AI.") and "DHS" not in short


def test_explain_summary_is_definite():
    assert explain(PERSONA["james"]).summary == (
        "Medicaid: you are exempt from the work rule. The reason: Caregiver of a person with a "
        "disability."
    )
    for facts in PERSONA.values():
        trace = explain(facts)
        assert not HEDGES.search(trace.summary), trace.summary
        assert "DHS" not in trace.summary and "DHS" not in trace.note


# ---------- once per document ----------

STANDING = {
    Lang.en: "DHS makes the final decision",
    Lang.es: "El DHS toma la decisión final",
}
OLD_TAIL = {Lang.en: "DHS makes the decision", Lang.es: "El DHS toma la decisión."}


def _packet(facts: Facts, lang: Lang) -> str:
    req = PacketRequest(facts=facts, results=engine.evaluate(facts).results, lang=lang)
    return pdf_text(packet.render_packet(req))


@pytest.mark.parametrize("lang", list(Lang))
@pytest.mark.parametrize("pid", sorted(PERSONA))
def test_packet_says_dhs_has_the_final_say_exactly_once(pid, lang):
    text = _packet(PERSONA[pid], lang)
    assert packet.S["standing"][lang] in text
    assert text.count(STANDING[lang]) == 1
    assert OLD_TAIL[lang] not in text
    assert not re.search(r"appears to|Looks exempt|Looks like you meet|Parece que", text)


@pytest.mark.parametrize("lang", list(Lang))
def test_bundle_says_it_once_too(lang):
    facts = PERSONA["james"]
    req = ring2.BundleRequest(facts=facts, results=engine.evaluate(facts).results, lang=lang)
    blocks = ring2.build_bundle(req).blocks
    joined = " ".join(text for _, text in blocks)
    assert joined.count(STANDING[lang]) == 1


@pytest.mark.parametrize("lang", list(Lang))
def test_packet_prints_the_contested_line_with_the_legal_aid_number(lang):
    text = _packet(FRAIL, lang)
    assert packet.S["caveat_contested"][lang] in text
    assert packet.PHLP_HELPLINE in packet.S["caveat_contested"][lang]
    assert packet.S["caveat_contested"][lang] not in _packet(FRAIL_AND_CAREGIVER, lang)
    assert packet.S["caveat_contested"][lang] not in _packet(PERSONA["james"], lang)


@pytest.mark.parametrize("lang", list(Lang))
def test_packet_prints_the_state_choice_line(lang):
    assert packet.S["caveat_state-discretionary"][lang] in _packet(HOMELESS, lang)


def test_contested_and_state_lines_use_the_agreed_words():
    assert packet.S["caveat_contested"][Lang.en].startswith(
        "This rule is being challenged in court. Check with legal aid before you rely on it."
    )
    assert packet.S["caveat_state-discretionary"][Lang.en] == (
        "Pennsylvania chooses to allow this. It can change."
    )


def test_script_disclaimer_says_it_once():
    facts = PERSONA["james"]
    req = PacketRequest(facts=facts, results=engine.evaluate(facts).results, lang=Lang.en)
    out = script.build_script(req)
    assert out.disclaimer == "This is a guide, not legal advice. DHS makes the final decision."
    assert all("DHS makes" not in s.text for s in out.scripts)
