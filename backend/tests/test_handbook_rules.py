"""Issue #84: rules checked against the PA SNAP Handbook, DHS's Medicaid pages and briefing,
42 CFR 435.552/435.554 and Massachusetts v. Oz. Each test quotes the source line it encodes.
Sources were fetched and read on Dec 11-12 2026; URLs are in app/policy_packs/PA.json.
"""

import pytest

from app.policy_pack import load_pack
from app.rules import snap
from app.rules.engine import evaluate
from app.schemas import Facts, Program, Status
from evals.false_ok import is_false_ok
from evals.scenarios import BASE, STU

MA, SNAP = Program.medicaid, Program.snap
E, C, R, N = Status.exempt, Status.compliant, Status.at_risk, Status.needs_info


def run(program: Program, change: dict | None = None, unset: tuple[str, ...] = (), programs=None):
    data = {**BASE, **(change or {})}
    data.setdefault("household_monthly_income", data["monthly_earned_income"])
    for name in unset:
        data[name] = None
    data["programs"] = programs or [program]
    return next(r for r in evaluate(Facts(**data)).results if r.program == program)


def met(res, rule_id):
    return next(h for h in res.hits if h.rule_id == rule_id).met


# ---------- 1. SNAP: homelessness and domestic violence (536.2, Qual Code 10) ----------


def test_homeless_person_is_exempt_from_the_snap_time_limit():
    # PFS-22526-536: "all homeless individuals are exempt from the PEER time limit regardless
    # of how long they have been homeless."
    res = run(SNAP, {"homeless": True})
    assert res.status == E and met(res, "SNAP-EX-HOMELESS") is True


def test_homeless_unknown_is_asked_not_assumed():
    res = run(SNAP, unset=("homeless",))
    assert res.status == N and "homeless" in res.missing_facts


def test_domestic_violence_survivor_is_exempt_without_extra_proof():
    # 536.2: "Assign Qual. Code 10 without requiring additional verification if: ... Individual
    # is unable to work due to being a victim or survivor of domestic violence".
    res = run(SNAP, {"domestic_violence_survivor": True})
    assert res.status == E and met(res, "SNAP-EX-DV") is True
    hit = next(h for h in res.hits if h.rule_id == "SNAP-EX-DV")
    assert "None" in hit.evidence_needed[0]


def test_homelessness_and_domestic_violence_are_not_medicaid_exemptions():
    # 42 CFR 435.554(c) lists neither.
    assert run(MA, {"homeless": True, "domestic_violence_survivor": True}).status == R


# ---------- 2. SNAP: disability benefits (536.2, Qual Code 02) ----------


@pytest.mark.parametrize(
    "change",
    [
        {"receives_disability_benefits": True},
        # "VA Disability (10% or higher rating)"
        {"veteran": True, "va_disability_rating_10_plus": True},
        # a total (100%) rating is 10% or more
        {"veteran": True, "va_total_disability": True, "receives_disability_benefits": None},
    ],
)
def test_disability_benefit_or_va_rating_exempts_from_snap(change):
    res = run(SNAP, change)
    assert res.status == E and met(res, "SNAP-EX-DISABILITY-BENEFIT") is True


def test_veteran_without_a_rating_is_not_exempt_from_snap():
    # DHS briefing, Aug 26 2026: "Ended exemptions for veterans and current/former foster
    # youth ages 18-24."
    res = run(SNAP, {"veteran": True, "va_disability_rating_10_plus": False})
    assert res.status == R


def test_va_rating_of_10_does_not_exempt_from_medicaid():
    # 42 CFR 435.554(c)(4): "rated as 100 percent (total)". 536.2: the VA exemption "is only
    # applicable for SNAP PEER purposes".
    res = run(MA, {"veteran": True, "va_disability_rating_10_plus": True})
    assert res.status == R


# ---------- 3. SNAP: the rest of the Handbook list ----------


def test_expected_back_at_work_in_60_days_is_a_state_exemption():
    # 536 Appendix B: "Expected to return to work within 60 days (ETP Code 15)".
    res = run(SNAP, {"expects_return_to_work_60_days": True})
    assert res.status == E and met(res, "SNAP-EX-RETURN-60") is True
    pack = load_pack("PA").programs["snap"].exemptions
    assert next(e for e in pack if e.rule_id == "SNAP-EX-RETURN-60").status == "state-discretionary"


@pytest.mark.parametrize("age,expected", [(17, E), (18, R), (55, R), (60, R), (64, R), (65, E)])
def test_snap_work_rule_covers_ages_18_through_64(age, expected):
    # 536.1: "Age 18 through 64". 536.2: EM is "under age 18 or age 65 or older".
    assert run(SNAP, {"age": age}).status == expected


def test_former_foster_youth_exemption_ended_for_snap():
    assert run(SNAP, {"age": 22, "former_foster_youth_under_26": True}).status == R


@pytest.mark.parametrize("program,rule_id", [(SNAP, "SNAP-EX-TANF"), (MA, "MA-EX-TANF")])
def test_tanf_exempts_only_when_meeting_tanf_work_requirements(program, rule_id):
    # 7 CFR 273.7(b)(1)(iii): "subject to and complying with any work requirement under title
    # IV". DHS Medicaid page: "Meeting TANF work requirements".
    yes = run(program, {"receiving_tanf": True, "meeting_tanf_work_rules": True})
    assert yes.status == E and met(yes, rule_id) is True
    no = run(program, {"receiving_tanf": True, "meeting_tanf_work_rules": False})
    assert no.status == R and met(no, rule_id) is False
    unknown = run(program, {"receiving_tanf": True}, unset=("meeting_tanf_work_rules",))
    assert unknown.status == N and unknown.missing_facts == ["meeting_tanf_work_rules"]


# ---------- 4. Medicaid: the $580 test is household income ----------


def test_household_income_meets_the_test_when_own_earnings_do_not():
    # 42 CFR 435.552(f)(2): "the individual's MAGI-based income, for their MAGI-based
    # household". CM 710: "the total income of the countable people in your household".
    res = run(MA, {"monthly_earned_income": 200, "household_monthly_income": 900})
    assert res.status == C and met(res, "MA-CE-INCOME") is True


@pytest.mark.parametrize("household,expected", [(580, C), (579.99, R)])
def test_household_income_boundary(household, expected):
    change = {"monthly_earned_income": 0, "household_monthly_income": household}
    assert run(MA, change).status == expected


def test_low_own_earnings_with_household_income_unknown_is_not_a_no():
    res = run(MA, {"monthly_earned_income": 200}, unset=("household_monthly_income",))
    assert res.status == N and res.missing_facts == ["household_monthly_income"]


def test_own_earnings_of_580_are_enough_because_they_are_household_income():
    res = run(MA, {"monthly_earned_income": 580}, unset=("household_monthly_income",))
    assert res.status == C


# ---------- 5. Medicaid: the SNAP exclusion ----------


def test_selecting_snap_is_not_receiving_snap():
    # DHS FAQ 2: "SNAP recipients ... who also receive Medicaid are excluded".
    change = {"monthly_work_hours": 85, "receives_snap": False}
    res = run(MA, change, programs=[SNAP, MA])
    assert met(res, "MA-EX-SNAP") is False and res.status == C


def test_meeting_the_snap_work_rule_while_getting_snap_excludes():
    res = run(MA, {"monthly_work_hours": 85, "receives_snap": True}, programs=[SNAP, MA])
    assert met(res, "MA-EX-SNAP") is True and res.status == E


@pytest.mark.parametrize("programs", [[SNAP, MA], [MA]])
def test_three_time_limited_months_exclude(programs):
    # DHS FAQ 2: "People who are not meeting the SNAP work requirement but are receiving their
    # three months of time-limited SNAP benefits."
    res = run(MA, {"receives_snap": True, "snap_time_limited": True}, programs=programs)
    assert met(res, "MA-EX-SNAP") is True and res.status == E


def test_exempt_from_the_snap_work_rule_is_not_subject_to_it():
    # 42 CFR 435.554(c)(7): "... and is not exempt from a work requirement under such Act."
    change = {"receives_snap": True, "snap_time_limited": True, "homeless": True}
    res = run(MA, change, programs=[SNAP, MA])
    assert met(res, "MA-EX-SNAP") is False and res.status == R


def test_snap_receipt_unknown_is_asked():
    res = run(MA, unset=("receives_snap",), programs=[SNAP, MA])
    assert res.status == N and "receives_snap" in res.missing_facts


# ---------- 7. Students: approved programs are a program and a school ----------


@pytest.mark.parametrize(
    "program,school,expected",
    [
        ("trio_upward_bound", None, E),  # no school limit
        ("act_101", "Penn State University", E),
        ("chafee_etg", None, E),
        ("trio_sss", "University of Pittsburgh", E),
        ("trio_sss", "Pennsylvania Western University", E),
        ("trio_sss", "PennWest Edinboro", E),
        ("trio_sss", "Penn State University", R),  # "at the following IHEs only"
        ("trio_sss", None, N),  # unknown school: ask, never exempt
        ("trio_sss", "Pitt-Johnstown", N),  # may be a listed school written another way
        ("trio_mcnair", "University of Pittsburgh", E),
        ("trio_mcnair", "PennWest Clarion", R),  # McNair: University of Pittsburgh only
        ("kessler_scholars", "University of Pittsburgh", E),
        ("kessler_scholars", None, N),
        ("other", "University of Pittsburgh", R),
    ],
)
def test_approved_program_needs_the_right_school(program, school, expected):
    res = run(SNAP, {**STU, "ce_program": program, "school_name": school})
    assert res.status == expected, (program, school)
    if expected == N:
        assert res.missing_facts == ["school_name"]


def test_trio_with_no_program_named_is_never_exempt():
    res = run(SNAP, {**STU, "in_approved_ce_program": True})
    assert res.status == N and res.missing_facts == ["ce_program"]


def test_no_restricted_program_is_ever_exempt_without_a_listed_school():
    for program, schools in snap.CE_PROGRAMS.items():
        if schools is None:
            continue
        for school in (None, "", "Temple University", "Pitt Community College"):
            res = run(SNAP, {**STU, "ce_program": program, "school_name": school})
            assert res.status != E, (program, school)


# ---------- 8. Medically frail: five categories, no extra work test ----------


@pytest.mark.parametrize(
    "category",
    [
        "blind_or_ssa_disabled",
        "substance_use_disorder",
        "disabling_mental_disorder",
        "adl_limiting_disability",
        "serious_complex_condition",
    ],
)
def test_each_federal_category_is_enough_alone(category):
    # Massachusetts v. Oz: requiring impairment of the ability to comply "in addition to
    # falling within one of the five enumerated subcategories is contrary to law".
    res = run(MA, {category: True, "medically_frail": None, "has_disability": None})
    assert res.status == E and met(res, "MA-EX-FRAIL") is True


def test_a_disability_in_general_is_not_a_category():
    # The blind-14 case: a disability is reported, nothing else is known.
    res = run(MA, {"has_disability": True}, unset=("medically_frail",))
    assert res.status == N
    assert "adl_limiting_disability" in res.missing_facts


def test_disability_with_every_category_ruled_out_is_not_frail():
    no = dict.fromkeys(
        (
            "blind_or_ssa_disabled",
            "substance_use_disorder",
            "disabling_mental_disorder",
            "adl_limiting_disability",
            "serious_complex_condition",
        ),
        False,
    )
    assert run(MA, {"has_disability": True, **no}).status == R


def test_frail_rule_is_marked_contested_in_the_pack():
    pack = load_pack("PA")
    frail = next(e for e in pack.programs["medicaid"].exemptions if e.rule_id == "MA-EX-FRAIL")
    assert frail.status == "contested" and pack.sources[frail.source].status == "contested"


# ---------- policy pack and the false-OK count ----------


def test_new_sources_are_recorded_with_date_quote_and_status():
    sources = load_pack("PA").sources
    for key in ("pa_snap_handbook_536_2", "pa_dhs_briefing_2026_08_26"):
        src = sources[key]
        assert src.checked_on is not None and src.status in ("current", "contested")
        assert src.source_quote and len(src.source_quote.split()) < 25
    for src in sources.values():
        if src.source_quote:
            assert src.checked_on is not None and src.status is not None
            assert len(src.source_quote.split()) < 25


@pytest.mark.parametrize(
    "got,label,expected",
    [
        ("exempt", "at_risk", True),
        ("compliant", "needs_info", True),
        ("exempt", "compliant", False),  # both say the benefit is safe
        ("needs_info", "at_risk", False),  # cautious, not a false OK
        ("at_risk", "exempt", False),  # a false alarm, counted as a plain miss
    ],
)
def test_false_ok_definition(got, label, expected):
    assert is_false_ok(got, label) is expected


# ---------- interview: the new decisive facts can be asked, in English and Spanish ----------

NEW_DECISIVE_FACTS = (
    "homeless",
    "domestic_violence_survivor",
    "receives_disability_benefits",
    "expects_return_to_work_60_days",
    "meeting_tanf_work_rules",
    "household_monthly_income",
    "receives_snap",
    "snap_time_limited",
    "adl_limiting_disability",
    "blind_or_ssa_disabled",
    "disabling_mental_disorder",
    "ce_program",
    "school_name",
)


def test_new_decisive_facts_have_questions_in_both_languages():
    from app.ai.interview import DEMO_ORDER, QUESTION_ORDER, QUESTIONS
    from app.schemas import Lang

    kinds = dict(QUESTION_ORDER)
    for field in NEW_DECISIVE_FACTS:
        assert field in kinds and field in DEMO_ORDER, field
        en, es = QUESTIONS[field][Lang.en], QUESTIONS[field][Lang.es]
        assert en.count("?") == 1 and es.count("?") == 1 and es.startswith("¿"), field
        assert en != es


def test_scripted_interview_asks_a_snap_person_about_homelessness_before_at_risk():
    from app.ai.interview import demo_plan

    data = {**BASE, "programs": ["snap"], "homeless": None, "domestic_violence_survivor": None}
    plan = demo_plan(Facts(**data))
    assert "homeless" in plan and "domestic_violence_survivor" in plan


@pytest.mark.parametrize(
    "said,expected",
    [
        ("Act 101", "act_101"),
        ("TRIO Student Support Services", "trio_sss"),
        ("the McNair program", "trio_mcnair"),
        ("TRIO", None),  # which TRIO program? Never guessed.
        ("I do not know", None),
        ("Honors college", "other"),
    ],
)
def test_program_answer_is_never_guessed(said, expected):
    from app.ai.interview import parse_answer

    assert parse_answer("program", said, "ce_program") == expected


def test_household_income_is_asked_when_own_pay_is_short():
    from app.ai.interview import demo_plan

    data = {**BASE, "monthly_earned_income": 200, "household_monthly_income": None}
    # The renewal month comes last: it never decides a status (issue #85).
    assert demo_plan(Facts(**data)) == ["household_monthly_income", "renewal_month"]
