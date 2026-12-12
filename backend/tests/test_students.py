"""Issue #33: SNAP college-student exemptions, new document types, fair-hearing packet step."""

from datetime import date
from pathlib import Path

import pytest

from app.ai.extract import parse_model_output
from app.ai.interview import QUESTIONS, open_questions
from app.demo.personas import JORDAN, PERSONAS, canned_extract
from app.rules.engine import deadline, evaluate, fair_hearing_deadline
from app.schemas import DocType, Facts, Lang, PacketRequest, Program, Status
from app.services.packet import S, appeal_advice, render_packet

MA, SNAP = Program.medicaid, Program.snap

STUDENT = {
    "age": 20,
    "programs": [SNAP],
    "enrolled_in_school": True,
    "school_enrollment_level": "half_time",
    "higher_education_student": True,
    "monthly_work_hours": 10,
    "work_study": False,
    "medically_frail": False,
    "has_disability": False,
    "parent_of_child_under_14": False,
    "parent_of_child_under_18": False,
}


def snap_result(**kw):
    return next(r for r in evaluate(Facts(**{**STUDENT, **kw})).results if r.program == SNAP)


def hit(res, rule_id):
    return next(h for h in res.hits if h.rule_id == rule_id)


# ---------- Jordan persona ----------


def test_jordan_work_study_meets_student_exemption_and_medicaid_via_school():
    out = {r.program: r for r in evaluate(JORDAN.facts).results}
    sn, ma = out[SNAP], out[MA]
    assert sn.status == Status.exempt
    assert hit(sn, "SNAP-STUDENT-ELIG").met is True
    assert hit(sn, "SNAP-STU-WORKSTUDY").met is True
    assert hit(sn, "SNAP-STU-WORK20").met is False  # 8 hrs/week: work-study counts anyway
    assert hit(sn, "SNAP-STUDENT-MEALPLAN").met is True
    assert ma.status == Status.compliant
    assert hit(ma, "MA-CE-SCHOOL").met is True
    # Fair-hearing deadline: Dec 1 2026 + 90 days, earlier than the Jun 30 renewal.
    assert sn.deadline == date(2027, 3, 1)


def test_jordan_packet_has_fair_hearing_section():
    results = evaluate(JORDAN.facts).results
    met = appeal_advice(JORDAN.facts, results)
    assert met and [h.rule_id for h in met] == ["SNAP-STU-WORKSTUDY"]
    for lang in Lang:
        pdf = render_packet(
            PacketRequest(
                facts=JORDAN.facts, results=results, documents=JORDAN.documents, lang=lang
            ),
            today=date(2026, 12, 11),
        )
        assert pdf.startswith(b"%PDF")
        assert S["appeal"][lang] and "90" in S["appeal_hearing_by"][lang]


def test_no_fair_hearing_section_when_denial_is_right_or_absent():
    # No exemption: denial stands, no section.
    f = Facts(**STUDENT, snap_denied=True, snap_denial_date=date(2026, 12, 1))
    assert appeal_advice(f, evaluate(f).results) is None
    # Exemption met but no denial and not at risk: no section.
    f = Facts(**{**STUDENT, "work_study": True})
    assert appeal_advice(f, evaluate(f).results) is None
    # Meal plan over 10 a week: not eligible, no section.
    f = Facts(**{**STUDENT, "work_study": True, "meal_plan_meals_per_week": 14}, snap_denied=True)
    assert appeal_advice(f, evaluate(f).results) is None


def test_fair_hearing_is_90_days():
    assert fair_hearing_deadline(date(2026, 12, 1)) == date(2027, 3, 1)
    f = Facts(snap_denied=True, snap_denial_date=date(2026, 12, 1))
    assert deadline(f, SNAP) == date(2027, 3, 1)
    assert deadline(f, MA) is None


def test_existing_personas_unchanged():
    want = {"maria": Status.compliant, "james": Status.exempt}
    for p in PERSONAS:
        if p.id in want:
            assert evaluate(p.facts).results[0].status == want[p.id]
    assert [p.id for p in PERSONAS] == ["maria", "james", "priya", "jordan"]


# ---------- each student exemption ----------


@pytest.mark.parametrize(
    "change,rule_id",
    [
        ({"work_study": True}, "SNAP-STU-WORKSTUDY"),
        ({"monthly_work_hours": 86}, "SNAP-STU-WORK20"),
        (
            {"parent_of_child_under_14": True, "parent_of_child_under_18": True,
             "child_under_6": True},
            "SNAP-STU-CHILD-UNDER-6",
        ),
        (
            {"parent_of_child_under_14": True, "parent_of_child_under_18": True,
             "child_6_to_11_without_care": True},
            "SNAP-STU-CHILD-6-11",
        ),
        (
            {"parent_of_child_under_14": True, "parent_of_child_under_18": True,
             "single_parent_child_under_12": True, "school_enrollment_level": "full_time"},
            "SNAP-STU-SINGLE-PARENT",
        ),
        ({"in_approved_ce_program": True, "ce_program": "act_101"}, "SNAP-STU-ET-PROGRAM"),
        ({"receiving_tanf": True}, "SNAP-STU-TANF"),
        ({"age": 52}, "SNAP-STU-AGE"),
        ({"has_disability": True}, "SNAP-STU-UNFIT"),
    ],
)  # fmt: skip
def test_each_student_exemption_passes_the_student_rule(change, rule_id):
    res = snap_result(**change)
    assert hit(res, rule_id).met is True
    assert hit(res, "SNAP-STUDENT-ELIG").met is True
    assert res.status != Status.at_risk


def test_student_exemption_citations():
    res = snap_result()
    cites = {h.rule_id: h.citation_url for h in res.hits}
    assert cites["SNAP-STU-WORKSTUDY"].endswith("#p-273.5(b)(6)")
    assert cites["SNAP-STU-TANF"].endswith("#p-273.5(b)(3)")
    # The college students page is the DHS page that names the schools for each program.
    assert "snap-college-students" in cites["SNAP-STU-ET-PROGRAM"]
    assert "snap-college-students" in cites["SNAP-STUDENT-MEALPLAN"]


def test_no_exemption_fails_student_rule():
    res = snap_result()
    assert hit(res, "SNAP-STUDENT-ELIG").met is False
    assert res.status == Status.at_risk


def test_single_parent_needs_full_time():
    res = snap_result(
        parent_of_child_under_14=True,
        parent_of_child_under_18=True,
        single_parent_child_under_12=True,
        child_under_6=False,
        child_6_to_11_without_care=False,
    )
    assert hit(res, "SNAP-STU-SINGLE-PARENT").met is False
    assert res.status == Status.at_risk


def test_child_age_unknown_asks_which_band():
    res = snap_result(parent_of_child_under_14=True, parent_of_child_under_18=True)
    assert res.status == Status.needs_info
    assert res.missing_facts == [
        "child_under_6",
        "child_6_to_11_without_care",
        "single_parent_child_under_12",
    ]


@pytest.mark.parametrize("meals,ok", [(0, True), (10, True), (10.5, False), (14, False)])
def test_meal_plan_threshold(meals, ok):
    res = snap_result(work_study=True, meal_plan_meals_per_week=meals)
    assert hit(res, "SNAP-STUDENT-MEALPLAN").met is ok
    assert (res.status == Status.at_risk) is not ok


def test_student_rules_hidden_for_non_students():
    f = Facts(age=35, programs=[SNAP], enrolled_in_school=False, higher_education_student=False)
    ids = [h.rule_id for h in evaluate(f).results[0].hits]
    assert "SNAP-STUDENT-ELIG" in ids
    assert not any(i.startswith("SNAP-STU-") or i == "SNAP-STUDENT-MEALPLAN" for i in ids)


# ---------- documents ----------


def test_demo_extract_new_doc_types():
    docs = Path(__file__).resolve().parents[2] / "frontend" / "public" / "demo-docs"
    aid = canned_extract((docs / "jordan-aid-offer.png").read_bytes())
    assert aid.doc_type == DocType.financial_aid_offer
    denial = canned_extract((docs / "jordan-snap-denial.png").read_bytes())
    assert denial.doc_type == DocType.snap_notice
    # Matching is by content only: a file name is never enough (issue #82).
    assert canned_extract(b"my-financial-aid-offer.jpg") is None
    assert aid.facts_update.work_study is True
    assert aid.fields["work_study_award"] == 2500
    assert aid.field_quotes["work_study_award"]


def test_parse_snap_notice_computes_fair_hearing_deadline():
    raw = {
        "doc_type": "snap_notice",
        "summary": "SNAP denial.",
        "fields": [
            {"name": "notice_type", "value": "denial", "confidence": 0.95},
            {"name": "notice_date", "value": "2026-12-01", "confidence": 0.9,
             "quote": "Notice date: December 1, 2026"},
            {"name": "reason_text", "value": "College students are not eligible for SNAP.",
             "confidence": 0.7},
        ],
        "facts_update": {"snap_denied": True, "programs": ["snap"]},
        "confidence": 0.9,
    }  # fmt: skip
    doc = parse_model_output(raw, "x.png")
    assert doc.doc_type == DocType.snap_notice
    assert doc.facts_update.snap_denied is True
    assert doc.facts_update.snap_denial_date == date(2026, 12, 1)
    assert doc.fields["fair_hearing_deadline_computed"] == "2027-03-01"
    assert "reason_text" in doc.needs_confirmation


def test_parse_financial_aid_offer():
    raw = {
        "doc_type": "financial_aid_offer",
        "summary": "Aid offer.",
        "fields": [{"name": "work_study_award", "value": "2500", "confidence": 0.95}],
        "facts_update": {"work_study": True, "school_enrollment_level": "half_time",
                         "higher_education_student": True},
        "confidence": 0.9,
    }  # fmt: skip
    doc = parse_model_output(raw, "aid.png")
    assert doc.doc_type == DocType.financial_aid_offer
    assert doc.facts_update.work_study is True


# ---------- interview ----------


def test_interview_asks_student_snap_questions_en_es():
    f = Facts(
        age=20,
        programs=[SNAP],
        enrolled_in_school=True,
        school_enrollment_level="full_time",
        higher_education_student=True,
        parent_of_child_under_14=True,
        caregiver_of_disabled_person=False,
    )
    q = open_questions(f)
    for field in (
        "work_study",
        "in_approved_ce_program",
        "child_under_6",
        "child_6_to_11_without_care",
        "single_parent_child_under_12",
        "receiving_tanf",
        "meal_plan_meals_per_week",
    ):
        assert field in q, field
    # Once work-study is known, TANF / program questions are not needed.
    q = open_questions(Facts(**{**f.model_dump(), "work_study": True}))
    assert "receiving_tanf" not in q and "in_approved_ce_program" not in q
    for field in ("in_approved_ce_program", "meal_plan_meals_per_week", "child_under_6"):
        assert QUESTIONS[field][Lang.en] and QUESTIONS[field][Lang.es]


def test_interview_skips_student_questions_for_non_students():
    q = open_questions(Facts(age=40, programs=[SNAP], enrolled_in_school=False))
    assert "meal_plan_meals_per_week" not in q and "in_approved_ce_program" not in q
