"""SNAP work rules in PA: the ABAWD time limit and the higher-education student rule.

ABAWD ("able-bodied adult without dependents"): 7 U.S.C. 2015(o) as amended by H.R. 1
(Pub. L. 119-21) sec. 10102. Adults 18-64 must work or train 80 hours a month (20 a week,
averaged monthly) or they can only get SNAP for 3 months in 3 years. PA DHS applied the
H.R. 1 changes on Nov 1 2025 (age 18-64, child under 14).
PA's own rules are in the DHS SNAP Handbook, chapter 536 (PA calls ABAWDs "PEERs"). Section
536.2 lists the Qual Codes a caseworker assigns, in order; the exemption rules below follow
that list. Read Dec 11-12 2026 (536.2 "Updated February 12, 2026").
Students: 7 U.S.C. 2015(e) and 7 CFR 273.5. A person 18-49 enrolled at least half-time in
higher education can't get SNAP unless they meet a student exemption.
"""

from app.rules.base import (
    FEDERAL_MIN_WAGE,
    PACK,
    WORK_HOURS_PER_MONTH,
    Context,
    Kind,
    Rule,
    Tri,
    any_true,
    at_least,
    fmt_hours,
    hours_at_least,
    hours_total,
    school_half_time_or_more,
)
from app.schemas import Facts, Program

P = Program.snap

# 7 U.S.C. 2015(d)(2)(D) / 7 CFR 273.7(b)(1)(vii): working 30 hrs/week, or earning 30 x
# federal minimum wage per week ($217.50, the figure PA DHS quotes), exempts from work
# rules. Converted to monthly with FNS's 4.3 weeks/month factor (7 CFR 273.10(c)(2)).
WEEKS_PER_MONTH = PACK.shared_value("weeks_per_month")
EXEMPT_WEEKLY_HOURS = PACK.param("snap", "exempt_weekly_work_hours")
EXEMPT_WEEKLY_EARNINGS = EXEMPT_WEEKLY_HOURS * FEDERAL_MIN_WAGE
EXEMPT_MONTHLY_EARNINGS = round(EXEMPT_WEEKLY_EARNINGS * WEEKS_PER_MONTH, 2)  # 935.25
EXEMPT_MONTHLY_HOURS = EXEMPT_WEEKLY_HOURS * WEEKS_PER_MONTH  # 129

# 7 CFR 273.2(h)(1)(i)(C): at least 10 days from the agency's request to give verification.
NOTICE_RESPONSE_DAYS = PACK.notice_days("snap")
AGE_MIN = PACK.param("snap", "age_min")
AGE_MAX = PACK.param("snap", "age_max")
STUDENT_AGE_MIN = PACK.param("snap", "student_age_min")
STUDENT_AGE_MAX = PACK.param("snap", "student_age_max")

# ---------- sources ----------
USC_2015 = "https://www.law.cornell.edu/uscode/text/7/2015"
CFR_273_5 = "https://www.ecfr.gov/current/title-7/section-273.5"
CFR_273_7 = "https://www.ecfr.gov/current/title-7/section-273.7"
CFR_273_24 = "https://www.ecfr.gov/current/title-7/section-273.24"
PA_ABAWD = "https://www.pa.gov/agencies/dhs/resources/snap/snap-work-requirements-abawds"
FNS_STUDENTS = "https://www.fns.usda.gov/snap/students"
PA_STUDENTS = "https://www.pa.gov/agencies/dhs/resources/snap/snap-college-students.html"
PA_CE_PROGRAMS = (
    "https://www.pa.gov/agencies/dhs/resources/snap/snap-college-employability-programs.html"
)
# PA DHS SNAP Handbook (Office of Income Maintenance policy manual). Served over http only.
_HB = "http://services.dpw.state.pa.us/oimpolicymanuals/snap"
_HB_536 = f"{_HB}/536_Pennsylvanians_with_Employment_and_or_Engagement_Requirements_(PEERs)"
HB_536_2 = f"{_HB_536}/536.2_PEER_Exemptions.htm"
HB_536_B = f"{_HB_536}/Appendix_B__15_Percent_Exemptions.htm"
HB_535_3 = f"{_HB}/535_SNAP_Employment_and_Training/535_2_Participation_Status_and_Codes.htm"
HB_514_A = f"{_HB}/514_Students/514_Appendix_A.htm"
# Policy Clarification PFS-22526-536 (June 23 2026), "Clarifying Chronic Homelessness".
HB_PC_HOMELESS = (
    f"{_HB}/assets/docs/PC%20-%20Clarifying%20Chronic%20Homelessness%20for%20the%20"
    "Supplemental%20Nutrition%20Assistance%20Program%20(SNAP).docx"
)
CFR_273_15 = "https://www.ecfr.gov/current/title-7/section-273.15"
PA_CODE_275_3 = (
    "https://www.pacodeandbulletin.gov/Display/pacode?file=/secure/pacode/data/055/"
    "chapter275/s275.3.html"
)


def cfr_273_5(par: str) -> str:
    """Deep link to a paragraph of 7 CFR 273.5, e.g. "b)(6"."""
    return f"{CFR_273_5}#p-273.5({par})"


# PA DHS: a meal plan of 10 or fewer meals a week (averaged over the term) does not block SNAP.
MAX_MEAL_PLAN_MEALS_PER_WEEK = PACK.param("snap", "max_meal_plan_meals_per_week")
# 55 Pa. Code 275.3(b)(4) and 7 CFR 273.15(g): 90 days from the CAO's action to ask for a
# SNAP fair hearing.
SNAP_FAIR_HEARING_DAYS = PACK.notice_days("snap", "fair_hearing_days")

NOTES = """\
Uncertainties and choices (SNAP):
- Age: statute says the time limit doesn't apply to people "under 18, or over 65". The PA
  Handbook settles how PA reads it: 536.1 "Age 18 through 64"; 536.2 status EM is "under age
  18 or age 65 or older". So ages 55 to 64 are covered. The eCFR text of 273.24(c) still says
  55 and still lists homeless, veterans and foster youth; it has not caught up with H.R. 1.
- Veterans and former foster youth: ended. They are not in the 536.2 Qual Code list, and DHS's
  Aug 26 2026 briefing says "Ended exemptions for veterans and current/former foster youth
  ages 18-24". A veteran with a VA rating of 10% or more is exempt through Qual Code 02.
- Homeless: every homeless person is exempt in PA (Policy Clarification PFS-22526-536: "all
  homeless individuals are exempt from the PEER time limit regardless of how long"). Chronic
  homelessness (6 months, or 9 of the last 24 months) is the federal "unable to work" exemption
  (Qual Code 10, no extra proof). Shorter homelessness is a state discretionary exemption (ETP
  16, Qual Code 9). The state has a limited number of those (536.24), so the text says so.
- Domestic violence: Qual Code 10, "without requiring additional verification" (536.2).
- Disability benefits: Qual Code 02 covers "Social Security Disability, SSI, VA Disability (10%
  or higher rating)" and other public or private disability benefits. The VA rating must be
  the veteran's own, not a survivor's. va_total_disability=True implies 10% or more;
  veteran=False implies no VA rating.
- TANF: ETP code 12 / 7 CFR 273.7(b)(1)(iii), "subject to and complying with any work
  requirement under title IV". We read meeting_tanf_work_rules; receiving_tanf=False means no.
- Expected back at work within 60 days (ETP 15) is a state discretionary exemption with three
  conditions (536 Appendix B): worked in the last six months (or just finished an E&T training
  activity), expects 20+ hours a week within 60 days, and not eligible for the one-time three
  extra months (EB-21). We ask the first two as one question and say the third in the text.
- In the Handbook's list but not modeled (no Facts field): migrant or seasonal farmworker
  under contract to start within 30 days (ETP 21), travel time over two hours round trip (ETP
  19, discretionary), expedited SNAP pending verification (Qual Code 16), good cause for
  missed hours (536.23), regaining eligibility (536.25).
- The fixed three-year period (January 1 2024 through December 31 2026, then a new count)
  is in rules/time_model.py (issue #85). A person's own countable months, "exempt until the
  next renewal" (536.2, losing an exemption) and regaining eligibility (536.25) are not
  computed: they depend on DHS's clock, which a person cannot read off a notice. Nothing
  here counts months.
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
  or single full-time parent of a child under 12): child_under_6, child_6_to_11_without_care,
  single_parent_child_under_12. If all are unknown and we only know "child under 14", the result
  is "can't tell". No child under 14 (or under 18) means all three are no.
- PA phrases the single-parent exemption as "child age 6-11"; 7 CFR 273.5(b)(10) says "under
  12". We follow the regulation (a child under 6 is covered by (b)(8) anyway).
- Each student exemption is its own rule (kind student_exemption, SNAP-STU-*), shown only for
  people who are or may be college students. SNAP-STUDENT-ELIG combines them.
- receiving_tanf and in_approved_ce_program only count when known to be yes. Unknown does not
  hold the result at "can't tell", so older facts (before these fields existed) score as before;
  the interview asks about both for students.
- Approved programs (Handbook 514 Appendix A; DHS college students page): the program has to
  be named in ce_program. TRIO Student Support Services, TRIO McNair and Kessler Scholars
  count only at the schools DHS names, so they also need school_name. A "yes" with no program
  named, a restricted program with no school, or a school that only resembles a listed one
  (a branch campus, another spelling) is "can't tell", never exempt. A program that is not on
  the list, or a restricted program at a clearly different school, is "no" (the list is not
  exhaustive; the text says to ask the CAO).
- Meal plan (PA DHS college student page): no meal plan, or 10 or fewer meals a week averaged
  over the semester. More than 10 a week means the student can't get SNAP on their own; this
  matches the federal rule that a plan giving most of a person's meals (more than half of three
  meals a day) makes them an institutional resident (7 CFR 273.1). Unknown is not held against
  the person (soft gate).
- Not modeled: self-employed earning 20 x federal minimum wage a week ($145, 273.5(b)(5)),
  on-the-job training (273.5(b)(7)), community college career majors (PA).
- Volunteer hours count as "unpaid work" (7 CFR 273.24(a)(2)(iii)). PA sets required
  workfare hours case by case; we use 80 combined.
- Area waivers: none. 536.21: "As of October 2025 ... no areas are currently waived."
"""


def _flag(name: str):
    return lambda facts, _ctx: getattr(facts, name)


def _age_out_of_range(facts: Facts, _: Context) -> Tri:
    return None if facts.age is None else not (AGE_MIN <= facts.age <= AGE_MAX)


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


def _disability_benefit(f: Facts, _: Context) -> Tri:
    """Qual Code 02: gets a disability benefit, or has a VA rating of 10% or more."""
    va = f.va_disability_rating_10_plus
    if va is None:
        if f.va_total_disability is True:
            va = True
        elif f.veteran is False:
            va = False
    if f.receives_disability_benefits is True or va is True:
        return True
    # The interview question for receives_disability_benefits names VA disability, so a "no"
    # there settles it unless a VA rating was reported separately.
    return f.receives_disability_benefits


def _tanf_work(f: Facts, _: Context) -> Tri:
    if f.meeting_tanf_work_rules is not None:
        return f.meeting_tanf_work_rules
    return False if f.receiving_tanf is False else None


def _tanf_missing(f: Facts) -> list[str]:
    if f.receiving_tanf is None:
        return ["receiving_tanf"]
    return ["meeting_tanf_work_rules"] if f.meeting_tanf_work_rules is None else []


# ---------- DHS-approved programs that increase employability ----------
# SNAP Handbook 514 Appendix A ("Updated March 4, 2025") and the DHS college students page,
# both read Dec 11-12 2026. Value: None = any school; otherwise the only schools that count.
PITT = ("university of pittsburgh",)
PENNWEST = (
    "pennsylvania western university",
    "pennwest university",
    "pennwest",
    "pennwest california",
    "pennwest clarion",
    "pennwest edinboro",
)
CE_PROGRAMS: dict[str, tuple[str, ...] | None] = {
    "trio_upward_bound": None,
    "gear_up": None,
    "elect": None,
    "title_ii_adult_basic_education": None,
    "chafee_etg": None,
    "act_101": None,
    "fostered": None,
    # "TRIO Student Support Services (SSS) programs at the following IHEs only"
    "trio_sss": PITT + PENNWEST,
    # "TRIO McNair Scholars Program at the following IHE only: University of Pittsburgh"
    "trio_mcnair": PITT,
    # "Kessler Scholars program at the following IHE only: University of Pittsburgh"
    "kessler_scholars": PITT,
}
CE_PROGRAM_OTHER = "other"
# A school name containing one of these may be a listed school written another way.
_PITT_HINTS = ("pitt",)
_PENNWEST_HINTS = (
    "pennwest",
    "penn west",
    "pennsylvania western",
    "clarion",
    "edinboro",
    "california university",
)


def _norm_school(name: str) -> str:
    return " ".join(name.lower().replace(",", " ").replace("-", " ").split())


def approved_ce_program(f: Facts) -> Tri:
    """True only for a named DHS-approved program at a school DHS approved it for."""
    if f.ce_program is None:
        # "Yes" with no program named can't be checked against the list.
        return None if f.in_approved_ce_program is True else f.in_approved_ce_program
    if f.ce_program not in CE_PROGRAMS:
        return False  # "other" or an unknown key: not on DHS's list
    schools = CE_PROGRAMS[f.ce_program]
    if schools is None:
        return True
    if f.school_name is None or not f.school_name.strip():
        return None
    # Exact names only. A branch campus or an unusual spelling is "can't tell", never exempt.
    school = _norm_school(f.school_name)
    if school in schools:
        return True
    hints = _PITT_HINTS + (_PENNWEST_HINTS if PENNWEST[0] in schools else ())
    return None if any(hint in school for hint in hints) else False


def _ce_named(f: Facts) -> bool:
    return f.in_approved_ce_program is True or f.ce_program is not None


def is_student(f: Facts) -> Tri:
    """At least half-time in higher education (fallback: enrolled half-time or more)."""
    if f.higher_education_student is not None:
        return f.higher_education_student
    return None if school_half_time_or_more(f) is not False else False


def student_rule_applies(f: Facts) -> Tri:
    """True if the 7 CFR 273.5 student rule covers this person (student, ages 18-49)."""
    if f.age is not None and not (STUDENT_AGE_MIN <= f.age <= STUDENT_AGE_MAX):
        return False
    student = is_student(f)
    if student is False:
        return False
    if f.higher_education_student is True and f.age is not None:
        return True
    return None


def _no_young_children(f: Facts) -> bool:
    return f.parent_of_child_under_14 is False or f.parent_of_child_under_18 is False


def _kid(f: Facts, name: str) -> Tri:
    v = getattr(f, name)
    if v is None and _no_young_children(f):
        return False
    return v


def _stu_age(f: Facts, _: Context) -> Tri:
    return None if f.age is None else (f.age < STUDENT_AGE_MIN or f.age > STUDENT_AGE_MAX)


def _stu_work20(f: Facts, _: Context) -> Tri:
    return at_least(f.monthly_work_hours, WORK_HOURS_PER_MONTH)


def _stu_single_parent(f: Facts, _: Context) -> Tri:
    single = _kid(f, "single_parent_child_under_12")
    if single is not True:
        return single
    level = f.school_enrollment_level
    return None if level is None else level == "full_time"


def _stu_child_any(f: Facts) -> Tri:
    return any_true(
        _kid(f, "child_under_6"),
        _kid(f, "child_6_to_11_without_care"),
        _stu_single_parent(f, Context()),
    )


def _student_rule_ok(facts: Facts, _: Context) -> Tri:
    """True = the student rule doesn't block SNAP; False = it does (see NOTES)."""
    applies = student_rule_applies(facts)
    if applies is False:
        return True
    exemption = any_true(
        facts.work_study,  # 273.5(b)(6)
        _stu_work20(facts, Context()),  # 273.5(b)(5)
        facts.medically_frail,  # 273.5(b)(2)
        facts.has_disability,
        _stu_child_any(facts),  # 273.5(b)(8), (9), (10)
    )
    # 273.5(b)(3) TANF and (b)(11) approved programs: only a known "yes" counts (see NOTES).
    program = approved_ce_program(facts)
    if exemption is True or facts.receiving_tanf is True or program is True:
        return True
    if program is None and _ce_named(facts):
        return None  # says they are in a program, but which one or which school is unknown
    if exemption is False and applies is True:
        return False
    return None


def _student_missing(f: Facts) -> list[str]:
    out = [n for n in ("age", "higher_education_student") if getattr(f, n) is None]
    if _ce_named(f) and approved_ce_program(f) is None:
        out.append("ce_program" if f.ce_program is None else "school_name")
    out += [
        n
        for n in ("work_study", "monthly_work_hours", "medically_frail", "has_disability")
        if getattr(f, n) is None
    ]
    if f.parent_of_child_under_14 is None and not _no_young_children(f):
        out.append("parent_of_child_under_14")
    elif f.parent_of_child_under_14 is True:
        out += [
            n
            for n in ("child_under_6", "child_6_to_11_without_care", "single_parent_child_under_12")
            if getattr(f, n) is None
        ]
    # TANF and approved programs only count when yes, so they are not "missing" (the interview
    # still asks students about them).
    return out


def student_exemption_met(f: Facts) -> bool:
    """The person is a college student 18-49 and meets a 273.5(b) exemption."""
    return student_rule_applies(f) is True and _student_rule_ok(f, Context()) is True


def _meal_plan_ok(f: Facts, _: Context) -> Tri:
    if is_student(f) is False:
        return True
    meals = f.meal_plan_meals_per_week
    return None if meals is None else meals <= MAX_MEAL_PLAN_MEALS_PER_WEEK


def _student_yes(f: Facts) -> str:
    if f.age is not None and not (STUDENT_AGE_MIN <= f.age <= STUDENT_AGE_MAX):
        return "The SNAP college student rule is only for ages 18 to 49, so it does not apply."
    if student_rule_applies(f) is False:
        return (
            "You are not a college student at least half-time, so the SNAP college student "
            "rule does not apply."
        )
    if f.work_study is True:
        return (
            "You have a Work-Study job. That is a student exemption (it counts no matter how "
            "many hours you work or how much you earn), so the SNAP college student rule does "
            "not stop you from getting SNAP."
        )
    if approved_ce_program(f) is True:
        return (
            "You are in a program on the DHS-approved list (like Act 101, TRIO Upward Bound or "
            "a Chafee grant). That is a student exemption, so the SNAP college student rule "
            "does not stop you from getting SNAP."
        )
    return (
        "You meet a student exemption, so the SNAP college student rule does not stop you "
        "from getting SNAP."
    )


def _stu(
    rule_id: str,
    title: str,
    citation: str,
    facts: tuple[str, ...],
    predicate,
    yes: str,
    no: str,
    unknown: str,
    evidence: tuple[str, ...],
) -> Rule:
    return Rule(
        rule_id=rule_id,
        program=P,
        kind=Kind.student_exemption,
        title=title,
        citation_url=citation,
        facts=facts,
        predicate=predicate,
        yes=yes,
        no=no,
        unknown=unknown,
        evidence_needed=evidence,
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
        # SNAP Handbook 536.2, Qual Code 02: "Individual receives Social Security Disability,
        # SSI, VA Disability (10% or higher rating), disability-related MA ..."
        rule_id="SNAP-EX-DISABILITY-BENEFIT",
        program=P,
        kind=Kind.exemption,
        title="Getting a disability benefit (SSDI, SSI, VA disability of 10% or more, other)",
        citation_url=HB_536_2,
        # Also reads va_disability_rating_10_plus, va_total_disability and veteran.
        facts=("receives_disability_benefits",),
        predicate=_disability_benefit,
        yes="You get a disability benefit, or you have a VA disability rating of 10% or more. "
        "Pennsylvania treats that as unable to work, so you do not have to meet the SNAP work "
        "rule. The VA rating has to be your own, not a survivor benefit.",
        no="You do not get a disability benefit. You also do not have a VA disability rating "
        "of 10% or more. So this exemption does not fit.",
        unknown="Do you get a disability benefit? These count: Social Security Disability. "
        "SSI. A VA disability rating of 10% or more. Disability Medical Assistance. A "
        "disability pension from a job. If yes, you do not have to meet the SNAP work rule.",
        evidence_needed=(
            "Award letter for the benefit (Social Security, SSI, VA rating or pension)",
        ),
    ),
    Rule(
        # SNAP Handbook 536.2, Qual Code 10: "Assign Qual. Code 10 without requiring additional
        # verification if: Individual is chronically homeless". Policy Clarification
        # PFS-22526-536: "all homeless individuals are exempt from the PEER time limit
        # regardless of how long they have been homeless."
        rule_id="SNAP-EX-HOMELESS",
        program=P,
        kind=Kind.exemption,
        title="Homeless",
        citation_url=HB_536_2,
        facts=("homeless",),
        predicate=_flag("homeless"),
        yes="You are homeless. In Pennsylvania, homeless people do not have to meet the SNAP "
        "work rule. If you have been homeless for six months, or on and off for nine months "
        "of the last two years, this is a federal exemption and DHS takes your word for it. "
        "If it has been a shorter time, DHS uses a state exemption that it has a limited "
        "number of, and looks at it again at your next renewal. Tell your caseworker when "
        "you became homeless. Living in a shelter, in a car, or staying with family or "
        "friends for 90 days or less all count.",
        no="You are not homeless, so this exemption does not fit.",
        unknown="Are you homeless right now? That includes living in a shelter or a car, or "
        "staying with family or friends for 90 days or less. If yes, you do not have to meet "
        "the SNAP work rule.",
        evidence_needed=(
            "Usually none: DHS can accept your statement. Bring a shelter letter if you have one",
        ),
    ),
    Rule(
        # SNAP Handbook 536.2, Qual Code 10: "Individual is unable to work due to being a
        # victim or survivor of domestic violence" (no additional verification).
        rule_id="SNAP-EX-DV",
        program=P,
        kind=Kind.exemption,
        title="Unable to work because of domestic violence",
        citation_url=HB_536_2,
        facts=("domestic_violence_survivor",),
        predicate=_flag("domestic_violence_survivor"),
        yes="You can't work right now because of domestic violence. You do not have to meet "
        "the SNAP work rule, and DHS does not ask for extra proof of this. The National "
        "Domestic Violence Hotline is 1-800-799-7233.",
        no="You did not say domestic violence keeps you from working, so this exemption does "
        "not fit.",
        unknown="Does domestic violence, now or in the past, keep you from working? If yes, "
        "you do not have to meet the SNAP work rule. You do not have to answer.",
        evidence_needed=("None: DHS accepts your statement",),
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
        "SNAP work rule. The child has to be part of your SNAP household: a child who is "
        "already counted on someone else's SNAP case, like the other parent's, does not "
        "count for you.",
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
        no="You are not getting unemployment benefits. So this exemption does not fit.",
        unknown="Do you get unemployment benefits, or did you apply? If yes, you may not "
        "have to meet the SNAP work rule.",
        evidence_needed=("Unemployment Compensation award or application notice",),
    ),
    Rule(
        # SNAP Handbook 535.3, ETP code 12 (Qual Code 03); 7 CFR 273.7(b)(1)(iii): "A person
        # subject to and complying with any work requirement under title IV".
        rule_id="SNAP-EX-TANF",
        program=P,
        kind=Kind.exemption,
        title="Meeting TANF work requirements",
        citation_url=CFR_273_7,
        # Also reads receiving_tanf (no TANF means no TANF work requirement).
        facts=("meeting_tanf_work_rules",),
        predicate=_tanf_work,
        missing_fn=_tanf_missing,
        yes="You get TANF and you meet the TANF work requirements. That takes care of the "
        "SNAP work rule too.",
        no="You are not meeting TANF work requirements, so this exemption does not fit. "
        "Getting TANF alone is not enough.",
        unknown="Do you get TANF cash assistance, and are you meeting its work requirements? "
        "If yes, you do not have to meet the SNAP work rule separately.",
        evidence_needed=("TANF notice or Agreement of Mutual Responsibility showing your plan",),
    ),
    Rule(
        # SNAP Handbook 536 Appendix B (effective Nov 1 2025): "Expected to return to work
        # within 60 days (ETP Code 15)". A state discretionary exemption.
        rule_id="SNAP-EX-RETURN-60",
        program=P,
        kind=Kind.exemption,
        title="Expect to be back at work within 60 days",
        citation_url=HB_536_B,
        facts=("expects_return_to_work_60_days",),
        predicate=_flag("expects_return_to_work_60_days"),
        yes="You worked in the last six months and expect to be back at work, 20 hours a week "
        "or more, within 60 days. Pennsylvania can exempt you from the SNAP work rule for "
        "now. This is a state exemption that DHS has a limited number of, and it does not "
        "apply if you can get the one-time three extra months instead. Ask your caseworker "
        "to apply it.",
        no="You do not expect to be back at work within 60 days, so this exemption does not fit.",
        unknown="Did you work in the last six months, and do you expect to be back at work 20 "
        "hours a week or more within 60 days? If yes, Pennsylvania can exempt you for now.",
        evidence_needed=(
            "Letter or message from the employer with your start or return date, if you have one",
        ),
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
        # Also reads enrolled_in_school / school_enrollment_level / parent_of_child_under_18 and
        # the child, TANF and approved-program fields; _student_missing picks what to ask.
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
        missing_fn=_student_missing,
        yes=_student_yes,
        no="You are a college student age 18 to 49, going at least half-time, and we did not "
        "find a student exemption (Work-Study, paid work 20 hours a week, a disability, or "
        "caring for a young child). College students need one to get SNAP. If you get TANF, "
        "or you are in a program on the DHS-approved list (like Act 101, TRIO Upward Bound or "
        "a Chafee grant), tell your County Assistance Office: those count too. Some programs "
        "count only at certain schools.",
        unknown="College students 18 to 49 who go half-time or more can only get SNAP if "
        "they meet a student exemption. Common ones: Federal Work-Study, working 20 hours a "
        "week, caring for a child under 6, a disability, getting TANF, or a DHS-approved "
        "program like Act 101 or TRIO Upward Bound. Some programs (TRIO Student Support "
        "Services, TRIO McNair, Kessler Scholars) count only at the schools DHS names, so we "
        "need the program and your school. If your campus job is Work-Study, you may qualify. "
        "Ask your financial aid office.",
        evidence_needed=(
            "Financial aid letter showing Federal Work-Study, if you have it",
            "Pay stubs showing 20 hours a week of work, if you work that much",
        ),
    ),
    Rule(
        rule_id="SNAP-STUDENT-MEALPLAN",
        program=P,
        kind=Kind.soft_gate,
        title="College meal plan: 10 or fewer meals a week",
        citation_url=PA_STUDENTS,
        facts=("meal_plan_meals_per_week",),
        predicate=_meal_plan_ok,
        yes=lambda f: (
            "You are not a college student, so a meal plan does not matter here."
            if is_student(f) is False
            else "You have no college meal plan."
            if f.meal_plan_meals_per_week == 0
            else f"Your meal plan gives {f.meal_plan_meals_per_week:g} meals a week. Plans "
            "with 10 or fewer meals a week do not stop you from getting SNAP."
        ),
        no=lambda f: (
            f"Your meal plan gives {fmt_hours(f.meal_plan_meals_per_week)} meals a week. In "
            "Pennsylvania, a student whose meal plan gives more than 10 meals a week (averaged "
            "over the semester) can't get SNAP. A smaller plan could change that."
        ),
        unknown="Do you have a college meal plan? Pennsylvania allows SNAP for students with "
        "no meal plan or a plan of 10 or fewer meals a week.",
        evidence_needed=("Meal plan statement or housing contract, if you have a meal plan",),
    ),
    _stu(
        "SNAP-STU-WORKSTUDY",
        "Student exemption: approved Work-Study (any hours or earnings)",
        cfr_273_5("b)(6"),
        ("work_study",),
        _flag("work_study"),
        yes="You have an approved federal or state Work-Study job. Pennsylvania counts this "
        "no matter how many hours you work or how much you earn.",
        no="You do not have a Work-Study job.",
        unknown="Do you have a Federal or state Work-Study award? Check your financial aid "
        "offer. It counts no matter how many hours you work.",
        evidence=("Financial aid letter showing Federal Work-Study, if you have it",),
    ),
    _stu(
        "SNAP-STU-WORK20",
        "Student exemption: paid work 20 hours a week",
        cfr_273_5("b)(5"),
        ("monthly_work_hours",),
        _stu_work20,
        yes="You work at least 20 hours a week (80 a month) for pay.",
        no="You work less than 20 hours a week for pay.",
        unknown="How many hours a week do you work for pay? 20 or more is a student exemption.",
        evidence=("Pay stubs showing 20 hours a week of work, if you work that much",),
    ),
    _stu(
        "SNAP-STU-CHILD-UNDER-6",
        "Student exemption: caring for a child under 6",
        cfr_273_5("b)(8"),
        ("child_under_6",),
        lambda f, _: _kid(f, "child_under_6"),
        yes="You care for a child under 6 who lives with you.",
        no="You do not care for a child under 6.",
        unknown="Do you care for a child under 6 who lives with you?",
        evidence=("Birth certificate or record showing the child lives with you",),
    ),
    _stu(
        "SNAP-STU-CHILD-6-11",
        "Student exemption: child 6 to 11 without adequate child care",
        cfr_273_5("b)(9"),
        ("child_6_to_11_without_care",),
        lambda f, _: _kid(f, "child_6_to_11_without_care"),
        yes="You care for a child age 6 to 11 and can't get enough child care to attend "
        "school and work 20 hours a week.",
        no="You do not care for a child 6 to 11 who lacks child care.",
        unknown="Do you care for a child age 6 to 11 and can't find child care?",
        evidence=("Birth certificate or record showing the child lives with you",),
    ),
    _stu(
        "SNAP-STU-SINGLE-PARENT",
        "Student exemption: single parent, full-time, child under 12",
        cfr_273_5("b)(10"),
        ("single_parent_child_under_12", "school_enrollment_level"),
        _stu_single_parent,
        yes="You are a single parent going to school full-time and caring for a child under 12.",
        no="This exemption needs a single parent who goes full-time and cares for a child "
        "under 12.",
        unknown="Are you a single parent caring for a child under 12, and do you go to school "
        "full-time?",
        evidence=("Enrollment letter showing full-time status",),
    ),
    _stu(
        "SNAP-STU-ET-PROGRAM",
        "Student exemption: DHS-approved program (Act 101, TRIO Upward Bound, Chafee ETG, ...)",
        # The DHS page people can open over https; it carries the same list, with the same
        # school limits, as SNAP Handbook 514 Appendix A (HB_514_A).
        PA_STUDENTS,
        ("in_approved_ce_program", "ce_program", "school_name"),
        lambda f, _: approved_ce_program(f),
        yes="You are enrolled through a program on DHS's approved list. That is a student "
        "exemption (7 CFR 273.5(b)(11)).",
        no="You are not in a program on DHS's approved list. The list is not complete: if your "
        "school says its program should count, ask your County Assistance Office.",
        unknown="Which program are you in, and at which school? These count at any school: "
        "TRIO Upward Bound, GEAR UP, ELECT, Title II Adult Basic Education, Chafee grants, "
        "Act 101 and FosterEd. TRIO Student Support Services counts only at two schools. "
        "They are the University of Pittsburgh and PennWest (California, Clarion, Edinboro). "
        "TRIO McNair and Kessler Scholars count only at the University of Pittsburgh.",
        evidence=("Letter from the program (Act 101, TRIO, Chafee ...) confirming you take part",),
    ),
    _stu(
        "SNAP-STU-TANF",
        "Student exemption: getting TANF cash assistance",
        cfr_273_5("b)(3"),
        ("receiving_tanf",),
        _flag("receiving_tanf"),
        yes="You get TANF cash assistance, which is a student exemption.",
        no="You do not get TANF cash assistance.",
        unknown="Do you get TANF (cash assistance)? That is a student exemption.",
        evidence=("TANF approval notice",),
    ),
    _stu(
        "SNAP-STU-AGE",
        "Student exemption: under 18 or 50 and older",
        cfr_273_5("b)(1"),
        ("age",),
        _stu_age,
        yes="The college student rule only covers ages 18 to 49, so your age exempts you.",
        no="You are between 18 and 49, so age does not exempt you from the student rule.",
        unknown="How old are you? Students under 18 or 50 and older are exempt.",
        evidence=("ID or birth certificate showing your age",),
    ),
    _stu(
        "SNAP-STU-UNFIT",
        "Student exemption: physically or mentally unfit",
        cfr_273_5("b)(2"),
        ("medically_frail", "has_disability"),
        lambda f, _: any_true(f.medically_frail, f.has_disability),
        yes="A health problem or disability means the student rule does not apply to you.",
        no="You did not tell us about a health problem that keeps you from working.",
        unknown="Does a physical or mental health problem limit you? That is a student exemption.",
        evidence=("Doctor's statement that you can't work, or a disability award letter",),
    ),
]
