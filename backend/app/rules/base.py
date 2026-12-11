"""Shared pieces for the rule tables: the Rule record and three-valued helpers.

Every predicate returns True (met), False (not met) or None (can't tell yet).
None always means "we don't know", never "no".
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum

from app.policy_pack import active_pack
from app.schemas import Facts, Program, Status

Tri = bool | None

# Constants come from the active state policy pack (app/policy_packs). Federal minimum wage has
# been $7.25 since 2009 (29 U.S.C. 206(a)(1)(C)).
PACK = active_pack()
FEDERAL_MIN_WAGE = PACK.shared_value("federal_min_wage_usd")
WORK_HOURS_PER_MONTH = PACK.shared_value("work_hours_per_month")


class Kind(StrEnum):
    exemption = "exemption"  # met -> the work rule does not apply (status exempt)
    compliance = "compliance"  # met -> the person meets the work rule (status compliant)
    gate = "gate"  # not met -> eligibility problem even if exempt or compliant
    # One way past the SNAP college student rule (7 CFR 273.5(b)). Shown for students only;
    # the SNAP-STUDENT-ELIG gate combines them, so on their own they don't change the status.
    student_exemption = "student_exemption"
    # Like a gate, but only a known "no" counts: unknown never holds the status at needs_info.
    soft_gate = "soft_gate"


@dataclass(frozen=True)
class Context:
    """Results computed earlier that some rules depend on."""

    snap_status: Status | None = None


Predicate = Callable[[Facts, Context], Tri]
Explain = str | Callable[[Facts], str]


@dataclass(frozen=True)
class Rule:
    rule_id: str
    program: Program
    kind: Kind
    title: str
    citation_url: str
    facts: tuple[str, ...]  # Facts fields the predicate reads
    predicate: Predicate
    yes: Explain  # plain-language text when met is True
    no: Explain  # ... when met is False
    unknown: Explain  # ... when met is None
    evidence_needed: tuple[str, ...] = ()
    # Fields to ask about when the predicate returns None even though every field it
    # reads is known (e.g. pregnant_or_postpartum=True, but SNAP only counts pregnancy).
    ask: tuple[str, ...] = field(default=())
    # Optional override for which Facts to ask about when the predicate returns None.
    missing_fn: Callable[[Facts], list[str]] | None = None

    def explain(self, facts: Facts, met: Tri) -> str:
        text = self.yes if met is True else self.no if met is False else self.unknown
        return text(facts) if callable(text) else text

    def missing(self, facts: Facts) -> list[str]:
        if self.missing_fn is not None:
            return self.missing_fn(facts)
        unknown = [f for f in self.facts if getattr(facts, f) is None]
        return unknown or list(self.ask)


# ---------- three-valued helpers ----------


def any_true(*vals: Tri) -> Tri:
    """True if any is True; False if all are False; otherwise None."""
    if any(v is True for v in vals):
        return True
    if all(v is False for v in vals):
        return False
    return None


def at_least(value: float | None, threshold: float) -> Tri:
    return None if value is None else value >= threshold


def hours_total(facts: Facts) -> tuple[float, bool]:
    """Sum of work + volunteer + job training hours, and whether every part is known."""
    parts = (
        facts.monthly_work_hours,
        facts.monthly_volunteer_hours,
        facts.monthly_job_training_hours,
    )
    return sum(p for p in parts if p is not None), all(p is not None for p in parts)


def hours_at_least(facts: Facts, threshold: float) -> Tri:
    total, complete = hours_total(facts)
    if total >= threshold:
        return True
    return False if complete else None


def school_half_time_or_more(facts: Facts) -> Tri:
    level = facts.school_enrollment_level
    if facts.enrolled_in_school is False:
        return False
    if level in ("half_time", "full_time"):
        return True
    if level == "less_than_half_time":
        return False
    if facts.higher_education_student is True:  # defined as at least half-time in college
        return True
    return None


def fmt_hours(x: float | None) -> str:
    return "an unknown number of" if x is None else f"{x:g}"


def fmt_money(x: float | None) -> str:
    return "an unknown amount" if x is None else f"${x:,.2f}".replace(".00", "")
