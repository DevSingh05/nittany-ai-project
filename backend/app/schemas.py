"""Shared API contract for CoverageKeeper. Every agent builds against these models.

Change this file only with a note on the Message Board: frontend and backend both depend on it.
"""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field, model_validator

from app.rules.time_model import Timeline


class Lang(StrEnum):
    en = "en"
    es = "es"


class Program(StrEnum):
    medicaid = "medicaid"  # PA Medicaid expansion adults, 19-64
    snap = "snap"  # SNAP able-bodied adults (ABAWD rules)


# ---------- Facts about the person (filled by extraction + interview) ----------


MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"  # "YYYY-MM"
MAX_HISTORY_MONTHS = 36


class MonthRecord(BaseModel):
    """What the person did in one calendar month (issue #85). None means unknown, not zero."""

    month: str = Field(pattern=MONTH_PATTERN)
    work_hours: float | None = Field(default=None, ge=0)
    volunteer_hours: float | None = Field(default=None, ge=0)
    job_training_hours: float | None = Field(default=None, ge=0)
    earned_income: float | None = Field(default=None, ge=0)  # the person's own pay
    household_income: float | None = Field(default=None, ge=0)  # the whole household
    # In school at least half-time that month. None: use what Facts says about school.
    school_half_time: bool | None = None


class Facts(BaseModel):
    """Everything the rules engine may look at. None means unknown, not false."""

    age: int | None = None
    programs: list[Program] = Field(default_factory=lambda: [Program.medicaid])
    county: str | None = None

    # work / income (monthly)
    monthly_work_hours: float | None = None
    monthly_earned_income: float | None = None
    monthly_volunteer_hours: float | None = None
    monthly_job_training_hours: float | None = None
    # Medicaid income test: MAGI-based income of the whole household, before taxes
    # (42 CFR 435.552(f)(2); DHS: "household's monthly income").
    household_monthly_income: float | None = None

    # school
    enrolled_in_school: bool | None = None
    school_enrollment_level: str | None = None  # "full_time" | "half_time" | "less_than_half_time"
    # SNAP student rule (7 CFR 273.5): enrolled at least half-time in a college or university
    higher_education_student: bool | None = None
    work_study: bool | None = None  # has a federal or state work-study job
    # SNAP student exemptions (7 CFR 273.5(b); PA DHS "SNAP for college students"), all optional.
    receiving_tanf: bool | None = None  # 273.5(b)(3)
    in_approved_ce_program: bool | None = None  # 273.5(b)(11): Act 101, TRIO, Chafee ETG, ...
    # Which DHS-approved program (a key of app.rules.snap.CE_PROGRAMS, or "other"), and the
    # school. PA approves some programs at named schools only (SNAP Handbook 514 Appendix A).
    ce_program: str | None = None
    school_name: str | None = None
    child_under_6: bool | None = None  # 273.5(b)(8): cares for a household child under 6
    child_6_to_11_without_care: bool | None = None  # 273.5(b)(9): child 6-11, no adequate care
    single_parent_child_under_12: bool | None = None  # 273.5(b)(10): needs full-time enrollment
    # PA: no meal plan, or one with 10 or fewer meals a week (averaged over the term). 0 = none.
    meal_plan_meals_per_week: float | None = None

    # household / caregiving
    parent_of_child_under_14: bool | None = None  # Medicaid: dependent child 13 or under
    parent_of_child_under_18: bool | None = None  # SNAP rule
    caregiver_of_disabled_person: bool | None = None
    pregnant_or_postpartum: bool | None = None  # Medicaid counts both
    pregnant: bool | None = None  # pregnant now (SNAP counts pregnancy only)

    # health
    medically_frail: bool | None = None
    has_disability: bool | None = None
    in_sud_treatment: bool | None = None
    recent_hospital_or_inpatient: bool | None = None
    # Medically frail categories (42 CFR 435.554(c)(5)(i)(A)-(E)); all optional.
    blind_or_ssa_disabled: bool | None = None  # (A) blind or disabled under SSA sec. 1614
    substance_use_disorder: bool | None = None  # (B) not in stable recovery for 5+ years
    disabling_mental_disorder: bool | None = None  # (C)
    adl_limiting_disability: bool | None = None  # (D) limits an activity of daily living
    serious_complex_condition: bool | None = None  # (E) serious or complex medical condition
    # SNAP Handbook 536.2 Qual Code 02: gets a disability benefit (SSDI, SSI, VA 10%+,
    # disability-related MA, employer disability pension, other public or private benefit).
    receives_disability_benefits: bool | None = None
    va_disability_rating_10_plus: bool | None = None  # the veteran's own VA rating, 10% or more

    # other statuses
    veteran: bool | None = None
    va_total_disability: bool | None = None  # VA total (100%) disability rating
    tribal_member: bool | None = None
    recently_incarcerated: bool | None = None
    receiving_unemployment: bool | None = None
    homeless: bool | None = None
    former_foster_youth_under_26: bool | None = None
    # SNAP Handbook 536.2 Qual Code 10: unable to work as a victim or survivor of domestic violence
    domestic_violence_survivor: bool | None = None
    # Meets TANF work requirements (42 CFR 435.554(c)(6); SNAP Handbook 535.3 ETP code 12)
    meeting_tanf_work_rules: bool | None = None
    # SNAP Handbook 536 Appendix B (ETP 15): worked in the last 6 months and expects to be back
    # at work 20+ hours a week within 60 days
    expects_return_to_work_60_days: bool | None = None
    # Medicaid SNAP link (42 CFR 435.554(c)(7); DHS FAQ 2)
    receives_snap: bool | None = None  # the household gets SNAP now
    snap_time_limited: bool | None = None  # in the three time-limited months of SNAP

    # dates
    renewal_date: date | None = None
    notice_date: date | None = None
    # SNAP denial notice (snap_notice document): the fair-hearing clock runs from this date.
    snap_denied: bool | None = None
    snap_denial_date: date | None = None

    # The time model (issue #85, app/rules/time_model.py). All optional and additive.
    # Month the next Medicaid renewal is due, when only the month is known ("YYYY-MM").
    # renewal_date, when set, wins.
    renewal_month: str | None = Field(default=None, pattern=MONTH_PATTERN)
    # Month of the last completed Medicaid renewal ("YYYY-MM").
    last_renewal_month: str | None = Field(default=None, pattern=MONTH_PATTERN)
    # New applicants: the day they apply (or plan to apply) for Medicaid.
    application_date: date | None = None
    # Month-by-month history. When given with a renewal or application date, the Medicaid
    # result uses the best month in the window instead of the single undated month above.
    monthly_history: list[MonthRecord] | None = Field(default=None, max_length=MAX_HISTORY_MONTHS)


# ---------- Document extraction ----------


class DocType(StrEnum):
    dhs_notice = "dhs_notice"
    paystub = "paystub"
    school_enrollment = "school_enrollment"
    medical_note = "medical_note"
    financial_aid_offer = "financial_aid_offer"  # aid offer: work-study award, enrollment, term
    snap_notice = "snap_notice"  # SNAP denial or verification notice
    other = "other"


CONFIRM_BELOW = 0.8  # fields under this confidence go to needs_confirmation


class ExtractedDocument(BaseModel):
    doc_type: DocType
    summary: str  # one plain-language sentence
    fields: dict[str, str | float | int | bool | None] = Field(default_factory=dict)
    facts_update: Facts  # facts this document supports (merge into session facts)
    confidence: float = Field(ge=0, le=1)
    filename: str | None = None
    # Per-field confidence (0..1) and the exact text on the document that supports each field.
    field_confidence: dict[str, float] = Field(default_factory=dict)
    field_quotes: dict[str, str] = Field(default_factory=dict)
    # Field names the person should confirm (confidence below CONFIRM_BELOW). Filled automatically
    # from field_confidence when left empty.
    needs_confirmation: list[str] = Field(default_factory=list)
    # True when the server is in DEMO_MODE, so no model read the file. The result is then either
    # a bundled sample document recognized by its bytes, or a "not read" fallback.
    demo: bool = False

    @model_validator(mode="after")
    def _fill_needs_confirmation(self) -> "ExtractedDocument":
        if not self.needs_confirmation and self.field_confidence:
            self.needs_confirmation = [
                k for k, v in self.field_confidence.items() if v < CONFIRM_BELOW
            ]
        return self


# ---------- Eligibility (deterministic rules engine; no LLM) ----------


class Status(StrEnum):
    exempt = "exempt"
    compliant = "compliant"
    at_risk = "at_risk"
    needs_info = "needs_info"


class RuleHit(BaseModel):
    rule_id: str  # e.g. "MA-EX-CAREGIVER"
    title: str
    met: bool | None  # None = can't tell yet
    explanation: str
    citation_url: str
    evidence_needed: list[str] = Field(default_factory=list)  # documents that prove it
    # How settled the rule's source is, from the policy pack: "current", "contested" (in court,
    # can still change) or "state-discretionary" (Pennsylvania chose it and can change it).
    source_status: str = "current"


class ProgramResult(BaseModel):
    program: Program
    status: Status
    hits: list[RuleHit]
    missing_facts: list[str] = Field(default_factory=list)  # Facts field names to ask about
    deadline: date | None = None
    # Dates and the months that count, each with its source (app/rules/time_model.py).
    timeline: Timeline | None = None
    # Set only when an exempt or compliant status rests entirely on rules whose source is not
    # settled: "contested" and/or "state-discretionary". Empty for every other result.
    caveats: list[str] = Field(default_factory=list)


class EvaluateRequest(BaseModel):
    facts: Facts


class EvaluateResponse(BaseModel):
    results: list[ProgramResult]
    rules_version: str
    disclaimer: str
    # What produced the result: always the deterministic rules engine, never the model. DHS
    # makes the final decision on the case. The field name is part of the API and stays.
    decided_by: str = "rules-engine"
    # e.g. "Decided by the CoverageKeeper rules engine v2026-12-12 (MA-EX-CAREGIVER), not by AI.
    # DHS makes the final decision."
    decision_note: str = ""
    # Policy-pack fields that are not verified yet. Empty means every number is verified.
    unverified_fields: list[str] = Field(default_factory=list)


# ---------- Interview (Claude) ----------


# Request size limits (issue #87). Generous for a real conversation, small enough that one request
# cannot carry megabytes of text into a model call. The scripted interview asks at most 8 questions.
MAX_MESSAGE_CHARS = 2000  # one chat message
MAX_MESSAGES = 60  # messages in one /api/interview request
MAX_DOCUMENTS = 12  # extracted documents in one request
MAX_MISSING_FACTS = 80  # more than the number of Facts fields


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str = Field(max_length=MAX_MESSAGE_CHARS)


class InterviewRequest(BaseModel):
    messages: list[ChatMessage] = Field(max_length=MAX_MESSAGES)
    facts: Facts
    lang: Lang = Lang.en
    # Facts field names (from ProgramResult.missing_facts) to ask about first.
    missing_facts: list[str] = Field(default_factory=list, max_length=MAX_MISSING_FACTS)
    # Extracted documents, so the provenance guard can accept numbers that come from them.
    documents: list[ExtractedDocument] = Field(default_factory=list, max_length=MAX_DOCUMENTS)


class GuardReport(BaseModel):
    """What the provenance guard did to this reply (app/guard.py)."""

    checked: int = 0  # quantities checked, across every draft
    verified: int = 0  # quantities in the delivered reply, all traced to a source
    rejected: list[str] = Field(default_factory=list)  # quantities with no source, as written
    repaired: bool = False  # the model fixed it on the second try
    fallback_used: bool = False  # both drafts failed, so a template question was sent
    tampered: bool = False  # the server-side demo switch (GUARD_TAMPER) was on
    # Facts the live model proposed this turn (app/ai/grounding.py). Always 0 for the script.
    facts_accepted: int = 0  # traced to the person's words or a confirmed value, so applied
    facts_held: int = 0  # no trace: not applied, sent back in pending_facts to confirm
    facts_rejected: int = 0  # not a usable value (unknown field, wrong type, out of range)


class PendingFact(BaseModel):
    """A fact the model proposed that does not trace to the person. Not in `facts`, and not seen
    by the rules engine, until the person confirms it."""

    field: str  # Facts field name
    value: bool | int | float | str  # dates as YYYY-MM-DD
    reason: str  # "not_in_messages" | "answer_unclear" | "differs_from_answer"


class InterviewProgress(BaseModel):
    """Where the person is in a short interview: question `asked` of about `total`."""

    asked: int
    total: int


class InterviewResponse(BaseModel):
    reply: str
    facts: Facts  # updated facts
    done: bool  # true when the rules engine has what it needs
    guard: GuardReport | None = None
    # Set by the scripted (demo) interviewer. The live interviewer leaves them empty.
    field: str | None = None  # the Facts field this reply asks about
    choices: list[str] = Field(default_factory=list)  # quick replies, in the reply's language
    progress: InterviewProgress | None = None
    # Live interviewer only: proposed facts waiting for a one-tap "is this right?" from the person.
    pending_facts: list[PendingFact] = Field(default_factory=list)
    # True when the server is in DEMO_MODE: the reply came from the script, not from a model.
    demo: bool = False


# ---------- Packet ----------


class PacketRequest(BaseModel):
    facts: Facts
    results: list[ProgramResult]
    documents: list[ExtractedDocument] = Field(default_factory=list, max_length=MAX_DOCUMENTS)
    lang: Lang = Lang.en
    name: str | None = None
    # Extra pages after the main packet. None = include only when relevant to this person.
    include_appeal: bool | None = None
    include_clinician: bool | None = None


# ---------- Demo personas ----------


class Persona(BaseModel):
    id: str
    name: str
    tagline: str
    facts: Facts
    documents: list[ExtractedDocument]
    sample_files: list[str] = Field(
        default_factory=list
    )  # paths under /demo-docs/ in frontend public/
