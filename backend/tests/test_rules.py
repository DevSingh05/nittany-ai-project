from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.demo.personas import PERSONAS
from app.main import app
from app.rules import medicaid, snap
from app.rules.engine import RULES, RULES_VERSION, evaluate
from app.schemas import Facts, Program, Status

client = TestClient(app)

MA = Program.medicaid
SNAP = Program.snap

# Every Medicaid exemption flag known to be False, so tests can isolate one path.
NO_MA_EXEMPTIONS = {
    "parent_of_child_under_14": False,
    "caregiver_of_disabled_person": False,
    "pregnant_or_postpartum": False,
    "medically_frail": False,
    "has_disability": False,
    "in_sud_treatment": False,
    "veteran": False,
    "tribal_member": False,
    "recently_incarcerated": False,
    "former_foster_youth_under_26": False,
    "recent_hospital_or_inpatient": False,
    "receiving_tanf": False,  # no TANF, so no TANF work requirement to meet (MA-EX-TANF)
    "receives_snap": False,  # MA-EX-SNAP
}
NO_SNAP_EXEMPTIONS = NO_MA_EXEMPTIONS | {
    "receiving_unemployment": False,
    # SNAP Handbook 536.2 / 536 Appendix B exemptions added for issue #84
    "homeless": False,
    "domestic_violence_survivor": False,
    "receives_disability_benefits": False,
    "expects_return_to_work_60_days": False,
}
NOTHING = {
    "monthly_work_hours": 0,
    "monthly_earned_income": 0,
    "household_monthly_income": 0,
    "monthly_volunteer_hours": 0,
    "monthly_job_training_hours": 0,
    "enrolled_in_school": False,
}


def result(facts: Facts, program: Program = MA):
    return next(r for r in evaluate(facts).results if r.program == program)


def hit(res, rule_id):
    return next(h for h in res.hits if h.rule_id == rule_id)


# ---------- demo personas (docs/product/build-plan.md) ----------


def test_maria_gig_worker_compliant_via_income():
    facts = Facts(age=34, county="Blair", monthly_work_hours=62, monthly_earned_income=1150)
    res = result(facts)
    assert res.status == Status.compliant
    assert hit(res, "MA-CE-HOURS").met is not True  # 62 hr; volunteer hours unknown
    assert hit(res, "MA-CE-INCOME").met is True
    assert "580" in hit(res, "MA-CE-INCOME").explanation
    assert any("stub" in e.lower() for e in hit(res, "MA-CE-INCOME").evidence_needed)
    assert res.missing_facts == []


def test_james_caregiver_exempt():
    facts = Facts(
        age=51,
        county="Clinton",
        caregiver_of_disabled_person=True,
        monthly_work_hours=0,
        monthly_earned_income=0,
    )
    res = result(facts)
    assert res.status == Status.exempt
    caregiver = hit(res, "MA-EX-CAREGIVER")
    assert caregiver.met is True
    assert any("doctor" in e.lower() for e in caregiver.evidence_needed)


def test_priya_student_compliant_via_school_and_snap_flagged():
    facts = Facts(
        age=22,
        county="Blair",
        programs=[MA, SNAP],
        enrolled_in_school=True,
        school_enrollment_level="half_time",
        higher_education_student=True,
        monthly_work_hours=10,
    )
    out = evaluate(facts)
    assert [r.program for r in out.results] == [MA, SNAP]
    ma = result(facts, MA)
    assert ma.status == Status.compliant
    assert hit(ma, "MA-CE-SCHOOL").met is True
    assert any("enrollment" in e.lower() for e in hit(ma, "MA-CE-SCHOOL").evidence_needed)
    sn = result(facts, SNAP)
    student = hit(sn, "SNAP-STUDENT-ELIG")
    assert student.met is None
    assert "Work-Study" in student.explanation
    assert sn.status == Status.needs_info
    assert hit(sn, "SNAP-EX-STUDENT").met is True  # half-time school covers the ABAWD rule
    # Only student-exemption facts are asked, not every ABAWD exemption.
    assert sn.missing_facts == [
        "work_study",
        "medically_frail",
        "has_disability",
        "parent_of_child_under_14",
    ]


def test_priya_persona_work_study_decides_snap():
    priya = next(p for p in PERSONAS if p.id == "priya").facts
    assert priya.higher_education_student is True and priya.work_study is None
    sn = result(priya, SNAP)
    assert sn.status == Status.needs_info
    assert sn.missing_facts == ["work_study"]
    assert result(priya, MA).status == Status.compliant

    yes = result(priya.model_copy(update={"work_study": True}), SNAP)
    assert yes.status == Status.exempt
    assert yes.missing_facts == []
    assert hit(yes, "SNAP-STUDENT-ELIG").met is True
    assert "Work-Study" in hit(yes, "SNAP-STUDENT-ELIG").explanation

    no = result(priya.model_copy(update={"work_study": False}), SNAP)
    assert no.status == Status.at_risk
    assert hit(no, "SNAP-STUDENT-ELIG").met is False
    assert "TANF" in hit(no, "SNAP-STUDENT-ELIG").explanation


def test_snap_student_rule_unknown_college_asks_higher_education():
    facts = Facts(
        age=22,
        programs=[SNAP],
        **NO_SNAP_EXEMPTIONS,
        **(NOTHING | {"enrolled_in_school": True}),
        school_enrollment_level="half_time",
        work_study=False,
    )
    res = result(facts, SNAP)
    assert hit(res, "SNAP-STUDENT-ELIG").met is None  # never "no" without confirmed college
    assert res.missing_facts == ["higher_education_student"]
    not_college = result(facts.model_copy(update={"higher_education_student": False}), SNAP)
    assert hit(not_college, "SNAP-STUDENT-ELIG").met is True
    assert not_college.status == Status.exempt  # half-time school still meets the ABAWD rule


def test_higher_education_student_counts_as_half_time_school():
    facts = Facts(age=30, **NO_MA_EXEMPTIONS, **NOTHING)
    facts = facts.model_copy(update={"enrolled_in_school": None, "higher_education_student": True})
    res = result(facts)
    assert hit(res, "MA-CE-SCHOOL").met is True
    assert res.status == Status.compliant


# ---------- status logic edge cases ----------


def test_all_unknown_needs_info():
    res = result(Facts())
    assert res.status == Status.needs_info
    for field in ("age", "monthly_work_hours", "monthly_earned_income", "enrolled_in_school"):
        assert field in res.missing_facts
    assert set(res.missing_facts) <= set(Facts.model_fields)


def test_all_unknown_snap_needs_info():
    res = result(Facts(programs=[SNAP]), SNAP)
    assert res.status == Status.needs_info
    assert set(res.missing_facts) <= set(Facts.model_fields)


def test_zero_hours_zero_income_at_risk():
    facts = Facts(age=40, **NO_MA_EXEMPTIONS, **NOTHING)
    res = result(facts)
    assert res.status == Status.at_risk
    assert res.missing_facts == []


def test_zero_hours_zero_income_snap_at_risk():
    facts = Facts(age=40, programs=[SNAP], **NO_SNAP_EXEMPTIONS, **NOTHING)
    res = result(facts, SNAP)
    assert res.status == Status.at_risk


def test_zero_hours_but_exemptions_unknown_needs_info():
    res = result(Facts(age=40, **NOTHING))
    assert res.status == Status.needs_info
    assert "caregiver_of_disabled_person" in res.missing_facts


@pytest.mark.parametrize(
    "hours,expected", [(80, Status.compliant), (79.9, Status.at_risk), (80.5, Status.compliant)]
)
def test_hours_boundary(hours, expected):
    facts = Facts(age=30, **NO_MA_EXEMPTIONS, **(NOTHING | {"monthly_work_hours": hours}))
    assert result(facts).status == expected


def test_hours_combine_work_volunteer_training():
    parts = {
        "monthly_work_hours": 40,
        "monthly_volunteer_hours": 20,
        "monthly_job_training_hours": 20,
    }
    facts = Facts(age=30, **NO_MA_EXEMPTIONS, **(NOTHING | parts))
    assert result(facts).status == Status.compliant
    assert result(Facts(age=30, programs=[SNAP], **(NOTHING | parts)), SNAP).status == (
        Status.compliant
    )


@pytest.mark.parametrize("income,expected", [(580, Status.compliant), (579.99, Status.at_risk)])
def test_income_boundary(income, expected):
    assert medicaid.INCOME_THRESHOLD == 580
    facts = Facts(age=30, **NO_MA_EXEMPTIONS, **(NOTHING | {"monthly_earned_income": income}))
    assert result(facts).status == expected


@pytest.mark.parametrize(
    "age,expected",
    [(18, Status.exempt), (19, Status.at_risk), (64, Status.at_risk), (65, Status.exempt)],
)
def test_medicaid_age_range(age, expected):
    facts = Facts(age=age, **NO_MA_EXEMPTIONS, **NOTHING)
    res = result(facts)
    assert res.status == expected
    assert hit(res, "MA-SCOPE-AGE").met is (expected == Status.exempt)


@pytest.mark.parametrize(
    "age,expected",
    [(17, Status.exempt), (18, Status.at_risk), (64, Status.at_risk), (65, Status.exempt)],
)
def test_snap_age_range(age, expected):
    facts = Facts(age=age, programs=[SNAP], **NO_SNAP_EXEMPTIONS, **NOTHING)
    assert result(facts, SNAP).status == expected


def test_half_time_school_level_unknown_asks_level():
    facts = Facts(age=30, **NO_MA_EXEMPTIONS, **(NOTHING | {"enrolled_in_school": True}))
    res = result(facts)
    assert res.status == Status.needs_info
    assert res.missing_facts == ["school_enrollment_level"]


def test_less_than_half_time_school_not_enough():
    facts = Facts(
        age=30,
        **NO_MA_EXEMPTIONS,
        **(NOTHING | {"enrolled_in_school": True}),
        school_enrollment_level="less_than_half_time",
    )
    assert result(facts).status == Status.at_risk


@pytest.mark.parametrize(
    "flag,rule_id",
    [
        ("parent_of_child_under_14", "MA-EX-PARENT"),
        ("caregiver_of_disabled_person", "MA-EX-CAREGIVER"),
        ("pregnant_or_postpartum", "MA-EX-PREGNANT"),
        ("medically_frail", "MA-EX-FRAIL"),
        ("adl_limiting_disability", "MA-EX-FRAIL"),
        ("in_sud_treatment", "MA-EX-SUD-TREATMENT"),
        ("tribal_member", "MA-EX-TRIBAL"),
        ("recently_incarcerated", "MA-EX-INCARCERATION"),
        ("former_foster_youth_under_26", "MA-EX-FOSTER"),
        ("recent_hospital_or_inpatient", "MA-EX-HARDSHIP-INPATIENT"),
    ],
)
def test_each_medicaid_exemption(flag, rule_id):
    facts = Facts(age=30, **(NO_MA_EXEMPTIONS | {flag: True}), **NOTHING)
    res = result(facts)
    assert res.status == Status.exempt
    assert hit(res, rule_id).met is True


def test_veteran_needs_total_rating():
    base = NO_MA_EXEMPTIONS | {"veteran": True}
    res = result(Facts(age=30, **base, **NOTHING))
    assert hit(res, "MA-EX-VETERAN").met is False  # has_disability=False: no 100% rating
    res = result(Facts(age=30, **(base | {"has_disability": None}), **NOTHING))
    assert hit(res, "MA-EX-VETERAN").met is None
    assert res.status == Status.needs_info
    assert "va_total_disability" in res.missing_facts


# has_disability stays unknown, so "no rating" still leaves MA-EX-FRAIL open.
@pytest.mark.parametrize("rating,expected", [(True, Status.exempt), (False, Status.needs_info)])
def test_va_total_disability_decides_veteran(rating, expected):
    flags = NO_MA_EXEMPTIONS | {"veteran": True, "has_disability": None}
    res = result(Facts(age=30, **flags, **NOTHING, va_total_disability=rating))
    assert hit(res, "MA-EX-VETERAN").met is rating
    assert res.status == expected
    assert "va_total_disability" not in res.missing_facts


def test_homeless_is_a_snap_exemption_but_not_a_medicaid_one():
    # SNAP Handbook 536.2 (Qual Code 10) and Policy Clarification PFS-22526-536: "all homeless
    # individuals are exempt from the PEER time limit regardless of how long they have been
    # homeless." 42 CFR 435.554 has no homelessness exclusion for Medicaid.
    facts = Facts(
        age=30, programs=[MA, SNAP], **(NO_SNAP_EXEMPTIONS | {"homeless": True}), **NOTHING
    )
    assert result(facts, MA).status == Status.at_risk
    snap_res = result(facts, SNAP)
    assert snap_res.status == Status.exempt
    assert hit(snap_res, "SNAP-EX-HOMELESS").met is True


@pytest.mark.parametrize(
    "flag,rule_id",
    [
        ("parent_of_child_under_14", "SNAP-EX-CHILD"),
        ("caregiver_of_disabled_person", "SNAP-EX-CAREGIVER"),
        ("has_disability", "SNAP-EX-UNFIT"),
        ("in_sud_treatment", "SNAP-EX-SUD-TREATMENT"),
        ("tribal_member", "SNAP-EX-TRIBAL"),
        ("receiving_unemployment", "SNAP-EX-UC"),
        ("domestic_violence_survivor", "SNAP-EX-DV"),
        ("receives_disability_benefits", "SNAP-EX-DISABILITY-BENEFIT"),
        ("expects_return_to_work_60_days", "SNAP-EX-RETURN-60"),
    ],
)
def test_each_snap_exemption(flag, rule_id):
    facts = Facts(age=30, programs=[SNAP], **(NO_SNAP_EXEMPTIONS | {flag: True}), **NOTHING)
    res = result(facts, SNAP)
    assert res.status == Status.exempt
    assert hit(res, rule_id).met is True


def test_snap_child_14_to_17_no_longer_exempt():
    facts = Facts(
        age=30,
        programs=[SNAP],
        **(NO_SNAP_EXEMPTIONS | {"parent_of_child_under_14": False}),
        parent_of_child_under_18=True,
        **NOTHING,
    )
    assert result(facts, SNAP).status == Status.at_risk


def test_snap_postpartum_flag_is_ambiguous():
    facts = Facts(
        age=30,
        programs=[SNAP],
        **(NO_SNAP_EXEMPTIONS | {"pregnant_or_postpartum": True}),
        **NOTHING,
    )
    res = result(facts, SNAP)
    assert res.status == Status.needs_info
    assert res.missing_facts == ["pregnant"]


@pytest.mark.parametrize("pregnant,expected", [(True, Status.exempt), (False, Status.at_risk)])
def test_snap_pregnant_field_decides(pregnant, expected):
    flags = NO_SNAP_EXEMPTIONS | {"pregnant_or_postpartum": True}
    facts = Facts(age=30, programs=[SNAP], **flags, **NOTHING, pregnant=pregnant)
    res = result(facts, SNAP)
    assert hit(res, "SNAP-EX-PREGNANT").met is pregnant
    assert res.status == expected


def test_medicaid_pregnant_field_exempts():
    flags = NO_MA_EXEMPTIONS | {"pregnant_or_postpartum": None}
    res = result(Facts(age=30, **flags, **NOTHING, pregnant=True))
    assert hit(res, "MA-EX-PREGNANT").met is True
    assert res.status == Status.exempt


def test_all_unknown_names_new_fields():
    res = result(Facts(programs=[MA, SNAP]), SNAP)
    for field in ("pregnant", "work_study", "higher_education_student"):
        assert field in res.missing_facts
    assert "va_total_disability" in result(Facts(programs=[MA, SNAP]), MA).missing_facts


def test_snap_earnings_exemption():
    assert snap.EXEMPT_MONTHLY_EARNINGS == 935.25
    facts = Facts(
        age=30, programs=[SNAP], **NO_SNAP_EXEMPTIONS, **(NOTHING | {"monthly_earned_income": 1000})
    )
    assert hit(result(facts, SNAP), "SNAP-EX-WORK30").met is True


def test_snap_student_working_20_hours_week_ok():
    facts = Facts(
        age=22,
        programs=[SNAP],
        enrolled_in_school=True,
        school_enrollment_level="full_time",
        monthly_work_hours=85,
    )
    res = result(facts, SNAP)
    assert hit(res, "SNAP-STUDENT-ELIG").met is True
    assert res.status in (Status.exempt, Status.compliant)


def test_snap_student_rule_not_applied_over_49():
    facts = Facts(
        age=50, programs=[SNAP], enrolled_in_school=True, school_enrollment_level="half_time"
    )
    res = result(facts, SNAP)
    assert hit(res, "SNAP-STUDENT-ELIG").met is True
    assert res.status == Status.exempt


def test_medicaid_exempt_when_getting_snap_and_meeting_snap_work_rules():
    # DHS FAQ 2: "SNAP recipients subject to a SNAP work requirement who also receive Medicaid
    # are excluded from the Medicaid work requirement."
    facts = Facts(
        age=30,
        programs=[MA, SNAP],
        **(NO_SNAP_EXEMPTIONS | {"receives_snap": True}),
        **(NOTHING | {"monthly_volunteer_hours": 80}),
    )
    assert result(facts, SNAP).status == Status.compliant
    ma = result(facts, MA)
    assert hit(ma, "MA-EX-SNAP").met is True
    assert ma.status == Status.exempt


# ---------- deadlines ----------


def test_deadline_from_notice_date():
    facts = Facts(programs=[MA, SNAP], notice_date=date(2027, 3, 1))
    assert result(facts, MA).deadline == date(2027, 3, 31)
    assert result(facts, SNAP).deadline == date(2027, 3, 11)


def test_deadline_from_renewal_date_and_earliest_wins():
    assert result(Facts(renewal_date=date(2027, 5, 1))).deadline == date(2027, 5, 1)
    facts = Facts(renewal_date=date(2027, 3, 15), notice_date=date(2027, 3, 1))
    assert result(facts).deadline == date(2027, 3, 15)
    assert result(Facts()).deadline is None


# ---------- rule table hygiene + API ----------


def test_rule_table_well_formed():
    ids = [r.rule_id for rules in RULES.values() for r in rules]
    assert len(ids) == len(set(ids))
    for rules in RULES.values():
        for r in rules:
            # The PA SNAP Handbook is served over http only (https times out).
            assert r.citation_url.startswith(("https://", snap.HB_536_2[:35]))
            assert r.evidence_needed
            assert all(f in Facts.model_fields for f in r.facts + r.ask)
    assert RULES_VERSION.startswith("2026-")


def test_api_evaluate_maria():
    body = {"facts": {"age": 34, "monthly_work_hours": 62, "monthly_earned_income": 1150}}
    res = client.post("/api/evaluate", json=body)
    assert res.status_code == 200
    data = res.json()
    assert data["results"][0]["status"] == "compliant"
    assert data["rules_version"] == RULES_VERSION
    assert "County Assistance Office" in data["disclaimer"]
