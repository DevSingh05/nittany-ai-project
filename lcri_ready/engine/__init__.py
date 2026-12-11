"""Deterministic LCRI compliance engine (owner: engine agent). Interface:

    evaluate(inventory: Inventory, as_of: date) -> ComplianceReport

Code decides compliance here. No model output is used. Every finding comes from a `Rule` in
`engine/rules.py`; a rule that is not verified against a primary source returns
`unverified_rule` and never drives MET / DUE / OVERDUE.

Conventions:
  * A line is the worse of its two sides: lead > GRR > unknown > non_lead. So a line is unknown
    if either side is unknown and neither side is lead/GRR. Nothing is ever labelled "safe".
  * `percent_unknown` is on a 0 to 100 scale, rounded to 2 decimals. 0.0 for an empty inventory.
  * A due date is inclusive: on the due date the status is DUE; the day after it is OVERDUE.
  * The inventory carries no submission records, so date-bound deliverables are DUE or OVERDUE
    by date and the `detail` says completion is not tracked.
"""

from __future__ import annotations

import math
from datetime import date
from typing import Callable, Sequence

from ..schemas import (
    ComplianceReport,
    Finding,
    FindingStatus,
    Inventory,
    Material,
    ServiceLine,
)
from . import rules as R
from .rules import Rule

__all__ = ["evaluate", "classify_line", "validation_sample_size"]

_SEVERITY = {Material.LEAD: 3, Material.GRR: 2, Material.UNKNOWN: 1, Material.NON_LEAD: 0}


def classify_line(line: ServiceLine) -> Material:
    """Worse of the two sides. Lead > GRR > unknown > non_lead."""
    return max((line.utility_side, line.customer_side), key=lambda m: _SEVERITY[m])


def validation_sample_size(pool: int) -> int:
    """Minimum two-point validations for a non-lead validation pool (Table 1)."""
    if pool <= 0:
        return 0
    if pool < R.VALIDATION_SMALL_POOL_LIMIT:
        return math.ceil(pool * R.VALIDATION_SMALL_POOL_FRACTION)
    for upper, count in R.VALIDATION_TABLE:
        if pool <= upper:
            return count
    return R.VALIDATION_MAX


def _by_date(due: date, as_of: date) -> FindingStatus:
    return FindingStatus.DUE if as_of <= due else FindingStatus.OVERDUE


def _when(due: date, as_of: date) -> str:
    days = (due - as_of).days
    if days >= 0:
        return f"due {due.isoformat()} ({days} days from {as_of.isoformat()})"
    return f"was due {due.isoformat()} ({-days} days before {as_of.isoformat()})"


def _next_jan_30(as_of: date) -> date:
    year = max(as_of.year, R.FIRST_ANNUAL_UPDATE.year)
    candidate = date(year, 1, 30)
    if candidate < as_of:
        candidate = date(year + 1, 1, 30)
    return max(candidate, R.FIRST_ANNUAL_UPDATE)


class _Ctx:
    def __init__(self, inventory: Inventory, as_of: date) -> None:
        self.inventory = inventory
        self.as_of = as_of
        self.counts = {"lead": 0, "grr": 0, "non_lead": 0, "unknown": 0, "total": 0}
        self.classified: list[tuple[ServiceLine, Material]] = []
        key = {
            Material.LEAD: "lead",
            Material.GRR: "grr",
            Material.NON_LEAD: "non_lead",
            Material.UNKNOWN: "unknown",
        }
        for line in inventory.lines:
            m = classify_line(line)
            self.classified.append((line, m))
            self.counts[key[m]] += 1
            self.counts["total"] += 1

    @property
    def pool(self) -> int:
        """Replacement pool: lead + GRR + unknown."""
        c = self.counts
        return c["lead"] + c["grr"] + c["unknown"]

    def finding(
        self,
        rule: Rule,
        status: FindingStatus,
        detail: str,
        action: str | None,
        due: date | None = None,
        **extra: object,
    ) -> Finding:
        shown_due = due if due is not None else rule.due_date
        inputs: dict[str, object] = {
            "as_of": self.as_of.isoformat(),
            "due_date": shown_due.isoformat() if shown_due else None,
            "days_remaining": (shown_due - self.as_of).days if shown_due else None,
            "rule_verified": rule.verified,
            "rule_date_checked": rule.date_checked.isoformat(),
            "counts": dict(self.counts),
            "replacement_pool": self.pool,
            **extra,
        }
        return Finding(
            rule_id=rule.rule_id,
            title=rule.title,
            status=status,
            due_date=due if due is not None else rule.due_date,
            detail=detail,
            citation=rule.citation,
            source_url=rule.source_url,
            verified=rule.verified,
            action=action,
            inputs=inputs,
        )


def _baseline(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    n = c.counts["total"]
    if n == 0:
        return c.finding(
            rule,
            _by_date(due, c.as_of),
            f"Inventory has no service lines. Baseline inventory {_when(due, c.as_of)}.",
            "Build the inventory of every service line and connector, regardless of ownership.",
        )
    return c.finding(
        rule,
        _by_date(due, c.as_of),
        f"{n} lines listed. Baseline inventory {_when(due, c.as_of)}. Submission to the State is not tracked here.",
        "Add connector material and street address (or locational ID) for each line, then submit to the State.",
    )


def _plan(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    if c.counts["total"] == 0:
        return c.finding(rule, FindingStatus.NEEDS_INFO, "Inventory is empty, so plan applicability cannot be decided.", "Build the inventory first.")
    if c.pool == 0:
        return c.finding(
            rule,
            FindingStatus.NOT_APPLICABLE,
            "No lead, GRR or unknown lines in this inventory. A replacement plan is required only when at least one exists.",
            None,
        )
    return c.finding(
        rule,
        _by_date(due, c.as_of),
        f"{c.pool} lead, GRR or unknown lines require a plan. Plan {_when(due, c.as_of)}. Submission is not tracked here.",
        "Write the replacement plan (unknown-line strategy, full-replacement procedure, funding, communication, prioritization) and submit it to the State.",
    )


def _update(rule: Rule, c: _Ctx) -> Finding:
    if c.counts["total"] == 0:
        return c.finding(rule, FindingStatus.NEEDS_INFO, "Inventory is empty, so update applicability cannot be decided.", "Build the inventory first.")
    if c.pool == 0:
        return c.finding(
            rule,
            FindingStatus.NOT_APPLICABLE,
            "All lines are non-lead. Annual updates are not required unless a lead or GRR line is later found.",
            None,
        )
    nxt = _next_jan_30(c.as_of)
    return c.finding(
        rule,
        FindingStatus.DUE,
        f"Next annual update {_when(nxt, c.as_of)}. Must include counts per material, lead connector counts, and full/partial replacements in the past year.",
        "Prepare the annual inventory update and post it publicly.",
        due=nxt,
    )


def _unknown(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    n = c.counts["unknown"]
    if c.counts["total"] == 0:
        return c.finding(rule, FindingStatus.NEEDS_INFO, "Inventory is empty.", "Build the inventory first.")
    if n == 0:
        return c.finding(rule, FindingStatus.MET, "No lines are currently categorized unknown. This depends on the accuracy of the inventory.", None)
    pct = round(100 * n / c.counts["total"], 2)
    return c.finding(
        rule,
        _by_date(due, c.as_of),
        f"{n} of {c.counts['total']} lines ({pct}%) are unknown. Identification {_when(due, c.as_of)}, unless the State sets an earlier deadline.",
        f"Inspect and document the material of {n} unknown lines, highest inspection priority first.",
        unknown_lines=n, percent_unknown=pct,
    )


def _replace(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    n = c.counts["lead"] + c.counts["grr"]
    if c.counts["total"] == 0:
        return c.finding(rule, FindingStatus.NEEDS_INFO, "Inventory is empty.", "Build the inventory first.")
    if n == 0:
        return c.finding(rule, FindingStatus.MET, "No lines are currently categorized lead or GRR. Unknown lines may still turn out to be lead.", None)
    return c.finding(
        rule,
        _by_date(due, c.as_of),
        f"{c.counts['lead']} lead and {c.counts['grr']} GRR lines. Full replacement {_when(due, c.as_of)} "
        "(assumes the 10 program-year deadline; a State-set shorter or deferred deadline would differ).",
        f"Replace {n} lead/GRR lines in full (both sides). Partial replacements do not count.",
    )


def _rate(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    if c.counts["total"] == 0:
        return c.finding(rule, FindingStatus.NEEDS_INFO, "Inventory is empty.", "Build the inventory first.")
    if c.pool == 0:
        return c.finding(rule, FindingStatus.NOT_APPLICABLE, "Replacement pool (lead + GRR + unknown) is empty.", None)
    per_year = math.ceil(c.pool * R.ANNUAL_REPLACEMENT_FRACTION)
    base = (
        f"Pool of {c.pool} lines (lead + GRR + unknown) implies about {per_year} full replacements per year. "
        f"First assessment {_when(due, c.as_of)}."
    )
    if c.as_of > due:
        return c.finding(
            rule,
            FindingStatus.NEEDS_INFO,
            base + " The inventory has no replacement history, so the cumulative rate cannot be computed.",
            "Supply counts of full replacements by program year to assess the cumulative average rate.",
            annual_replacement_fraction=R.ANNUAL_REPLACEMENT_FRACTION, replacements_per_year=per_year,
        )
    return c.finding(
        rule,
        FindingStatus.DUE,
        base + " Pool is taken from the current inventory; the rule uses the baseline inventory.",
        f"Plan for at least {per_year} full replacements per year.",
        annual_replacement_fraction=R.ANNUAL_REPLACEMENT_FRACTION, replacements_per_year=per_year,
    )


def _validation(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    if c.counts["total"] == 0:
        return c.finding(rule, FindingStatus.NEEDS_INFO, "Inventory is empty.", "Build the inventory first.")
    pool = sum(
        1
        for line, m in c.classified
        if m == Material.NON_LEAD and not (line.install_year is not None and line.install_year > R.LEAD_BAN_YEAR)
    )
    if pool == 0:
        return c.finding(rule, FindingStatus.NOT_APPLICABLE, "No non-lead lines in the validation pool.", None)
    need = validation_sample_size(pool)
    return c.finding(
        rule,
        _by_date(due, c.as_of),
        f"Validation pool {pool} non-lead lines (lines installed after {R.LEAD_BAN_YEAR} excluded; "
        f"two-point inspection status is not tracked, so none are excluded for it). Minimum {need} random validations. "
        f"Validation {_when(due, c.as_of)}.",
        f"Randomly select {need} non-lead lines and confirm material by visual inspection at two points.",
        validation_pool=pool, minimum_validations=need, lead_ban_year=R.LEAD_BAN_YEAR,
    )


def _schools(rule: Rule, c: _Ctx) -> Finding:
    due = rule.due_date
    assert due is not None
    flagged = [line for line, _ in c.classified if line.is_school_or_childcare]
    if not flagged:
        return c.finding(
            rule,
            FindingStatus.NEEDS_INFO,
            "No lines are flagged as a school or child care facility. The rule covers elementary schools and child care facilities served by the system.",
            "Identify elementary schools and child care facilities served and flag their lines.",
            flagged_lines=0,
        )
    ids = ", ".join(line.line_id for line in flagged)
    return c.finding(
        rule,
        _by_date(due, c.as_of),
        f"{len(flagged)} flagged lines (queue: {ids}). Sampling {_when(due, c.as_of)}. "
        "The flag does not separate elementary schools from other schools, so confirm which qualify.",
        "Schedule tap sampling for the flagged facilities.",
        flagged_lines=len(flagged),
    )


def _unverified(rule: Rule, c: _Ctx) -> Finding:
    return Finding(
        rule_id=rule.rule_id,
        title=rule.title,
        status=FindingStatus.UNVERIFIED_RULE,
        due_date=None,
        detail=f"The rule text could not be confirmed from a primary source, so no decision is made. {rule.note}".strip(),
        citation=rule.citation,
        source_url=rule.source_url,
        verified=False,
        action="Check the current rule text with PA DEP before relying on this.",
        inputs={"as_of": c.as_of.isoformat(), "due_date": None, "days_remaining": None, "rule_verified": False,
                "rule_date_checked": rule.date_checked.isoformat(), "counts": dict(c.counts),
                "replacement_pool": c.pool, "reason": "rule text not confirmed from a primary source"},
    )


_EVALUATORS: dict[str, Callable[[Rule, _Ctx], Finding]] = {
    "LCRI-INV-BASELINE": _baseline,
    "LCRI-PLAN": _plan,
    "LCRI-INV-UPDATE": _update,
    "LCRI-INV-UNKNOWN": _unknown,
    "LCRI-REPLACE": _replace,
    "LCRI-REPLACE-RATE": _rate,
    "LCRI-INV-VALIDATION": _validation,
    "LCRI-SCHOOLS": _schools,
}


def evaluate(inventory: Inventory, as_of: date, rules: Sequence[Rule] | None = None) -> ComplianceReport:
    ctx = _Ctx(inventory, as_of)
    findings: list[Finding] = []
    for rule in R.RULES if rules is None else rules:
        evaluator = _EVALUATORS.get(rule.rule_id)
        if not rule.verified or evaluator is None:
            findings.append(_unverified(rule, ctx))
        else:
            findings.append(evaluator(rule, ctx))
    total = ctx.counts["total"]
    pct = round(100 * ctx.counts["unknown"] / total, 2) if total else 0.0
    return ComplianceReport(
        pws_id=inventory.system.pws_id,
        as_of=as_of,
        provenance=inventory.system.provenance,
        counts=ctx.counts,
        percent_unknown=pct,
        findings=findings,
    )
