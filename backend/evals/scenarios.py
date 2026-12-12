"""Labeled scenarios for the rules engine.

Each expected status was written from the policy text (H.R. 1, 42 CFR 435.551-558,
7 U.S.C. 2015, 7 CFR 273.5/273.7/273.24, the PA DHS SNAP Handbook chapters 514, 535 and 536,
and PA DHS guidance), not by running the engine. These are our own labels: the same people
wrote the rules and the cases, so a pass shows the code matches our reading, not that the
reading is right.
Every case starts from BASE: a fully described 35-year-old who lives alone, meets no exemption
and has no qualifying hours, income or school. One or two facts are then changed, the way a
caseworker would reason about "what if this person also ...". Because the person lives alone,
household income equals their own earnings unless a case sets it.

Statuses: exempt (work rule doesn't apply), compliant (meets it), at_risk (doesn't meet it,
no exemption), needs_info (can't decide without another fact).
"""

from dataclasses import dataclass, field
from typing import Any

from app.schemas import Program, Status

BASE: dict[str, Any] = {
    "age": 35,
    "county": "Centre",
    "monthly_work_hours": 0,
    "monthly_earned_income": 0,
    "monthly_volunteer_hours": 0,
    "monthly_job_training_hours": 0,
    "enrolled_in_school": False,
    "higher_education_student": False,
    "work_study": False,
    "parent_of_child_under_14": False,
    "parent_of_child_under_18": False,
    "caregiver_of_disabled_person": False,
    "pregnant_or_postpartum": False,
    "pregnant": False,
    "medically_frail": False,
    "has_disability": False,
    "in_sud_treatment": False,
    "recent_hospital_or_inpatient": False,
    "veteran": False,
    "va_total_disability": False,
    "tribal_member": False,
    "recently_incarcerated": False,
    "receiving_unemployment": False,
    "homeless": False,
    "former_foster_youth_under_26": False,
    "receiving_tanf": False,
    "in_approved_ce_program": False,
    "child_under_6": False,
    "child_6_to_11_without_care": False,
    "single_parent_child_under_12": False,
    "meal_plan_meals_per_week": 0,
    # Facts added for issue #84 (SNAP Handbook 536.2 / 535.3 / 536 Appendix B, DHS FAQ 2,
    # 42 CFR 435.554). All "no" for the base person.
    "domestic_violence_survivor": False,
    "receives_disability_benefits": False,
    "meeting_tanf_work_rules": False,
    "expects_return_to_work_60_days": False,
    "receives_snap": False,
    "snap_time_limited": False,
}

# A 20-year-old half-time college student with a 10 hr/month non-work-study job and no meal plan.
STU: dict[str, Any] = {
    "age": 20, "enrolled_in_school": True, "school_enrollment_level": "half_time",
    "higher_education_student": True, "monthly_work_hours": 10, "monthly_earned_income": 120,
}  # fmt: skip
KID: dict[str, Any] = {"parent_of_child_under_14": True, "parent_of_child_under_18": True}

MA, SNAP = Program.medicaid, Program.snap


@dataclass(frozen=True)
class Case:
    id: str
    program: Program
    expected: Status
    why: str  # the policy reason, with the source
    change: dict[str, Any] = field(default_factory=dict)
    unset: tuple[str, ...] = ()  # fields to make unknown (None)
    programs: tuple[Program, ...] | None = None  # defaults to (program,)

    def facts(self) -> dict[str, Any]:
        f = {**BASE, **self.change}
        # Lives alone: household income is the person's own earnings unless the case says so.
        f.setdefault("household_monthly_income", f["monthly_earned_income"])
        for name in self.unset:
            f[name] = None
        f["programs"] = [p.value for p in (self.programs or (self.program,))]
        return f


E, C, R, N = Status.exempt, Status.compliant, Status.at_risk, Status.needs_info


def month(m: str, hours: float | None = 0, income: float | None = 0) -> dict[str, Any]:
    """One month of history for the base person, who lives alone (own pay = household income)."""
    return {
        "month": m, "work_hours": hours, "volunteer_hours": 0, "job_training_hours": 0,
        "earned_income": income, "household_income": income,
    }  # fmt: skip


# A renewal due September 30 2027: enforced (after July 1 2027). The months that count are
# April through August 2027. March and September are edge months (see time_model.NOTES).
SEP = {"renewal_date": "2027-09-30"}
LOW = [month(m, 20, 150) for m in ("2027-04", "2027-05", "2027-06", "2027-07", "2027-08")]

CASES: list[Case] = [
    # ---------------- Medicaid: ways to comply (42 CFR 435.552) ----------------
    Case("ma-base", MA, R, "No exemption, 0 hours, $0 income, not in school."),
    Case("ma-hours-80", MA, C, "80+ hours of work a month (435.552(a)).",
         {"monthly_work_hours": 85}),
    Case("ma-hours-mixed", MA, C, "Work, volunteering and job training add up (50+20+15=85).",
         {"monthly_work_hours": 50, "monthly_volunteer_hours": 20,
          "monthly_job_training_hours": 15}),
    Case("ma-hours-79", MA, R, "79 hours is one short of 80.", {"monthly_work_hours": 79}),
    Case("ma-income-580", MA, C, "Income of exactly 80 x $7.25 = $580 meets the test.",
         {"monthly_earned_income": 580}),
    Case("ma-income-579", MA, R, "$579 is below $580.", {"monthly_earned_income": 579}),
    Case("ma-gig-income", MA, C, "Maria pattern: 62 hours but $1,150 income passes on income.",
         {"monthly_work_hours": 62, "monthly_earned_income": 1150}),
    Case("ma-school-half", MA, C, "Half-time enrollment counts in full (435.552(a)(4)).",
         {"enrolled_in_school": True, "school_enrollment_level": "half_time",
          "higher_education_student": True, "monthly_work_hours": 10,
          "monthly_earned_income": 120}),
    Case("ma-school-less-than-half", MA, R, "Less than half-time with 10 hours doesn't meet it.",
         {"enrolled_in_school": True, "school_enrollment_level": "less_than_half_time",
          "monthly_work_hours": 10, "monthly_earned_income": 120}),
    # ---------------- Medicaid: exemptions (435.553-555, PA DHS list) ----------------
    Case("ma-age-18", MA, E, "Requirement covers ages 19-64 only.", {"age": 18}),
    Case("ma-age-65", MA, E, "Requirement covers ages 19-64 only.", {"age": 65}),
    Case("ma-age-64", MA, R, "64 is still in range.", {"age": 64}),
    Case("ma-parent", MA, E, "Parent/caretaker of a child 13 or under.",
         {"parent_of_child_under_14": True, "parent_of_child_under_18": True}),
    Case("ma-parent-teen", MA, R, "A 15-year-old child doesn't exempt (must be 13 or under).",
         {"parent_of_child_under_18": True}),
    Case("ma-caregiver", MA, E, "Caregiver of a person with a disability (James).",
         {"caregiver_of_disabled_person": True}),
    Case("ma-pregnant", MA, E, "Pregnant or postpartum.", {"pregnant_or_postpartum": True}),
    Case("ma-frail", MA, E, "Medically frail.", {"medically_frail": True}),
    Case("ma-disability", MA, N,
         "A disability in general is not one of the five medically frail categories; ask which "
         "(435.554(c)(5)(i)(A)-(E)). Was `exempt` before issue #84.",
         {"has_disability": True}),
    Case("ma-disability-adl", MA, E,
         "Disability that significantly impairs an activity of daily living (435.554(c)(5)(i)(D)); "
         "no separate work-impairment test after Massachusetts v. Oz (D. Mass. Oct. 29 2026).",
         {"has_disability": True, "adl_limiting_disability": True}),
    Case("ma-frail-ssa-disabled", MA, E, "Blind or disabled under SSA sec. 1614 ((c)(5)(i)(A)).",
         {"blind_or_ssa_disabled": True}),
    Case("ma-frail-sud", MA, E, "Substance use disorder, not in treatment ((c)(5)(i)(B)).",
         {"substance_use_disorder": True}),
    Case("ma-frail-mental", MA, E, "Disabling mental disorder ((c)(5)(i)(C)).",
         {"disabling_mental_disorder": True}),
    Case("ma-frail-serious-condition", MA, E, "Serious or complex medical condition ((c)(5)(i)(E)).",
         {"serious_complex_condition": True}),
    Case("ma-frail-all-no", MA, R, "Has a disability but none of the five categories fits.",
         {"has_disability": True, "blind_or_ssa_disabled": False,
          "substance_use_disorder": False, "disabling_mental_disorder": False,
          "adl_limiting_disability": False, "serious_complex_condition": False}),
    Case("ma-sud", MA, E, "In substance use disorder treatment.", {"in_sud_treatment": True}),
    Case("ma-va-100", MA, E, "Veteran with a total (100%) VA disability rating.",
         {"veteran": True, "va_total_disability": True}),
    Case("ma-veteran-only", MA, R, "Being a veteran alone is not an exemption.",
         {"veteran": True}),
    Case("ma-tribal", MA, E, "Member of a federally recognized tribe.", {"tribal_member": True}),
    Case("ma-incarceration", MA, E, "Recently released from jail or prison.",
         {"recently_incarcerated": True}),
    Case("ma-foster", MA, E, "Former foster youth under 26.",
         {"former_foster_youth_under_26": True, "age": 24}),
    Case("ma-inpatient", MA, E, "Recent hospital or inpatient stay (PA hardship exception).",
         {"recent_hospital_or_inpatient": True}),
    Case("ma-meets-snap", MA, E,
         "Gets SNAP and meets the SNAP work rule: excluded from Medicaid's (435.554(c)(7); DHS "
         "FAQ 2).",
         {"monthly_work_hours": 85, "receives_snap": True}, programs=(SNAP, MA)),
    Case("ma-snap-selected-not-received", MA, C,
         "Asked us to check SNAP but does not get SNAP: MA-EX-SNAP does not apply; 85 hours "
         "still meets Medicaid's own rule.",
         {"monthly_work_hours": 85, "receives_snap": False}, programs=(SNAP, MA)),
    Case("ma-snap-time-limited", MA, E,
         "Not meeting the SNAP work rule but in the three time-limited SNAP months (DHS FAQ 2).",
         {"receives_snap": True, "snap_time_limited": True}, programs=(SNAP, MA)),
    Case("ma-snap-time-limited-ma-only", MA, E,
         "Same person, asking about Medicaid only: getting SNAP is a fact, not a program choice.",
         {"receives_snap": True, "snap_time_limited": True}),
    Case("ma-snap-exempt-not-excluded", MA, R,
         "Gets SNAP but is exempt from the SNAP work rule (homeless), so not 'subject to' it; "
         "homelessness is not a Medicaid exemption.",
         {"receives_snap": True, "homeless": True}, programs=(SNAP, MA)),
    Case("ma-snap-receipt-unknown", MA, N,
         "Checking both programs, but we do not know if they get SNAP. If they do and are in "
         "their time-limited months, they are excluded; so ask.",
         unset=("receives_snap",), programs=(SNAP, MA)),
    Case("ma-snap-receipt-unknown-ma-only", MA, N,
         "Asked about Medicaid only and we do not know if they get SNAP: still ask, because "
         "the time-limited SNAP months would exclude them.",
         unset=("receives_snap",)),
    Case("ma-snap-not-time-limited", MA, R,
         "Gets SNAP, not meeting its work rule and not in the time-limited months (SNAP is "
         "about to end): no exclusion.",
         {"receives_snap": True, "snap_time_limited": False}, programs=(SNAP, MA)),
    Case("ma-tanf-work", MA, E, "Meeting TANF work requirements (435.554(c)(6)).",
         {"receiving_tanf": True, "meeting_tanf_work_rules": True}),
    Case("ma-tanf-only", MA, R, "Gets TANF but is not meeting its work requirements.",
         {"receiving_tanf": True, "meeting_tanf_work_rules": False}),
    Case("ma-tanf-compliance-unknown", MA, N, "Gets TANF; whether the work rules are met is unknown.",
         {"receiving_tanf": True}, unset=("meeting_tanf_work_rules",)),
    Case("ma-household-income", MA, C,
         "Own earnings $200, household income $900: the test is household income (435.552(f)(2)).",
         {"monthly_work_hours": 20, "monthly_earned_income": 200,
          "household_monthly_income": 900}),
    Case("ma-household-income-low", MA, R, "Household income $579 is below $580.",
         {"monthly_work_hours": 20, "monthly_earned_income": 200,
          "household_monthly_income": 579}),
    Case("ma-household-income-unknown", MA, N,
         "Own earnings $200; household income unknown, so the income test can't be decided.",
         {"monthly_work_hours": 20, "monthly_earned_income": 200},
         unset=("household_monthly_income",)),
    Case("ma-own-income-580-household-unknown", MA, C,
         "Own earnings of $580 are part of household income, so they are enough alone.",
         {"monthly_work_hours": 40, "monthly_earned_income": 580},
         unset=("household_monthly_income",)),
    # ---------------- Medicaid: missing information ----------------
    Case("ma-hours-unknown", MA, N, "Hours and income unknown: can't decide yet.",
         unset=("monthly_work_hours", "monthly_earned_income")),
    Case("ma-caregiver-unknown", MA, N, "Caregiving status unknown, no other path met.",
         unset=("caregiver_of_disabled_person",)),
    # ---------------- SNAP ABAWD (7 U.S.C. 2015(o) as amended by H.R. 1) ----------------
    Case("snap-base", SNAP, R, "Able-bodied adult with no hours."),
    Case("snap-age-60", SNAP, R, "H.R. 1 raised the age limit to 64.", {"age": 60}),
    Case("snap-age-65", SNAP, E, "65 and over is outside the time limit.", {"age": 65}),
    Case("snap-child-13", SNAP, E, "Household with a child under 14 (H.R. 1).",
         {"parent_of_child_under_14": True, "parent_of_child_under_18": True}),
    Case("snap-child-15", SNAP, R, "Since Nov 1 2025, a child 14+ no longer exempts.",
         {"parent_of_child_under_18": True}),
    Case("snap-pregnant", SNAP, E, "Pregnancy exempts.",
         {"pregnant": True, "pregnant_or_postpartum": True}),
    Case("snap-postpartum", SNAP, R, "SNAP counts pregnancy only, not postpartum.",
         {"pregnant": False, "pregnant_or_postpartum": True}),
    Case("snap-works-30h", SNAP, E, "30+ hours a week (129/month) exempts (7 CFR 273.7(b)).",
         {"monthly_work_hours": 130, "monthly_earned_income": 900}),
    Case("snap-earns-30x", SNAP, E, "Earnings of 30 x min wage per week ($935/month) exempt.",
         {"monthly_work_hours": 60, "monthly_earned_income": 940}),
    Case("snap-hours-80", SNAP, C, "80 hours a month meets the ABAWD rule.",
         {"monthly_work_hours": 85, "monthly_earned_income": 700}),
    Case("snap-volunteer", SNAP, C, "Unpaid work counts toward 80 (273.24(a)(2)(iii)).",
         {"monthly_work_hours": 40, "monthly_volunteer_hours": 45}),
    Case("snap-uc", SNAP, E, "Receiving unemployment compensation.",
         {"receiving_unemployment": True}),
    Case("snap-sud", SNAP, E, "In drug or alcohol treatment.", {"in_sud_treatment": True}),
    Case("snap-unfit", SNAP, E, "Physically or mentally unfit for work.",
         {"medically_frail": True}),
    Case("snap-caregiver", SNAP, E, "Caring for an incapacitated person.",
         {"caregiver_of_disabled_person": True}),
    Case("snap-tribal", SNAP, E, "Tribal member exemption added by H.R. 1.",
         {"tribal_member": True}),
    Case("snap-veteran", SNAP, R,
         "The veteran exemption ended Oct 31 2025; no VA disability rating.",
         {"veteran": True, "va_disability_rating_10_plus": False}),
    Case("snap-veteran-va-10", SNAP, E,
         "Veteran with a VA disability rating of 10% or more (Handbook 536.2, Qual Code 02).",
         {"veteran": True, "va_disability_rating_10_plus": True}),
    Case("snap-veteran-rating-unknown", SNAP, N,
         "Veteran; disability benefits and VA rating unknown.",
         {"veteran": True}, unset=("receives_disability_benefits",)),
    Case("snap-disability-benefit", SNAP, E,
         "Gets SSDI, SSI or another disability benefit (536.2, Qual Code 02).",
         {"receives_disability_benefits": True}),
    Case("snap-homeless", SNAP, E,
         "PA exempts every homeless person: chronic is Qual Code 10, shorter is ETP 16 "
         "(536.2; PFS-22526-536). Was `at_risk` before issue #84.",
         {"homeless": True}),
    Case("snap-homeless-unknown", SNAP, N, "Housing status unknown and nothing else met.",
         unset=("homeless",)),
    Case("snap-dv", SNAP, E,
         "Unable to work as a survivor of domestic violence (536.2, Qual Code 10).",
         {"domestic_violence_survivor": True}),
    Case("snap-tanf-work", SNAP, E,
         "Subject to and complying with TANF work requirements (273.7(b)(1)(iii); ETP 12).",
         {"receiving_tanf": True, "meeting_tanf_work_rules": True}),
    Case("snap-tanf-only", SNAP, R, "Gets TANF but is not meeting its work requirements.",
         {"receiving_tanf": True, "meeting_tanf_work_rules": False}),
    Case("snap-return-60", SNAP, E,
         "Worked in the last six months and expects 20+ hours a week within 60 days (536 "
         "Appendix B, ETP 15; state discretionary).",
         {"expects_return_to_work_60_days": True}),
    Case("snap-age-55", SNAP, R, "PA: PEERs are 'Age 18 through 64' (536.1); 55 is covered.",
         {"age": 55}),
    Case("snap-foster-24", SNAP, R,
         "The former foster youth exemption ended Oct 31 2025 (DHS briefing, Aug 26 2026).",
         {"age": 24, "former_foster_youth_under_26": True}),
    Case("snap-work-20-29", SNAP, C,
         "Works 20-29 hours a week under $217.50: meeting the rule, Qual Code 5 (536.2).",
         {"monthly_work_hours": 100, "monthly_earned_income": 800}),
    # ---------------- SNAP college students (7 CFR 273.5) ----------------
    Case("snap-student-no-exemption", SNAP, R,
         "College student 18-49, half-time, 10 hrs work, no work-study: fails the student rule.",
         {"age": 20, "enrolled_in_school": True, "school_enrollment_level": "half_time",
          "higher_education_student": True, "monthly_work_hours": 10,
          "monthly_earned_income": 120}),
    Case("snap-student-work-study", SNAP, E,
         "Student with work-study meets a 273.5 exemption; half-time students are exempt "
         "from ABAWD (273.7(b)(1)(viii)).",
         {"age": 22, "enrolled_in_school": True, "school_enrollment_level": "half_time",
          "higher_education_student": True, "work_study": True, "monthly_work_hours": 10,
          "monthly_earned_income": 120}),
    Case("snap-student-works-20", SNAP, E,
         "Student working 20 hrs/week (80/month) meets a 273.5 exemption.",
         {"age": 22, "enrolled_in_school": True, "school_enrollment_level": "full_time",
          "higher_education_student": True, "monthly_work_hours": 85,
          "monthly_earned_income": 900}),
    Case("snap-student-unknown-ws", SNAP, N, "Student; work-study status unknown.",
         {"age": 22, "enrolled_in_school": True, "school_enrollment_level": "half_time",
          "higher_education_student": True, "monthly_work_hours": 10,
          "monthly_earned_income": 120},
         unset=("work_study",)),
    Case("snap-student-age-55", SNAP, E,
         "Student rule is only for ages 18-49; half-time school exempts from ABAWD.",
         {"age": 55, "enrolled_in_school": True, "school_enrollment_level": "half_time",
          "higher_education_student": True}),
    # ---------- SNAP college students: every PA DHS exemption (issue #33) ----------
    # Sources: 7 CFR 273.5(b); PA DHS "SNAP for college students" and "college employability
    # programs" pages (checked Dec 11 2026).
    Case("snap-stu-work-study-8h", SNAP, E,
         "Jordan: work-study counts regardless of hours (PA; 273.5(b)(6)); 8 hrs/week.",
         {**STU, "work_study": True, "monthly_work_hours": 34.4,
          "monthly_earned_income": 430}),
    Case("snap-stu-work-19h", SNAP, R, "19 hrs/week (76/month) is under the 20-hour exemption.",
         {**STU, "monthly_work_hours": 76, "monthly_earned_income": 760}),
    Case("snap-stu-child-under-6", SNAP, E, "Caring for a child under 6 (273.5(b)(8)).",
         {**STU, **KID, "child_under_6": True}),
    Case("snap-stu-child-6-11-no-care", SNAP, E,
         "Child 6-11 and adequate child care unavailable (273.5(b)(9)).",
         {**STU, **KID, "child_6_to_11_without_care": True}),
    Case("snap-stu-child-6-11-has-care", SNAP, R,
         "Child 6-11 with child care, not single full-time: no student exemption (ABAWD child "
         "exemption alone doesn't pass the student rule).",
         {**STU, **KID}),
    Case("snap-stu-single-parent-ft", SNAP, E,
         "Single parent, full-time, child under 12 (273.5(b)(10)).",
         {**STU, **KID, "school_enrollment_level": "full_time",
          "single_parent_child_under_12": True}),
    Case("snap-stu-single-parent-half", SNAP, R,
         "Single-parent exemption needs full-time enrollment; this student is half-time.",
         {**STU, **KID, "single_parent_child_under_12": True}),
    Case("snap-stu-child-ages-unknown", SNAP, N,
         "Has a child under 14 but the age band (under 6 / 6-11) is unknown.",
         {**STU, **KID},
         unset=("child_under_6", "child_6_to_11_without_care", "single_parent_child_under_12")),
    Case("snap-stu-act101", SNAP, E,
         "Enrolled in compliance with Act 101, approved at any school (514 Appendix A).",
         {**STU, "in_approved_ce_program": True, "ce_program": "act_101"}),
    Case("snap-stu-program-unnamed", SNAP, N,
         "Says they are in an approved program but not which one: can't check it against the "
         "list.",
         {**STU, "in_approved_ce_program": True}),
    Case("snap-stu-trio-upward-bound", SNAP, E, "TRIO Upward Bound counts at any school.",
         {**STU, "ce_program": "trio_upward_bound", "school_name": "Penn State University"}),
    Case("snap-stu-trio-sss-pitt", SNAP, E,
         "TRIO SSS at the University of Pittsburgh is on the list (514 Appendix A).",
         {**STU, "ce_program": "trio_sss", "school_name": "University of Pittsburgh"}),
    Case("snap-stu-trio-sss-pennwest", SNAP, E, "TRIO SSS at PennWest Clarion is on the list.",
         {**STU, "ce_program": "trio_sss", "school_name": "PennWest Clarion"}),
    Case("snap-stu-trio-sss-other-school", SNAP, R,
         "TRIO SSS counts 'at the following IHEs only' (Pitt, PennWest); Penn State is not one.",
         {**STU, "ce_program": "trio_sss", "school_name": "Penn State University"}),
    Case("snap-stu-trio-sss-branch-campus", SNAP, N,
         "A Pitt branch campus: the list says 'University of Pittsburgh'; we can't tell if the "
         "branch is covered, so never exempt.",
         {**STU, "ce_program": "trio_sss",
          "school_name": "University of Pittsburgh at Johnstown"}),
    Case("snap-stu-trio-sss-no-school", SNAP, N, "TRIO SSS, school unknown.",
         {**STU, "ce_program": "trio_sss"}),
    Case("snap-stu-mcnair-pennwest", SNAP, R,
         "TRIO McNair is approved at the University of Pittsburgh only.",
         {**STU, "ce_program": "trio_mcnair", "school_name": "PennWest California"}),
    Case("snap-stu-program-not-listed", SNAP, R,
         "A program that is not on DHS's list is not a student exemption.",
         {**STU, "ce_program": "other", "school_name": "Penn State University"}),
    Case("snap-stu-tanf", SNAP, E, "Receiving TANF (273.5(b)(3)).",
         {**STU, "receiving_tanf": True}),
    Case("snap-stu-tanf-unknown", SNAP, R,
         "TANF/approved program unknown and nothing else met: still no exemption (documented "
         "choice; the interview asks).",
         STU, unset=("receiving_tanf", "in_approved_ce_program")),
    Case("snap-stu-age-50", SNAP, E,
         "Student aged 50 is outside 18-49 (273.5(b)(1)); half-time school covers ABAWD.",
         {**STU, "age": 50}),
    Case("snap-stu-unfit", SNAP, E, "Physically or mentally unfit (273.5(b)(2)).",
         {**STU, "has_disability": True}),
    Case("snap-stu-meal-plan-10", SNAP, E,
         "PA: a meal plan of 10 or fewer meals a week doesn't block SNAP.",
         {**STU, "work_study": True, "meal_plan_meals_per_week": 10}),
    Case("snap-stu-meal-plan-14", SNAP, R,
         "PA: more than 10 meals a week on a meal plan means not eligible, even with "
         "work-study.",
         {**STU, "work_study": True, "meal_plan_meals_per_week": 14}),
    Case("snap-stu-meal-plan-unknown", SNAP, E,
         "Meal plan unknown is not held against the student (soft gate).",
         {**STU, "work_study": True}, unset=("meal_plan_meals_per_week",)),
    # ---------------- Medicaid: the time model (issue #85) ----------------
    # DHS FAQ 11: "at least one month since your last renewal"; DHS briefing Aug 26 2026 slide
    # 9: "one of the six months since last renewal"; FAQ 11 for applicants: "the month before
    # the month you applied".
    Case("ma-time-one-month-is-enough", MA, C,
         "One month of 90 hours in the window meets the rule, though every other month is low "
         "(FAQ 11: at least one month since your last renewal).",
         {**SEP, "monthly_history": [*LOW[:1], month("2027-05", 90, 600), *LOW[2:]]}),
    Case("ma-time-one-income-month", MA, C,
         "One window month with household income of $600 is enough; hours never reach 80.",
         {**SEP, "monthly_history": [*LOW[:3], month("2027-07", 30, 600), LOW[4]]}),
    Case("ma-time-no-month-qualifies", MA, R,
         "Five known months in the window, none reaches 80 hours or $580.",
         {**SEP, "monthly_history": LOW}),
    Case("ma-time-good-month-too-old", MA, R,
         "A 90-hour month in January 2027 is more than six months before a September renewal "
         "(briefing slide 9: one of the six months since last renewal).",
         {**SEP, "monthly_history": [month("2027-01", 90, 700), *LOW]}),
    Case("ma-time-edge-sixth-month-back", MA, R,
         "Only March qualifies: the sixth month back. DHS has not said whether it counts, so we "
         "never call it enough (documented choice).",
         {**SEP, "monthly_history": [month("2027-03", 90, 700), *LOW]}),
    Case("ma-time-edge-renewal-month", MA, R,
         "Only September, the month the renewal is due, qualifies. Same edge: not counted.",
         {**SEP, "monthly_history": [*LOW, month("2027-09", 90, 700)]}),
    Case("ma-time-month-unknown", MA, N,
         "No known month qualifies and one window month has no hours yet: can't tell.",
         {**SEP, "monthly_history": [*LOW[:4], month("2027-08", None, None)]}),
    Case("ma-time-history-beats-undated", MA, R,
         "The undated '90 hours a month' is not used once dated months cover the window and "
         "none qualifies.",
         {**SEP, "monthly_work_hours": 90, "monthly_history": LOW}),
    Case("ma-time-no-history-falls-back", MA, C,
         "A renewal date but no monthly history: today's single-month answer stands.",
         {**SEP, "monthly_work_hours": 90}),
    Case("ma-time-history-without-dates", MA, R,
         "A history but no renewal or application date: we can't say which months count, so "
         "the single-month facts (0 hours) decide. Never a false OK.",
         {"monthly_history": [month("2027-05", 90, 700)]}),
    Case("ma-time-exempt-ignores-history", MA, E,
         "An exemption does not depend on any month: a parent of a child under 14 is exempt "
         "with no qualifying month.",
         {**SEP, **KID, "monthly_history": LOW}),
    Case("ma-time-last-renewal-cuts-window", MA, R,
         "Last renewal in June: May is before it, so a 90-hour May does not count (FAQ 11: "
         "since your last renewal).",
         {**SEP, "last_renewal_month": "2027-06",
          "monthly_history": [month("2027-05", 90, 700), month("2027-07", 20, 150),
                              month("2027-08", 20, 150)]}),
    Case("ma-time-after-last-renewal", MA, C,
         "Last renewal in June: a 90-hour July is after it and before the renewal month.",
         {**SEP, "last_renewal_month": "2027-06",
          "monthly_history": [month("2027-07", 90, 700), month("2027-08", 20, 150)]}),
    Case("ma-time-applicant-month-before", MA, C,
         "Applying August 10 2027: July is the month before, and July has 90 hours (FAQ 11).",
         {"application_date": "2027-08-10",
          "monthly_history": [month("2027-06", 10, 80), month("2027-07", 90, 700)]}),
    Case("ma-time-applicant-wrong-month", MA, R,
         "Applying August 10 2027: June had 90 hours but July, the month before, had 20 (FAQ "
         "11: if you apply in March, you need to show February).",
         {"application_date": "2027-08-10",
          "monthly_history": [month("2027-06", 90, 700), month("2027-07", 20, 150)]}),
    Case("ma-time-hold-harmless-still-at-risk", MA, R,
         "Renewal due March 31 2027, inside hold harmless, and no qualifying month. The status "
         "stays at_risk: hold harmless delays the loss, it does not meet the rule. The "
         "timeline says the renewal is protected.",
         {"renewal_date": "2027-03-31",
          "monthly_history": [month(m, 20, 150) for m in
                              ("2026-10", "2026-11", "2026-12", "2027-01", "2027-02")]}),
    Case("ma-time-pre-2027-month-counts", MA, C,
         "Renewal due March 2027: a 90-hour November 2026 is in the window (briefing slide 8: "
         "'If someone applies in January 2027, they need to show work in December 2026').",
         {"renewal_date": "2027-03-31", "monthly_history": [month("2026-11", 90, 700)]}),
    Case("ma-jordan-school", MA, C,
         "Jordan: half-time school meets Medicaid; SNAP is exempt (not compliant), so "
         "MA-EX-SNAP does not apply.",
         {**STU, "work_study": True, "monthly_work_hours": 34.4,
          "monthly_earned_income": 430}, programs=(SNAP, MA)),
]
