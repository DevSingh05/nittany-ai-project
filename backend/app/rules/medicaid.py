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
    any_true,
    at_least,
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

NOTES = """\
Uncertainties and choices (Medicaid):
- Recent incarceration: 42 CFR 435.553(b) covers anyone who was an inmate at any point in the
  3 months ending on the first day of the month. PA DHS says "in prison or jail in the last
  4 months". Facts only has a yes/no flag, so we trust it and mention both in the text.
- has_disability=True is treated as medically frail. The CFR lists "blind or disabled" (SSA
  sec. 1614) and disabilities that significantly impair daily activities (435.554(c)(5)).
  A looser self-report may not match that, so we ask for proof.
- Veterans: only a VA *total* (100%) disability rating counts (435.554(c)(4)). We read
  va_total_disability first. If it is unknown: veteran=False or (veteran=True and
  has_disability=False) gives "no"; anything else gives "can't tell" and asks about
  va_total_disability.
- Pregnancy: pregnant_or_postpartum, or pregnant=True. pregnant=False alone can't rule out
  postpartum, so it does not give "no".
- SNAP link: 435.554(c)(7) excludes people in a SNAP household who are not exempt from SNAP
  work rules. PA's FAQ also counts people "receiving time-limited SNAP benefits". We only mark
  this met when our SNAP result is `compliant`, because we can't count SNAP months.
- Not modeled (no Facts field): TANF work compliance (435.554(c)(6)), Medicare Part A/B
  (435.551(b)(3)), mandatory non-expansion coverage groups, and the optional disaster,
  high-unemployment and medical-travel hardship exceptions (435.555(d)(2)-(4)).
- Income alternative uses monthly_earned_income. The CFR uses MAGI household income
  (435.552(f)(2)), which can include other income. Seasonal workers may average the last
  6 months (435.552(a)(7)); not modeled.
- Hours from less-than-half-time school count toward 80 (credit hours x 3 x 4.33), but Facts
  has no credit-hour field, so they are not added.
- Inpatient / hospital stay is an optional state hardship exception (435.555(d)(1)). PA DHS
  lists it ("recent stay in a hospital, nursing facility ..."), so we treat it as available.
"""


def _ctx_snap(facts: Facts, ctx: Context) -> Tri:
    if Program.snap not in facts.programs:
        return False
    return ctx.snap_status == Status.compliant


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
        no="You are between 19 and 64, so the Medicaid work rule can apply to you unless "
        "another exemption fits.",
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
        rule_id="MA-EX-FRAIL",
        program=P,
        kind=Kind.exemption,
        title="Medically frail or special medical needs",
        citation_url=CFR_554,
        facts=("medically_frail", "has_disability"),
        predicate=lambda f, _: any_true(f.medically_frail, f.has_disability),
        yes="You have a health problem or disability that makes it hard to work. People "
        "who are medically frail do not have to meet the work rule. This includes "
        "disability, blindness, substance use disorder, serious mental illness, and serious "
        "or complex medical conditions.",
        no="You did not tell us about a serious health problem or disability, so this "
        "exemption does not fit.",
        unknown="Do you have a disability, a serious or complex health problem, a serious "
        "mental illness, or a substance use disorder? If yes, you may not have to meet the "
        "work rule.",
        evidence_needed=(
            "Doctor's statement about your condition and how it limits work",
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
        yes="You are a veteran with a total disability rating from the VA, so you do not "
        "have to meet the work rule.",
        no="This exemption is only for veterans with a 100% (total) VA disability rating, "
        "so it does not fit.",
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
        no="You did not have a recent hospital or care facility stay, so this hardship "
        "exception does not fit.",
        unknown="Did you stay in a hospital, nursing home or treatment facility recently? "
        "If yes, PA can excuse those months.",
        evidence_needed=("Hospital or facility discharge papers with dates",),
    ),
    Rule(
        rule_id="MA-EX-SNAP",
        program=P,
        kind=Kind.exemption,
        title="Meeting SNAP work rules",
        citation_url=CFR_554,
        facts=(),
        predicate=_ctx_snap,
        yes="You get SNAP and you meet the SNAP work rules. That counts for Medicaid too, "
        "so you do not have to meet the Medicaid work rule separately.",
        no="We could not confirm you get SNAP and meet the SNAP work rules, so this "
        "exemption does not fit right now.",
        unknown="We could not tell if you meet the SNAP work rules.",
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
        title=f"Monthly income of at least ${INCOME_THRESHOLD:,.0f} (80 x federal minimum wage)",
        citation_url=CFR_552,
        facts=("monthly_earned_income",),
        predicate=lambda f, _: at_least(f.monthly_earned_income, INCOME_THRESHOLD),
        yes=lambda f: (
            f"You earn about {fmt_money(f.monthly_earned_income)} a month. That "
            f"is at least ${INCOME_THRESHOLD:,.0f}, which is the same as 80 hours at minimum "
            "wage. So you meet the work rule, even if you work fewer than 80 hours."
        ),
        no=lambda f: (
            f"You earn about {fmt_money(f.monthly_earned_income)} a month. The "
            f"income option needs at least ${INCOME_THRESHOLD:,.0f}."
        ),
        unknown=f"How much do you earn in a month? If it is ${INCOME_THRESHOLD:,.0f} or "
        "more, you meet the work rule.",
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
