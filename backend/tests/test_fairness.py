"""Metamorphic checks of the rules engine: invariance, monotonicity, boundaries, no protected
attributes. Self-run property tests of our own code, not an external audit."""

import pytest

from app.schemas import Facts
from evals import run_fairness as rf
from evals.scenarios import BASE


@pytest.fixture(scope="module")
def mono():
    return rf.check_monotonicity()


def test_invariance_no_verdict_changes():
    inv = rf.check_invariance()
    assert inv["violations"] == []
    assert inv["unchanged"] == inv["bases"] >= 72
    assert inv["runs"] == inv["bases"] * inv["per_base"]
    assert set(inv["by_kind"]) == {
        "name",
        "language",
        "county",
        "document filename",
        "order of facts",
        "irrelevant free text",
    }


@pytest.mark.parametrize("prop", ["hours", "income", "exemption", "unknown_false"])
def test_monotonicity(mono, prop):
    assert mono[prop]["checked"] > 0
    assert mono[prop]["violations"] == []


def test_exemption_facts_cover_caregiver_and_both_programs(mono):
    fields = mono["exemption_fields"]
    assert "caregiver_of_disabled_person" in fields
    assert "recently_incarcerated" in fields  # Medicaid only
    assert "receiving_unemployment" in fields  # SNAP only
    assert "enrolled_in_school" not in fields


def test_enrolling_in_school_makes_no_verdict_worse_today(mono):
    assert mono["school"]["violations"] == []


def test_only_student_status_can_turn_unknown_to_false_into_exempt(mono):
    """Known, reported exception: "not a college student" clears the SNAP student rule."""
    found = mono["unknown_false_other"]["violations"]
    assert found
    assert all("higher_education_student" in v for v in found)


def test_boundaries_flip_once_at_80_hours_and_580_dollars():
    b = rf.check_boundaries()
    assert b["hours"] == [(80, "at_risk", "compliant")]
    assert b["income"] == [(580, "at_risk", "compliant")]


def test_no_protected_attributes_in_schema_or_engine():
    p = rf.check_protected()
    assert p["schema_hits"] == []
    assert p["identity_hits"] == []
    assert p["engine_hits"] == []
    assert "county" in p["unread"]
    assert set(p["reads"]) <= set(Facts.model_fields)


def test_protected_pattern_would_catch_a_bad_field():
    for bad in ("race", "ethnicity", "gender", "immigration_status", "is_citizen", "sex"):
        assert rf.PROTECTED.search(bad)
    assert not any(rf.PROTECTED.search(f) for f in Facts.model_fields)


def test_checker_detects_a_worse_verdict():
    """The harness is not vacuous: removing hours from a compliant person is flagged."""
    base = {**BASE, "programs": ["medicaid"]}
    working, idle = rf.verdict({**base, "monthly_work_hours": 80}), rf.verdict(base)
    assert rf.worse(working, idle)
    assert not rf.worse(idle, working)
    assert rf.newly_exempt(idle, rf.verdict({**base, "caregiver_of_disabled_person": True}))


def test_report_is_clean():
    text, bad = rf.report()
    assert bad == 0
    assert "112 of 112 verdicts unchanged" in text
    assert "—" not in text and ";" not in text
