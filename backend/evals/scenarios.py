"""Labeled scenarios for the rules engine.

Each expected status was written from the policy text (H.R. 1, 42 CFR 435.551-558,
7 U.S.C. 2015, 7 CFR 273.5/273.7/273.24 and PA DHS guidance), not by running the engine.
Every case starts from BASE: a fully described 35-year-old who meets no exemption and has no
qualifying hours, income or school. One or two facts are then changed, the way a caseworker
would reason about "what if this person also ...".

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
}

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
        for name in self.unset:
            f[name] = None
        f["programs"] = [p.value for p in (self.programs or (self.program,))]
        return f


E, C, R, N = Status.exempt, Status.compliant, Status.at_risk, Status.needs_info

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
    Case("ma-disability", MA, E, "Disability that limits daily activities (435.554(c)(5)).",
         {"has_disability": True}),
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
    Case("ma-meets-snap", MA, E, "Meets SNAP work rules, so exempt from Medicaid's (435.554(c)(7)).",
         {"monthly_work_hours": 85}, programs=(SNAP, MA)),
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
    Case("snap-veteran", SNAP, R, "H.R. 1 removed the veteran exemption.", {"veteran": True}),
    Case("snap-homeless", SNAP, R, "H.R. 1 removed homelessness (statute; PA page still lists it).",
         {"homeless": True}),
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
]
