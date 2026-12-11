"""SNAP work rules in PA: the ABAWD time limit and the higher-education student rule.

ABAWD ("able-bodied adult without dependents"): 7 U.S.C. 2015(o) as amended by H.R. 1
(Pub. L. 119-21) sec. 10102. Adults 18-64 must work or train 80 hours a month (20 a week,
averaged monthly) or they can only get SNAP for 3 months in 3 years. PA DHS applied the
H.R. 1 changes on Nov 1 2025 (age 18-64, child under 14).
Students: 7 U.S.C. 2015(e) and 7 CFR 273.5. A person 18-49 enrolled at least half-time in
higher education can't get SNAP unless they meet a student exemption.
"""

from ..schemas import Facts, Program
from .base import (
    FEDERAL_MIN_WAGE,
    WORK_HOURS_PER_MONTH,
    Context,
    Kind,
    Rule,
    Tri,
    any_true,
    fmt_hours,
    hours_at_least,
    hours_total,
    school_half_time_or_more,
)

P = Program.snap

# 7 U.S.C. 2015(d)(2)(D) / 7 CFR 273.7(b)(1)(vii): working 30 hrs/week, or earning 30 x
# federal minimum wage per week ($217.50, the figure PA DHS quotes), exempts from work
# rules. Converted to monthly with FNS's 4.3 weeks/month factor (7 CFR 273.10(c)(2)).
WEEKS_PER_MONTH = 4.3
EXEMPT_WEEKLY_EARNINGS = 30 * FEDERAL_MIN_WAGE
EXEMPT_MONTHLY_EARNINGS = round(EXEMPT_WEEKLY_EARNINGS * WEEKS_PER_MONTH, 2)  # 935.25
EXEMPT_MONTHLY_HOURS = 30 * WEEKS_PER_MONTH  # 129

# 7 CFR 273.2(h)(1)(i)(C): at least 10 days from the agency's request to give verification.
NOTICE_RESPONSE_DAYS = 10

# ---------- sources ----------
USC_2015 = "https://www.law.cornell.edu/uscode/text/7/2015"
CFR_273_5 = "https://www.ecfr.gov/current/title-7/section-273.5"
CFR_273_7 = "https://www.ecfr.gov/current/title-7/section-273.7"
CFR_273_24 = "https://www.ecfr.gov/current/title-7/section-273.24"
PA_ABAWD = "https://www.pa.gov/agencies/dhs/resources/snap/snap-work-requirements-abawds"
FNS_STUDENTS = "https://www.fns.usda.gov/snap/students"

NOTES = """\
Uncertainties and choices (SNAP):
- Age: statute says the time limit doesn't apply to people "under 18 or over 65". PA DHS and
  FNS read it as ages 18-64 (as "over 50" was read as 18-49 before). We use 18-64. The eCFR
  text of 273.24(c) still says 55 and has not caught up with H.R. 1.
- Homeless: PA DHS's ABAWD page still lists homelessness as an exemption with no end date,
  but H.R. 1 sec. 10102 rewrote 2015(o)(3) and dropped it, along with veterans and former
  foster youth (PA marks those two as ending 10/31/2025). We follow the statute and do not
  count homelessness. Confirm with the CAO.
- PA also lists "unable to work because of domestic violence" and "temporarily unemployed and
  expect to return within 60 days". These look like state good-cause or discretionary
  exemptions. Facts has no fields for them; not modeled.
- Pregnancy: SNAP exempts pregnancy only. We read `pregnant` first. If it is unknown we fall
  back to pregnant_or_postpartum: False means not pregnant; True can't tell pregnant from
  postpartum, so the result is "can't tell" and we ask about `pregnant`.
- parent_of_child_under_18 is the pre-H.R. 1 rule. Since Nov 1 2025 only a child under 14
  counts. We use parent_of_child_under_14; under_18=False implies under_14=False.
- Student rule: `higher_education_student` says the person is at least half-time in college.
  If it is unknown we assume a person enrolled half-time or more is in higher education, but
  the rule then never says "no" (only "can't tell") and asks about higher_education_student.
  Exemptions we can see: work_study (federal or state work-study), paid work 20 hrs/week (80 a
  month), unfit for work, and a child (can't tell which age band, see below). When the person is
  a confirmed college student 18-49 and every one of those is known to be no, the rule fails
  (at_risk). TANF and placement in a job-training program are not modeled, so the "no" text
  tells the person to mention them to the CAO.
- Student exemption for a parent depends on child age (under 6, or 6-11 without child care,
  or single full-time parent of a child under 12). We only know "under 14", so a parent gives
  "can't tell".
- Volunteer hours count as "unpaid work" (7 CFR 273.24(a)(2)(iii)). PA sets required
  workfare hours case by case; we use 80 combined.
- Not modeled (no Facts field): TANF compliance, the 3-countable-months clock, area waivers
  and discretionary exemptions.
"""


def _flag(name: str):
    return lambda facts, _ctx: getattr(facts, name)


def _age_out_of_range(facts: Facts, _: Context) -> Tri:
    return None if facts.age is None else not (18 <= facts.age <= 64)


def _child_under_14(facts: Facts, _: Context) -> Tri:
    if facts.parent_of_child_under_14 is None and facts.parent_of_child_under_18 is False:
        return False
    return facts.parent_of_child_under_14


def _pregnant(facts: Facts, _: Context) -> Tri:
    if facts.pregnant is not None:
        return facts.pregnant
    # Older clients only send pregnant_or_postpartum. False is a clear "no"; True is ambiguous.
    return False if facts.pregnant_or_postpartum is False else None


def _works_30(facts: Facts, _: Context) -> Tri:
    hours = facts.monthly_work_hours
    income = facts.monthly_earned_income
    return any_true(
        None if hours is None else hours >= EXEMPT_MONTHLY_HOURS,
        None if income is None else income >= EXEMPT_MONTHLY_EARNINGS,
    )


def _student_child(facts: Facts) -> Tri:
    """Child-based student exemptions need a child under 12. We only know "under 14"."""
    if facts.parent_of_child_under_14 is False or facts.parent_of_child_under_18 is False:
        return False
    return None


def _student_rule_ok(facts: Facts, _: Context) -> Tri:
    """True = the student rule doesn't block SNAP; False = it does (see NOTES)."""
    if facts.age is not None and not (18 <= facts.age <= 49):
        return True
    if facts.higher_education_student is False:
        return True
    if facts.higher_education_student is None and school_half_time_or_more(facts) is False:
        return True
    # 7 CFR 273.5(b) exemptions we can see.
    hours = facts.monthly_work_hours
    exemption = any_true(
        facts.work_study,  # 273.5(b)(6)(ii)
        None if hours is None else hours >= WORK_HOURS_PER_MONTH,  # 273.5(b)(6)(i)
        facts.medically_frail,  # 273.5(b)(2)
        facts.has_disability,
        _student_child(facts),  # 273.5(b)(5), (7), (8)
    )
    if exemption is True:
        return True
    if exemption is False and facts.higher_education_student is True and facts.age is not None:
        return False
    return None


def _student_yes(f: Facts) -> str:
    if f.age is not None and not (18 <= f.age <= 49):
        return "The SNAP college student rule is only for ages 18 to 49, so it does not apply."
    if f.higher_education_student is False or (
        f.higher_education_student is None and school_half_time_or_more(f) is False
    ):
        return (
            "You are not a college student at least half-time, so the SNAP college student "
            "rule does not apply."
        )
    if f.work_study is True:
        return (
            "You have a Work-Study job. That is a student exemption, so the SNAP college "
            "student rule does not stop you from getting SNAP."
        )
    return (
        "You meet a student exemption, so the SNAP college student rule does not stop you "
        "from getting SNAP."
    )


def _hours_text(f: Facts) -> str:
    total, _ = hours_total(f)
    return (
        f"You told us about {total:g} hours a month of work, volunteering or job training "
        f"(work {fmt_hours(f.monthly_work_hours)}, volunteer "
        f"{fmt_hours(f.monthly_volunteer_hours)}, training "
        f"{fmt_hours(f.monthly_job_training_hours)})."
    )


RULES: list[Rule] = [
    Rule(
        rule_id="SNAP-SCOPE-AGE",
        program=P,
        kind=Kind.exemption,
        title="Age outside 18 to 64",
        citation_url=USC_2015,
        facts=("age",),
        predicate=_age_out_of_range,
        yes=lambda f: (
            f"The SNAP work rule is for adults 18 to 64. You are {f.age}, so it "
            "does not apply to you."
        ),
        no="You are between 18 and 64, so the SNAP work rule can apply to you unless "
        "another exemption fits.",
        unknown="We need your age. The SNAP work rule covers adults 18 to 64.",
        evidence_needed=("ID or birth certificate showing your age",),
    ),
    Rule(
        rule_id="SNAP-EX-UNFIT",
        program=P,
        kind=Kind.exemption,
        title="Physically or mentally unable to work",
        citation_url=USC_2015,
        facts=("medically_frail", "has_disability"),
        predicate=lambda f, _: any_true(f.medically_frail, f.has_disability),
        yes="A health problem or disability keeps you from working. You do not have to meet "
        "the SNAP work rule. You do not need to get disability benefits for this to count.",
        no="You did not tell us about a health problem that keeps you from working.",
        unknown="Does a physical or mental health problem keep you from working? If yes, "
        "you do not have to meet the SNAP work rule.",
        evidence_needed=("Doctor's statement that you can't work, or a disability award letter",),
    ),
    Rule(
        rule_id="SNAP-EX-CHILD",
        program=P,
        kind=Kind.exemption,
        title="Responsible for a child under 14 in your SNAP household",
        citation_url=USC_2015,
        facts=("parent_of_child_under_14",),
        predicate=_child_under_14,
        yes="You care for a child under 14 who lives with you. You do not have to meet the "
        "SNAP work rule.",
        no="You do not have a child under 14 in your home. Since November 2025, older "
        "children no longer count for this exemption.",
        unknown="Do you care for a child under 14 who lives with you? If yes, you do not "
        "have to meet the SNAP work rule.",
        evidence_needed=("Birth certificate or school record showing the child lives with you",),
    ),
    Rule(
        rule_id="SNAP-EX-PREGNANT",
        program=P,
        kind=Kind.exemption,
        title="Pregnant",
        citation_url=USC_2015,
        facts=("pregnant",),
        predicate=_pregnant,
        yes="You are pregnant, so you do not have to meet the SNAP work rule.",
        no="You are not pregnant, so this exemption does not fit.",
        unknown="Are you pregnant right now? Pregnancy exempts you from the SNAP work rule. "
        "Having had a baby recently does not count for SNAP.",
        evidence_needed=("Note from your doctor or clinic confirming pregnancy",),
    ),
    Rule(
        rule_id="SNAP-EX-TRIBAL",
        program=P,
        kind=Kind.exemption,
        title="American Indian, Urban Indian or California Indian",
        citation_url=USC_2015,
        facts=("tribal_member",),
        predicate=_flag("tribal_member"),
        yes="You are an American Indian. Since H.R. 1, you do not have to meet the SNAP work rule.",
        no="You are not a tribal member, so this exemption does not fit.",
        unknown="Are you an American Indian or Alaska Native? If yes, you do not have to "
        "meet the SNAP work rule.",
        evidence_needed=("Tribal enrollment card or IHS eligibility letter",),
    ),
    Rule(
        rule_id="SNAP-EX-CAREGIVER",
        program=P,
        kind=Kind.exemption,
        title="Caring for a person who can't care for themselves",
        citation_url=CFR_273_7,
        facts=("caregiver_of_disabled_person",),
        predicate=_flag("caregiver_of_disabled_person"),
        yes="You are needed at home to care for someone who is ill or disabled. You do not "
        "have to meet the SNAP work rule.",
        no="You did not say you care for someone who is ill or disabled.",
        unknown="Are you needed at home to care for someone who is ill or disabled? If yes, "
        "you do not have to meet the SNAP work rule.",
        evidence_needed=("Doctor's statement that the person needs your care",),
    ),
    Rule(
        rule_id="SNAP-EX-UC",
        program=P,
        kind=Kind.exemption,
        title="Getting (or applied for) Unemployment Compensation",
        citation_url=CFR_273_7,
        facts=("receiving_unemployment",),
        predicate=_flag("receiving_unemployment"),
        yes="You get or applied for unemployment benefits. You do not have to meet the SNAP "
        "work rule while you follow the unemployment rules.",
        no="You are not getting unemployment benefits, so this exemption does not fit.",
        unknown="Do you get unemployment benefits, or did you apply? If yes, you may not "
        "have to meet the SNAP work rule.",
        evidence_needed=("Unemployment Compensation award or application notice",),
    ),
    Rule(
        rule_id="SNAP-EX-SUD-TREATMENT",
        program=P,
        kind=Kind.exemption,
        title="In a drug or alcohol treatment program",
        citation_url=CFR_273_7,
        facts=("in_sud_treatment",),
        predicate=_flag("in_sud_treatment"),
        yes="You are in a drug or alcohol treatment program, so you do not have to meet the "
        "SNAP work rule.",
        no="You are not in a drug or alcohol treatment program.",
        unknown="Are you in a drug or alcohol treatment program? If yes, you do not have to "
        "meet the SNAP work rule.",
        evidence_needed=("Letter from your treatment program",),
    ),
    Rule(
        rule_id="SNAP-EX-WORK30",
        program=P,
        kind=Kind.exemption,
        title=f"Working 30 hours a week or earning ${EXEMPT_WEEKLY_EARNINGS:.2f} a week",
        citation_url=CFR_273_7,
        facts=("monthly_work_hours", "monthly_earned_income"),
        predicate=_works_30,
        yes=f"You work about 30 hours a week or earn at least ${EXEMPT_WEEKLY_EARNINGS:.2f} a "
        f"week (about ${EXEMPT_MONTHLY_EARNINGS:,.2f} a month). People who work that much "
        "are exempt from the SNAP work rule.",
        no=f"You work less than 30 hours a week and earn less than "
        f"${EXEMPT_WEEKLY_EARNINGS:.2f} a week, so this exemption does not fit.",
        unknown=f"How much do you work and earn? Earning ${EXEMPT_WEEKLY_EARNINGS:.2f} a week "
        "or working 30 hours a week makes you exempt.",
        evidence_needed=("Recent pay stubs",),
    ),
    Rule(
        rule_id="SNAP-EX-STUDENT",
        program=P,
        kind=Kind.exemption,
        title="Enrolled in school or training at least half-time",
        citation_url=PA_ABAWD,
        facts=("enrolled_in_school", "school_enrollment_level"),
        predicate=lambda f, _: school_half_time_or_more(f),
        yes="You go to school at least half-time, which takes care of the SNAP work rule. "
        "College students also have to pass a separate student rule (see below).",
        no="You are not in school at least half-time, so school does not meet the SNAP "
        "work rule by itself.",
        unknown="Are you in school or training at least half-time? That meets the SNAP work rule.",
        evidence_needed=("Enrollment verification letter from your school",),
    ),
    Rule(
        rule_id="SNAP-CE-HOURS",
        program=P,
        kind=Kind.compliance,
        title="80 hours a month of work, volunteering or a work program",
        citation_url=CFR_273_24,
        facts=("monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours"),
        predicate=lambda f, _: hours_at_least(f, WORK_HOURS_PER_MONTH),
        yes=lambda f: _hours_text(f) + " That is at least 80, so you meet the SNAP work rule.",
        no=lambda f: (
            _hours_text(f) + " SNAP needs 80 hours a month (20 a week). If you "
            "miss it, you can only get SNAP for 3 months in 3 years."
        ),
        unknown=lambda f: (
            _hours_text(f) + " We need the rest of your hours to know if you reach 80."
        ),
        evidence_needed=(
            "Pay stubs or employer letter showing hours",
            "Letter from your volunteer site or training program showing hours",
        ),
    ),
    Rule(
        rule_id="SNAP-STUDENT-ELIG",
        program=P,
        kind=Kind.gate,
        title="College student rule (ages 18 to 49, half-time or more)",
        citation_url=CFR_273_5,
        # Also reads enrolled_in_school / school_enrollment_level / parent_of_child_under_18 as
        # fallbacks; only these are asked about.
        facts=(
            "age",
            "higher_education_student",
            "work_study",
            "monthly_work_hours",
            "medically_frail",
            "has_disability",
            "parent_of_child_under_14",
        ),
        predicate=_student_rule_ok,
        yes=_student_yes,
        no="You are a college student age 18 to 49, going at least half-time, and we did not "
        "find a student exemption (Work-Study, paid work 20 hours a week, a disability, or "
        "caring for a young child). College students need one to get SNAP. If you get TANF "
        "or were placed in a job-training program, tell your County Assistance Office.",
        unknown="College students 18 to 49 who go half-time or more can only get SNAP if "
        "they meet a student exemption. Common ones: Federal Work-Study, working 20 hours a "
        "week, caring for a child under 6, a disability, or getting TANF. If your campus job "
        "is Work-Study, you may qualify. Ask your financial aid office.",
        evidence_needed=(
            "Financial aid letter showing Federal Work-Study, if you have it",
            "Pay stubs showing 20 hours a week of work, if you work that much",
        ),
    ),
]
