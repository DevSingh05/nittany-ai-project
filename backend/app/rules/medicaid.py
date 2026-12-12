"""PA Medicaid community engagement ("work") requirement for expansion adults, ages 19-64.

Law: H.R. 1 (Pub. L. 119-21) sec. 71119, adding SSA sec. 1902(xx).
Rule: CMS interim final rule CMS-2454-IFC, 91 FR (June 3 2026), 42 CFR 435 subpart F
(435.551-435.561), effective July 31 2026.
PA: DHS "Medicaid changes" page and FAQ. Requirement starts Jan 1 2027; PA opted into a
hold-harmless period through June 30 2027; enforcement (denial / loss of coverage) starts
July 1 2027. Expansion adults renew every 6 months after their first 2027 renewal.
"""

from app.rules.base import (
    FEDERAL_MIN_WAGE,
    PACK,
    WORK_HOURS_PER_MONTH,
    Context,
    Kind,
    Rule,
    Tri,
    fmt_hours,
    fmt_money,
    hours_at_least,
    hours_total,
    school_half_time_or_more,
)
from app.schemas import Facts, Program, Status

P = Program.medicaid

# 80 x federal minimum wage = $580/month (42 CFR 435.552(a)(6); CMS fact sheet: "$580 per
# month in 2026").
INCOME_THRESHOLD = FEDERAL_MIN_WAGE * WORK_HOURS_PER_MONTH

# Days to answer a notice of noncompliance. 42 CFR 435.558(a)(2) gives 30 calendar days from
# *receipt*, and (c)(4) treats a notice as received 5 days after its date. PA DHS says "30
# days". We count 30 days from the date printed on the notice: the earlier, safer date.
NOTICE_RESPONSE_DAYS = PACK.notice_days("medicaid")
AGE_MIN = PACK.param("medicaid", "age_min")
AGE_MAX = PACK.param("medicaid", "age_max")

# ---------- sources ----------
HR1 = "https://www.congress.gov/bill/119th-congress/house-bill/1/text"
CFR_551 = "https://www.ecfr.gov/current/title-42/section-435.551"
CFR_552 = "https://www.ecfr.gov/current/title-42/section-435.552"
CFR_553 = "https://www.ecfr.gov/current/title-42/section-435.553"
CFR_554 = "https://www.ecfr.gov/current/title-42/section-435.554"
CFR_555 = "https://www.ecfr.gov/current/title-42/section-435.555"
CFR_558 = "https://www.ecfr.gov/current/title-42/section-435.558"
PA_DHS = "https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes.html"
PA_FAQ = "https://www.pa.gov/agencies/dhs/resources/medicaid/faq-medicaid-changes"
_HR1_DOCS = "https://www.pa.gov/content/dam/copapwp-pagov/en/dhs/documents/medicaid/hr1-related"
# DHS "H.R. 1 Community Briefing", Aug 26 2026 (slides 10, 11, 14, 17).
PA_BRIEFING = f"{_HR1_DOCS}/2026-08-26-hr1-stakeholder-briefing-cbos.pdf"
# CM 710 (5/26), the initial outreach letter DHS mailed to affected enrollees.
PA_CM_710 = f"{_HR1_DOCS}/cm-710-medicaid-initial-outreach.pdf"
# Massachusetts v. Oz, No. 26-12962-RGS (D. Mass. Oct. 29 2026), memorandum and order on
# cross-motions for summary judgment (Doc. 147), as posted by the California Attorney General.
MASS_V_OZ = "https://oag.ca.gov/system/files/attachments/press-docs/dkt-147-opinion-msj.pdf"
# CMS SMD# 26-006 (Nov 13 2026), footnote 3: states need not implement "the portion of the
# regulations recently vacated by a court".
SMD_26_006 = "https://www.medicaid.gov/Federal-Policy-Guidance/Downloads/smd26006.pdf"

NOTES = """\
Uncertainties and choices (Medicaid):
- Recent incarceration: 42 CFR 435.553(b) covers anyone who was an inmate at any point in the
  3 months ending on the first day of the month. PA DHS says "in prison or jail in the last
  4 months". Facts only has a yes/no flag, so we trust it and mention both in the text.
- Medically frail (435.554(c)(5)) is five categories: (A) blind or disabled under SSA sec.
  1614, (B) substance use disorder, not in stable recovery for 5+ years, (C) disabling mental
  disorder, (D) a physical, intellectual or developmental disability that significantly
  impairs an activity of daily living, (E) a serious or complex medical condition. The CFR
  text also requires that the condition "significantly impairs the individual's ability to
  comply". Massachusetts v. Oz (D. Mass. Oct. 29 2026; Pennsylvania's governor is a plaintiff)
  held that extra requirement "contrary to law", vacated it and enjoined it. So the engine
  asks only whether a category fits. STATUS: contested. The eCFR still prints the vacated
  words, the Government can appeal, and the court left in place the 12-month look-back and
  the limits on self-attestation. PA's own condition list is not published yet.
- has_disability=True alone is no longer "medically frail": a disability in general is
  neither category (A) nor (D). It now gives "can't tell" and asks about the categories.
  medically_frail=True (the person's or a clinician's own word for it) still counts.
  medically_frail=False with has_disability=False is "no" unless a category is known to be yes:
  the interview question for medically_frail names every category.
- Veterans: only a VA *total* (100%) disability rating counts (435.554(c)(4)). We read
  va_total_disability first. If it is unknown: veteran=False or (veteran=True and
  has_disability=False) gives "no"; anything else gives "can't tell" and asks about
  va_total_disability.
- Pregnancy: pregnant_or_postpartum, or pregnant=True. pregnant=False alone can't rule out
  postpartum, so it does not give "no".
- SNAP link: 435.554(c)(7) excludes a member of a household that "receives" SNAP "and is not
  exempt from a work requirement". DHS FAQ 2 names two groups: people who "have already shown
  they are meeting the SNAP work requirement" and people "receiving their three months of
  time-limited SNAP benefits". So the rule needs receives_snap=True (asking us to check SNAP
  is not the same as getting SNAP; unknown is asked, also for someone who only asked about
  Medicaid) and a SNAP result that is not exempt. Our SNAP result
  `compliant` covers the first group; snap_time_limited=True covers the second. Someone who is
  exempt from the SNAP work rule does not get this exclusion. Which months are time-limited
  is DHS's own clock (SNAP Handbook 536.11); here it is a yes/no fact. The time model
  (rules/time_model.py) states only the statewide three-year period.
- TANF: 435.554(c)(6), "compliant with any requirements imposed by the State" under SSA sec.
  407; DHS: "Meeting TANF work requirements". Getting TANF is not enough. receiving_tanf=False
  means no.
- Not modeled (no Facts field): Medicare Part A/B (435.551(b)(3)), mandatory non-expansion
  coverage groups, and the optional disaster, high-unemployment and medical-travel hardship
  exceptions (435.555(d)(2)-(4)). DHS lists medical travel; we have no field for it.
- Income alternative: 435.552(f)(2) uses "the individual's MAGI-based income, for their
  MAGI-based household"; DHS says "their household's monthly income"; CM 710 says "the total
  income of the countable people in your household ... before taxes". We test
  household_monthly_income. The person's own earnings are part of household income, so
  monthly_earned_income of $580 or more still passes when household income is unknown. Own
  earnings under $580 with household income unknown is "can't tell", not "no". Seasonal
  workers may average the last 6 months (435.552(a)(7)); not modeled (not verified against
  a PA source for issue #85).
- Which month counts (one qualifying month since the last renewal, the month before an
  application) and the hold-harmless period live in rules/time_model.py (issue #85). Every
  rule here describes a single month. When a monthly history and a renewal or application
  date are given, rules/engine.py runs the three ways of complying on each month in the
  window and keeps the best one. The predicates here are not changed by that.
- Hours from less-than-half-time school count toward 80 (credit hours x 3 x 4.33), but Facts
  has no credit-hour field, so they are not added.
- Inpatient / hospital stay is an optional state hardship exception (435.555(d)(1)). PA DHS
  lists it ("recent stay in a hospital, nursing facility ..."), so we treat it as available.
"""


def _ctx_snap(facts: Facts, ctx: Context) -> Tri:
    """42 CFR 435.554(c)(7) as DHS applies it (FAQ 2). See NOTES."""
    if facts.receives_snap is False:
        return False
    if ctx.snap_status == Status.exempt:
        return False  # exempt from the SNAP work rule, so not "subject to" it
    if facts.receives_snap is None:
        return None  # asking us to check SNAP is not the same as getting SNAP
    if ctx.snap_status == Status.compliant or facts.snap_time_limited is True:
        return True
    # Not in the time-limited months. Meeting the SNAP work rule is the same 80 hours as
    # MA-CE-HOURS, so if that is still unknown, Medicaid's own hours rule is asking for it.
    return False if facts.snap_time_limited is False else None


def _snap_missing(facts: Facts) -> list[str]:
    if facts.receives_snap is None:
        return ["receives_snap"]
    return ["snap_time_limited"] if facts.snap_time_limited is None else []


def _snap_yes(facts: Facts) -> str:
    if facts.snap_time_limited is True:
        return (
            "You get SNAP and you are in your three time-limited months of SNAP. DHS excludes "
            "people in those months from the Medicaid work rule. This ends when the three "
            "months end, so plan for the Medicaid rule after that."
        )
    return (
        "You get SNAP and you meet the SNAP work rule. DHS excludes you from the Medicaid "
        "work rule, so you do not have to meet it separately."
    )


def _household_income(facts: Facts) -> float | None:
    """Household income, never less than the person's own earnings (they are part of it)."""
    if facts.household_monthly_income is None:
        return None
    return max(facts.household_monthly_income, facts.monthly_earned_income or 0)


def _income(facts: Facts, _: Context) -> Tri:
    """42 CFR 435.552(a)(6) and (f)(2): household MAGI-based monthly income. See NOTES."""
    household = _household_income(facts)
    if household is not None:
        return household >= INCOME_THRESHOLD
    # Own earnings are part of household income: enough alone, but never a "no" alone.
    if facts.monthly_earned_income is not None and facts.monthly_earned_income >= INCOME_THRESHOLD:
        return True
    return None


def _income_missing(facts: Facts) -> list[str]:
    if facts.monthly_earned_income is None:
        return ["monthly_earned_income"]
    return ["household_monthly_income"] if facts.household_monthly_income is None else []


def _income_amount(facts: Facts) -> str:
    household = _household_income(facts)
    if household is not None:
        return f"Your household's income is about {fmt_money(household)} a month."
    return f"You earn about {fmt_money(facts.monthly_earned_income)} a month."


FRAIL_CATEGORIES = (
    "blind_or_ssa_disabled",  # 435.554(c)(5)(i)(A)
    "substance_use_disorder",  # (B)
    "disabling_mental_disorder",  # (C)
    "adl_limiting_disability",  # (D)
    "serious_complex_condition",  # (E)
)


def _frail(facts: Facts, _: Context) -> Tri:
    """Medically frail: one of the five categories fits. See NOTES (contested)."""
    cats = [getattr(facts, name) for name in FRAIL_CATEGORIES]
    if facts.medically_frail is True or any(c is True for c in cats):
        return True
    if all(c is False for c in cats):
        return False
    if facts.has_disability is True:
        return None  # a disability in general: which category, if any?
    if facts.medically_frail is False and facts.has_disability is False:
        return False  # said no to the question that names every category
    return None


def _frail_missing(facts: Facts) -> list[str]:
    if facts.has_disability is True:
        names = ("adl_limiting_disability", "blind_or_ssa_disabled", "disabling_mental_disorder")
        return [n for n in names if getattr(facts, n) is None]
    return [n for n in ("medically_frail", "has_disability") if getattr(facts, n) is None]


def _tanf_work(facts: Facts, _: Context) -> Tri:
    if facts.meeting_tanf_work_rules is not None:
        return facts.meeting_tanf_work_rules
    return False if facts.receiving_tanf is False else None


def _tanf_missing(facts: Facts) -> list[str]:
    if facts.receiving_tanf is None:
        return ["receiving_tanf"]
    return ["meeting_tanf_work_rules"] if facts.meeting_tanf_work_rules is None else []


def _age_out_of_range(facts: Facts, _: Context) -> Tri:
    return None if facts.age is None else not (AGE_MIN <= facts.age <= AGE_MAX)


def _veteran(facts: Facts, _: Context) -> Tri:
    if facts.va_total_disability is not None:
        return facts.va_total_disability
    if facts.veteran is False:
        return False
    if facts.veteran is True and facts.has_disability is False:
        return False
    return None


def _pregnant(facts: Facts, _: Context) -> Tri:
    if facts.pregnant is True:
        return True
    return facts.pregnant_or_postpartum


def _flag(name: str):
    return lambda facts, _ctx: getattr(facts, name)


def _hours_text(f: Facts) -> str:
    total, _ = hours_total(f)
    return (
        f"You told us about {total:g} hours a month of work, volunteering or job training "
        f"(work {fmt_hours(f.monthly_work_hours)}, volunteer "
        f"{fmt_hours(f.monthly_volunteer_hours)}, training "
        f"{fmt_hours(f.monthly_job_training_hours)})."
    )


RULES: list[Rule] = [
    # ----- who the rule covers -----
    Rule(
        rule_id="MA-SCOPE-AGE",
        program=P,
        kind=Kind.exemption,
        title="Age outside 19 to 64",
        citation_url=CFR_551,
        facts=("age",),
        predicate=_age_out_of_range,
        yes=lambda f: (
            f"The Medicaid work rule is only for adults 19 to 64. You are {f.age}, "
            "so it does not apply to you."
        ),
        no="You are between 19 and 64. So the Medicaid work rule can apply to you, unless "
        "an exemption fits.",
        unknown="We need your age. The work rule only covers adults 19 to 64.",
        evidence_needed=("ID or birth certificate showing your age",),
    ),
    # ----- exemptions (42 CFR 435.554 specified excluded individuals) -----
    Rule(
        rule_id="MA-EX-PARENT",
        program=P,
        kind=Kind.exemption,
        title="Parent or caretaker of a child 13 or younger",
        citation_url=CFR_554,
        facts=("parent_of_child_under_14",),
        predicate=_flag("parent_of_child_under_14"),
        yes="You care for a child who is 13 or younger. Parents and caretakers of young "
        "children do not have to meet the work rule.",
        no="You did not say you care for a child 13 or younger, so this exemption does not fit.",
        unknown="Do you care for a child who is 13 or younger? If yes, you do not have to "
        "meet the work rule.",
        evidence_needed=("Child's birth certificate or proof the child lives with you",),
    ),
    Rule(
        rule_id="MA-EX-CAREGIVER",
        program=P,
        kind=Kind.exemption,
        title="Caregiver of a person with a disability",
        citation_url=CFR_554,
        facts=("caregiver_of_disabled_person",),
        predicate=_flag("caregiver_of_disabled_person"),
        yes="You give regular care to a person with a disability. Caregivers like you do "
        "not have to meet the work rule. Ask their doctor for a short note that says they "
        "need your care.",
        no="You did not say you care for a person with a disability, so this exemption "
        "does not fit.",
        unknown="Do you regularly care for someone with a disability? If yes, you do not "
        "have to meet the work rule.",
        evidence_needed=(
            "Doctor's statement that the person has a disability and needs your care",
            "Proof you live with them or help them regularly",
        ),
    ),
    Rule(
        rule_id="MA-EX-PREGNANT",
        program=P,
        kind=Kind.exemption,
        title="Pregnant or postpartum",
        citation_url=CFR_554,
        facts=("pregnant_or_postpartum",),
        predicate=_pregnant,
        yes="You are pregnant or recently gave birth. You do not have to meet the work "
        "rule during this time.",
        no="You are not pregnant or postpartum, so this exemption does not fit.",
        unknown="Are you pregnant, or did you give birth in the last year? If yes, you do "
        "not have to meet the work rule.",
        evidence_needed=("Note from your doctor or clinic confirming pregnancy or birth",),
    ),
    Rule(
        # 42 CFR 435.554(c)(5)(i)(A)-(E). Massachusetts v. Oz (D. Mass. Oct. 29 2026) vacated
        # the added requirement that the condition "significantly impairs the individual's
        # ability to comply"; falling in one of the "five enumerated subcategories" is enough.
        rule_id="MA-EX-FRAIL",
        program=P,
        kind=Kind.exemption,
        title="Medically frail or special medical needs",
        citation_url=CFR_554,
        facts=("medically_frail", "has_disability", *FRAIL_CATEGORIES),
        predicate=_frail,
        missing_fn=_frail_missing,
        yes="You told us about a condition in one of the medically frail groups. The groups "
        "are: blind or disabled under Social Security rules. A substance use disorder. A "
        "disabling mental disorder. A disability that makes a daily activity hard. A serious "
        "or complex medical condition. People in these groups do not have to meet the work "
        "rule. A federal court ruled on October 29, 2026 that you do not also have to show "
        "the condition stops you from working. That ruling can be appealed. Pennsylvania "
        "has not published its list of conditions yet. So keep proof of your condition.",
        no="You did not tell us about a condition in one of the medically frail groups. So "
        "this exemption does not fit.",
        unknown="A disability or health problem counts here only if it is in one of five "
        "groups. One: blind or disabled under Social Security rules (for example, you get "
        "SSI). Two: a substance use disorder. Three: a disabling mental disorder. Four: a "
        "physical, intellectual or developmental disability that makes a daily activity "
        "hard, like dressing, bathing or getting around. Five: a serious or complex medical "
        "condition. Does one fit you?",
        evidence_needed=(
            "Doctor's note that names your condition and how it limits daily tasks",
            "SSI or SSDI award letter, if you have one",
        ),
    ),
    Rule(
        rule_id="MA-EX-SUD-TREATMENT",
        program=P,
        kind=Kind.exemption,
        title="In a drug or alcohol treatment program",
        citation_url=CFR_554,
        facts=("in_sud_treatment",),
        predicate=_flag("in_sud_treatment"),
        yes="You are in a drug or alcohol treatment program. You do not have to meet the "
        "work rule while you are in treatment.",
        no="You are not in a drug or alcohol treatment program, so this exemption does not fit.",
        unknown="Are you in a drug or alcohol treatment program right now? If yes, you do "
        "not have to meet the work rule.",
        evidence_needed=("Letter from your treatment program",),
    ),
    Rule(
        rule_id="MA-EX-VETERAN",
        program=P,
        kind=Kind.exemption,
        title="Veteran with a total (100%) disability rating",
        citation_url=CFR_554,
        # Also reads veteran and has_disability as fallbacks; only the rating is asked about.
        facts=("va_total_disability",),
        predicate=_veteran,
        yes="You are a veteran. The VA gave you a total disability rating. So you do not "
        "have to meet the work rule.",
        no="This exemption is only for veterans with a total VA disability rating. That "
        "means 100%. So it does not fit.",
        unknown="Are you a veteran with a 100% (total) disability rating from the VA? If "
        "yes, you do not have to meet the work rule.",
        evidence_needed=("VA letter showing a total (100%) disability rating",),
    ),
    Rule(
        rule_id="MA-EX-TRIBAL",
        program=P,
        kind=Kind.exemption,
        title="American Indian or Alaska Native",
        citation_url=CFR_554,
        facts=("tribal_member",),
        predicate=_flag("tribal_member"),
        yes="You are an American Indian or Alaska Native. You do not have to meet the work rule.",
        no="You are not a tribal member, so this exemption does not fit.",
        unknown="Are you a member of an American Indian or Alaska Native tribe? If yes, you "
        "do not have to meet the work rule.",
        evidence_needed=("Tribal enrollment card or IHS eligibility letter",),
    ),
    Rule(
        rule_id="MA-EX-INCARCERATION",
        program=P,
        kind=Kind.exemption,
        title="In jail or prison recently",
        citation_url=CFR_553,
        facts=("recently_incarcerated",),
        predicate=_flag("recently_incarcerated"),
        yes="You were in jail or prison recently. People who were released in about the "
        "last 3 months (PA says 4 months) do not have to meet the work rule yet.",
        no="You were not in jail or prison recently, so this exemption does not fit.",
        unknown="Were you in jail or prison in the last few months? If yes, you do not "
        "have to meet the work rule yet.",
        evidence_needed=("Release papers showing your release date",),
    ),
    Rule(
        rule_id="MA-EX-FOSTER",
        program=P,
        kind=Kind.exemption,
        title="Former foster youth under 26",
        citation_url=CFR_554,
        facts=("former_foster_youth_under_26",),
        predicate=_flag("former_foster_youth_under_26"),
        yes="You were in foster care and are under 26. You do not have to meet the work rule.",
        no="You are not a former foster youth under 26, so this exemption does not fit.",
        unknown="Were you in foster care when you turned 18, and are you under 26? If yes, "
        "you do not have to meet the work rule.",
        evidence_needed=("Letter from the county children and youth agency",),
    ),
    Rule(
        rule_id="MA-EX-HARDSHIP-INPATIENT",
        program=P,
        kind=Kind.exemption,
        title="Recent hospital or inpatient stay (short-term hardship)",
        citation_url=CFR_555,
        facts=("recent_hospital_or_inpatient",),
        predicate=_flag("recent_hospital_or_inpatient"),
        yes="You stayed in a hospital, nursing home or other care facility recently. PA "
        "can excuse the work rule for those months. You have to ask for this.",
        no="You did not have a recent stay in a hospital or care facility. So this "
        "hardship exception does not fit.",
        unknown="Did you stay in a hospital, nursing home or treatment facility recently? "
        "If yes, PA can excuse those months.",
        evidence_needed=("Hospital or facility discharge papers with dates",),
    ),
    Rule(
        # 42 CFR 435.554(c)(6); DHS Medicaid changes page: "Meeting TANF work requirements".
        rule_id="MA-EX-TANF",
        program=P,
        kind=Kind.exemption,
        title="Meeting TANF work requirements",
        citation_url=CFR_554,
        # Also reads receiving_tanf (no TANF means no TANF work requirement).
        facts=("meeting_tanf_work_rules",),
        predicate=_tanf_work,
        missing_fn=_tanf_missing,
        yes="You get TANF and you meet the TANF work requirements. People who do are "
        "excluded from the Medicaid work rule.",
        no="You are not meeting TANF work requirements, so this exemption does not fit. "
        "Getting TANF alone is not enough.",
        unknown="Do you get TANF cash assistance, and are you meeting its work requirements? "
        "If yes, you do not have to meet the Medicaid work rule.",
        evidence_needed=("TANF notice or Agreement of Mutual Responsibility showing your plan",),
    ),
    Rule(
        # 42 CFR 435.554(c)(7); DHS FAQ 2: "SNAP recipients subject to a SNAP work requirement
        # who also receive Medicaid are excluded from the Medicaid work requirement."
        rule_id="MA-EX-SNAP",
        program=P,
        kind=Kind.exemption,
        title="Getting SNAP and subject to the SNAP work rule",
        citation_url=PA_FAQ,
        # Also reads the SNAP result (Context) and programs.
        facts=("receives_snap", "snap_time_limited"),
        predicate=_ctx_snap,
        missing_fn=_snap_missing,
        yes=_snap_yes,
        no="This exemption is for people who get SNAP and either meet the SNAP work rule or "
        "are in their three time-limited months of SNAP. That does not fit what you told us. "
        "If you are exempt from the SNAP work rule, a Medicaid exemption for the same reason "
        "may fit instead.",
        unknown="Do you get SNAP right now? If you get SNAP and meet its work rule, or you are "
        "in your three time-limited months of SNAP, you do not have to meet the Medicaid work "
        "rule separately.",
        evidence_needed=("Your SNAP approval or renewal notice",),
    ),
    # ----- ways to comply (42 CFR 435.552) -----
    Rule(
        rule_id="MA-CE-HOURS",
        program=P,
        kind=Kind.compliance,
        title="80 hours a month of work, volunteering or job training",
        citation_url=CFR_552,
        facts=("monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours"),
        predicate=lambda f, _: hours_at_least(f, WORK_HOURS_PER_MONTH),
        yes=lambda f: _hours_text(f) + " That is at least 80, so you meet the work rule.",
        no=lambda f: (
            _hours_text(f) + " The rule needs 80 hours a month, so hours alone are not enough."
        ),
        unknown=lambda f: (
            _hours_text(f) + " We need the rest of your hours to know if you reach 80."
        ),
        evidence_needed=(
            "Pay stubs or a letter from your employer showing hours",
            "Letter from the place you volunteer or train showing hours",
        ),
    ),
    Rule(
        rule_id="MA-CE-INCOME",
        program=P,
        kind=Kind.compliance,
        title=f"Household income of at least ${INCOME_THRESHOLD:,.0f} a month (80 x minimum wage)",
        citation_url=CFR_552,
        # 42 CFR 435.552(f)(2): "the individual's MAGI-based income, for their MAGI-based
        # household". DHS: "based on their household's monthly income if it is at least $580".
        facts=("household_monthly_income", "monthly_earned_income"),
        predicate=_income,
        missing_fn=_income_missing,
        yes=lambda f: (
            _income_amount(f) + f" That is at least ${INCOME_THRESHOLD:,.0f}, the same as 80 "
            "hours at minimum wage. So you meet the work rule, even if you work fewer than "
            "80 hours."
        ),
        no=lambda f: (
            _income_amount(f) + f" The income option needs at least ${INCOME_THRESHOLD:,.0f} "
            "a month for the household, before taxes."
        ),
        unknown=lambda f: (
            f"How much income does your whole household have in a month, before taxes? If it "
            f"is ${INCOME_THRESHOLD:,.0f} or more, you meet the work rule. DHS counts the "
            "income of the people in your household, not only what you earn."
            + (
                ""
                if f.monthly_earned_income is None
                else f" You told us you earn about {fmt_money(f.monthly_earned_income)}."
            )
        ),
        evidence_needed=(
            "Pay stubs or earnings statements for the month (gig app summaries count)",
        ),
    ),
    Rule(
        rule_id="MA-CE-SCHOOL",
        program=P,
        kind=Kind.compliance,
        title="Enrolled in school at least half-time",
        citation_url=CFR_552,
        facts=("enrolled_in_school", "school_enrollment_level"),
        predicate=lambda f, _: school_half_time_or_more(f),
        yes="You go to school at least half-time. That alone meets the work rule. Tell DHS when "
        "it asks. In 2027 you can state this yourself. Keep your enrollment letter, because "
        "documents are required from 2028.",
        no="You are not in school at least half-time, so school alone does not meet the work rule.",
        unknown="Are you in school? If you go at least half-time, that meets the work rule.",
        evidence_needed=("Enrollment verification letter from your school's registrar",),
    ),
]
