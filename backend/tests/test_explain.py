import hashlib
import json

import pytest
from fastapi.testclient import TestClient

from app.demo.personas import PERSONAS
from app.main import app
from app.rules import engine
from app.rules.explain import EXTRA_READS, explain, rule_reads, what_if
from app.schemas import Facts, Program, Status

client = TestClient(app)
PERSONA = {p.id: p.facts for p in PERSONAS}
BOTH = [Program.medicaid, Program.snap]

# Digest of engine.evaluate output for the facts below. It pins that explain() and what_if()
# never change what evaluate() returns. First taken before the explain module existed; taken
# again on Dec 12 2026 for rules version 2026-12-12 (issue #84 changed rules and their text),
# with the demo dates from issue #87. Taken once more for issue #86, which changed wording
# only: `disclaimer`, `decision_note` and some rule explanations. With the old `disclaimer` and
# `decision_note` put back the engine reproduced the old digest exactly. The explanation edits
# came after that, and the snapshot test shows every status and rule result stayed the same.
# Taken again for the definite-wording change: `decision_note` says "Decided by" and "final
# decision" again, and each hit and result carries a new additive field (`source_status`,
# `caveats`). With those two fields dropped and the old `decision_note` put back, the engine
# reproduced the old digest exactly, so no status and no rule result moved.
EVALUATE_DIGEST = "bca4a15ed590265c4db2a0c2c68842474d2635d6cfe8c836466226d941ea63b6"


def _facts_set() -> list[Facts]:
    return [*PERSONA.values(), Facts(age=40), Facts(age=30, programs=[Program.snap])]


def _digest(facts_list: list[Facts]) -> str:
    outputs = []
    for f in facts_list:
        out = engine.evaluate(f).model_dump(mode="json")
        # The policy pack added this field after the digest was taken. It is empty for the
        # verified Pennsylvania pack, so dropping it keeps the digest comparable.
        assert out.pop("unverified_fields") == []
        # The time model (issue #85) added `timeline` to each result. It only adds dates, so it
        # is dropped here: the digest still matching proves nothing else in the output moved.
        for result in out["results"]:
            assert result.pop("timeline") is not None
        outputs.append(out)
    blob = json.dumps(outputs, sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def test_evaluate_output_unchanged_by_explain_layer():
    facts = _facts_set()
    assert _digest(facts) == EVALUATE_DIGEST
    for f in facts:
        explain(f)
        what_if(f, {"monthly_work_hours": 90})
    assert _digest(facts) == EVALUATE_DIGEST


def test_declared_reads_are_complete():
    """Changing a field a rule does not declare must never change that rule's result."""
    probes = {
        "age": [17, 30, 55],
        "school_enrollment_level": ["full_time", "less_than_half_time"],
        "monthly_work_hours": [0, 100],
        "monthly_volunteer_hours": [0, 100],
        "monthly_job_training_hours": [0, 100],
        "monthly_earned_income": [0, 2000],
        "household_monthly_income": [0, 2000],
        "meal_plan_meals_per_week": [0, 14],
        "ce_program": ["act_101", "trio_sss", "other"],
        "school_name": ["University of Pittsburgh", "Penn State University"],
    }
    bases = [
        *PERSONA.values(),
        Facts(programs=BOTH),
        Facts(programs=BOTH, higher_education_student=True, age=20),
    ]
    skip = {
        "programs",
        "county",
        "renewal_date",
        "notice_date",
        "snap_denied",
        "snap_denial_date",
        # The time model's inputs (issue #85). Dates never change a rule. A monthly history
        # does, by design: tests/test_time_model.py covers it.
        "renewal_month",
        "last_renewal_month",
        "application_date",
        "monthly_history",
    }
    rules = {r.rule_id: r for rs in engine.RULES.values() for r in rs}

    def mets(f: Facts) -> dict[str, bool | None]:
        return {h.rule_id: h.met for r in engine.evaluate(f).results for h in r.hits}

    for base in bases:
        base = base.model_copy(update={"programs": BOTH})
        before = mets(base)
        for field in Facts.model_fields:
            if field in skip:
                continue
            for v in probes.get(field, [True, False]):
                after = mets(Facts.model_validate({**base.model_dump(), field: v}))
                for rid, met in after.items():
                    if rid in before and before[rid] != met and rid != "MA-EX-SNAP":
                        assert field in rule_reads(rules[rid]), (rid, field)


def test_extra_reads_name_real_rules_and_facts():
    ids = {r.rule_id for rs in engine.RULES.values() for r in rs}
    for rid, fields in EXTRA_READS.items():
        assert rid in ids
        assert set(fields) <= set(Facts.model_fields)


def test_explain_maria_decided_by_income():
    t = explain(PERSONA["maria"])
    assert t.verdict == Status.compliant
    assert t.decided_by == "rules-engine"
    first = t.rules[0]
    assert first.rule_id == "MA-CE-INCOME" and first.fired and first.result == "met"
    # The $580 test is household income (42 CFR 435.552(f)(2)); own pay is part of it.
    assert first.facts_used == {
        "household_monthly_income": 1150.0,
        "monthly_earned_income": 1150.0,
    }
    assert first.source_url.startswith("https://")
    hours = next(r for r in t.rules if r.rule_id == "MA-CE-HOURS")
    assert not hours.fired and hours.result != "met"
    assert "AI model only reads" in t.note


def test_explain_james_exempt_caregiver():
    t = explain(PERSONA["james"])
    assert t.verdict == Status.exempt
    assert t.rules[0].rule_id == "MA-EX-CAREGIVER"
    assert t.rules[0].facts_used == {"caregiver_of_disabled_person": True}


def test_explain_priya_two_programs_and_ordering():
    t = explain(PERSONA["priya"])
    by = {(r.program, r.rule_id): r for r in t.rules}
    assert {p.program for p in t.programs} == set(BOTH)
    order = ["decided", "supporting", "needs_fact", "not_applicable"]
    roles = [r.role for r in t.rules]
    assert roles == sorted(roles, key=order.index)
    elig = by[(Program.snap, "SNAP-STUDENT-ELIG")]
    assert elig.role == "needs_fact" and "work_study" in elig.facts_missing
    assert next(p for p in t.programs if p.program == Program.snap).status == Status.needs_info
    assert by[(Program.snap, "SNAP-STUDENT-ELIG")].facts_used["higher_education_student"] is True


def test_explain_unknown_facts_reports_flipping_missing_facts():
    t = explain(Facts(age=30))
    assert t.verdict == Status.needs_info
    hours = next(r for r in t.rules if r.rule_id == "MA-CE-HOURS")
    assert hours.result == "unknown" and hours.role == "needs_fact"
    assert "monthly_work_hours" in hours.facts_missing
    assert all(f not in hours.facts_used for f in hours.facts_missing)
    age = next(r for r in t.rules if r.rule_id == "MA-SCOPE-AGE")
    assert age.facts_used == {"age": 30} and age.facts_missing == []


def test_explain_at_risk_lists_checked_rules():
    facts = Facts(
        age=30,
        monthly_work_hours=0,
        monthly_volunteer_hours=0,
        monthly_job_training_hours=0,
        monthly_earned_income=0,
        enrolled_in_school=False,
        parent_of_child_under_14=False,
        caregiver_of_disabled_person=False,
        pregnant_or_postpartum=False,
        medically_frail=False,
        has_disability=False,
        in_sud_treatment=False,
        veteran=False,
        tribal_member=False,
        recently_incarcerated=False,
        former_foster_youth_under_26=False,
        recent_hospital_or_inpatient=False,
        # facts the rules read since issue #84
        household_monthly_income=0,
        receiving_tanf=False,
        receives_snap=False,
    )
    t = explain(facts)
    assert t.verdict == Status.at_risk
    assert t.rules[0].kind == "compliance" and t.rules[0].fired
    assert "definitely" not in t.summary


def test_explain_route_matches_function():
    body = {"facts": PERSONA["maria"].model_dump(mode="json")}
    r = client.post("/api/explain", json=body)
    assert r.status_code == 200
    assert r.json() == json.loads(explain(PERSONA["maria"]).model_dump_json())
    assert client.post("/api/evaluate", json=body).status_code == 200


def test_whatif_verdict_flip_maria_loses_income():
    change = {"monthly_earned_income": 200, "household_monthly_income": 200}
    r = what_if(PERSONA["maria"], change)
    assert r.verdict_changed
    assert r.before.verdict == Status.compliant and r.after.verdict == Status.at_risk
    flipped = next(c for c in r.changed_rules if c.rule_id == "MA-CE-INCOME")
    assert (flipped.before, flipped.after) == ("met", "not_met")
    assert flipped.fired_before and flipped.fired_after  # decided the verdict both times
    assert "compliant" in r.explanation and "at_risk" in r.explanation


def test_whatif_james_caregiver_off():
    r = what_if(PERSONA["james"], {"caregiver_of_disabled_person": False})
    assert r.verdict_changed and r.before.verdict == Status.exempt
    assert any(c.rule_id == "MA-EX-CAREGIVER" for c in r.changed_rules)


def test_whatif_priya_work_study_off_flips_snap():
    r = what_if(PERSONA["priya"], {"work_study": False})
    snap_before = next(p for p in r.before.programs if p.program == Program.snap)
    snap_after = next(p for p in r.after.programs if p.program == Program.snap)
    assert snap_before.status != snap_after.status
    assert r.verdict_changed


def test_whatif_no_flip_and_unknown_fact():
    r = what_if(PERSONA["maria"], {"county": "Centre"})
    assert not r.verdict_changed and r.changed_rules == []
    r = what_if(Facts(age=30), {"monthly_work_hours": 100})
    assert r.before.verdict == Status.needs_info and r.after.verdict == Status.compliant


def test_whatif_route_rejects_unknown_fact_and_bad_value():
    facts = PERSONA["maria"].model_dump(mode="json")
    bad = client.post("/api/whatif", json={"facts": facts, "changes": {"favorite_color": "red"}})
    assert bad.status_code == 422 and "favorite_color" in bad.json()["detail"]
    bad = client.post("/api/whatif", json={"facts": facts, "changes": {"age": "old"}})
    assert bad.status_code == 422
    ok = client.post("/api/whatif", json={"facts": facts, "changes": {"monthly_work_hours": 10}})
    assert ok.status_code == 200
    assert set(ok.json()) >= {"before", "after", "changed_rules", "verdict_changed", "explanation"}


@pytest.mark.parametrize("pid", ["maria", "james", "priya"])
def test_explain_makes_no_network_call(pid, monkeypatch):
    import httpx

    def boom(*a, **k):
        raise AssertionError("network call")

    monkeypatch.setattr(httpx.Client, "send", boom)
    assert explain(PERSONA[pid]).rules


def test_whatif_priya_work_study_on_resolves_snap():
    r = what_if(PERSONA["priya"], {"work_study": True})
    snap_after = next(p for p in r.after.programs if p.program == Program.snap)
    assert snap_after.status in (Status.exempt, Status.compliant)
    assert any(c.rule_id == "SNAP-STUDENT-ELIG" for c in r.changed_rules)
