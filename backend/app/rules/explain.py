"""Explainability layer for the rules engine. No model calls, and no change to engine results.

`explain(facts)` runs the same deterministic engine as /api/evaluate and re-reads its output as a
trace: which rules decided the verdict, which facts each rule read, and which unknown facts would
have changed the outcome. `what_if(facts, changes)` re-runs the engine on changed facts and diffs
the two traces.

Facts read: each Rule already declares `facts`. A few rules also read fallback fields that the
declaration leaves out (see EXTRA_READS). A test checks the combined list is complete by changing
every other field and confirming the rule's result never moves.

Missing facts: for each unknown field a rule reads, we try a few sample values through the real
engine. The field is reported only if some value changes the program's status.
"""

from typing import Any

from pydantic import BaseModel, Field, ValidationError

from ..schemas import EvaluateResponse, Facts, Program, ProgramResult, Status
from . import engine
from .base import Kind, Rule

# Fields a rule reads beyond Rule.facts (fallbacks and shared helpers in medicaid.py / snap.py).
EXTRA_READS: dict[str, tuple[str, ...]] = {
    "MA-EX-PREGNANT": ("pregnant",),
    "MA-EX-VETERAN": ("veteran", "has_disability"),
    "MA-CE-SCHOOL": ("higher_education_student",),
    "MA-EX-TANF": ("receiving_tanf",),
    "SNAP-EX-TANF": ("receiving_tanf",),
    "SNAP-EX-DISABILITY-BENEFIT": (
        "va_disability_rating_10_plus",
        "va_total_disability",
        "veteran",
    ),
    "SNAP-EX-CHILD": ("parent_of_child_under_18",),
    "SNAP-EX-PREGNANT": ("pregnant_or_postpartum",),
    "SNAP-EX-STUDENT": ("higher_education_student",),
    "SNAP-STUDENT-ELIG": (
        "enrolled_in_school",
        "school_enrollment_level",
        "parent_of_child_under_18",
        "child_under_6",
        "child_6_to_11_without_care",
        "single_parent_child_under_12",
        "receiving_tanf",
        "in_approved_ce_program",
        "ce_program",
        "school_name",
    ),
    "SNAP-STU-CHILD-UNDER-6": ("parent_of_child_under_14", "parent_of_child_under_18"),
    "SNAP-STU-CHILD-6-11": ("parent_of_child_under_14", "parent_of_child_under_18"),
    "SNAP-STU-SINGLE-PARENT": (
        "parent_of_child_under_14",
        "parent_of_child_under_18",
        "child_under_6",
        "child_6_to_11_without_care",
    ),
    "SNAP-STUDENT-MEALPLAN": (
        "higher_education_student",
        "enrolled_in_school",
        "school_enrollment_level",
    ),
}

# Values tried for an unknown fact when asking "would knowing this change the outcome?".
_PROBES: dict[str, tuple[Any, ...]] = {
    "age": (17, 30, 55),
    "monthly_work_hours": (0, 40, 100),
    "monthly_volunteer_hours": (0, 40, 100),
    "monthly_job_training_hours": (0, 40, 100),
    "monthly_earned_income": (0, 300, 2000),
    "household_monthly_income": (0, 300, 2000),
    "ce_program": ("act_101", "trio_sss", "other"),
    "school_name": ("University of Pittsburgh", "Penn State University"),
    "meal_plan_meals_per_week": (0, 14),
    "school_enrollment_level": ("full_time", "half_time", "less_than_half_time"),
}

_KIND_ORDER = {
    Kind.gate: 0,
    Kind.soft_gate: 1,
    Kind.compliance: 2,
    Kind.exemption: 3,
    Kind.student_exemption: 4,
}
_GATES = (Kind.gate.value, Kind.soft_gate.value)
_RISK_ORDER = (Status.at_risk, Status.needs_info, Status.compliant, Status.exempt)
_NAMES = {Program.medicaid: "Medicaid", Program.snap: "SNAP"}


# ---------- response models ----------


class TraceRule(BaseModel):
    rule_id: str
    title: str
    program: Program
    kind: str
    result: str  # "met" | "not_met" | "unknown"
    fired: bool  # true when this rule helped decide the program's verdict
    role: str  # "decided" | "supporting" | "needs_fact" | "not_applicable"
    facts_used: dict[str, Any]  # known facts the rule read, with their values
    facts_missing: list[str]  # unknown facts that would have changed the program's status
    citation_url: str
    source_url: str  # same link as citation_url, named for the UI
    reason: str  # plain language, from the engine's own explanation
    source_status: str = "current"  # "current" | "contested" | "state-discretionary"


class TraceProgram(BaseModel):
    program: Program
    status: Status
    deciding_rule_ids: list[str]
    missing_facts: list[str]
    caveats: list[str] = Field(default_factory=list)  # see ProgramResult.caveats


class ExplainRequest(BaseModel):
    facts: Facts


class ExplainResponse(BaseModel):
    verdict: Status  # the most cautious status across the programs checked
    summary: str
    programs: list[TraceProgram]
    rules: list[TraceRule]  # deciding rules first
    rules_version: str
    decided_by: str = "rules-engine"
    note: str = (
        "The rules engine decided this, not AI. The AI model only reads documents and asks "
        "questions."
    )


class WhatIfRequest(BaseModel):
    facts: Facts
    changes: dict[str, Any] = Field(default_factory=dict)


class ChangedRule(BaseModel):
    rule_id: str
    title: str
    program: Program
    before: str  # "met" | "not_met" | "unknown" | "not_shown"
    after: str
    fired_before: bool
    fired_after: bool


class WhatIfResponse(BaseModel):
    before: ExplainResponse
    after: ExplainResponse
    changed_rules: list[ChangedRule]
    verdict_changed: bool
    explanation: str
    applied_changes: dict[str, Any]
    decided_by: str = "rules-engine"


# ---------- helpers ----------


def _rules_by_id() -> dict[str, Rule]:
    return {r.rule_id: r for rules in engine.RULES.values() for r in rules}


def rule_reads(rule: Rule) -> tuple[str, ...]:
    """Every Facts field this rule reads: its declaration plus any fallbacks."""
    return tuple(dict.fromkeys((*rule.facts, *EXTRA_READS.get(rule.rule_id, ()))))


def _result(met: bool | None) -> str:
    return "met" if met is True else "not_met" if met is False else "unknown"


def _with(facts: Facts, **values: Any) -> Facts:
    return Facts.model_validate({**facts.model_dump(), **values})


def _status_of(facts: Facts, program: Program) -> Status:
    res = next(r for r in engine.evaluate(facts).results if r.program == program)
    return res.status


def _flips(facts: Facts, program: Program, field: str, cache: dict) -> bool:
    """True if some sample value for an unknown `field` changes the program's status."""
    key = (program, field)
    if key not in cache:
        base = _status_of(facts, program)
        probes = _PROBES.get(field, (True, False))
        cache[key] = any(_status_of(_with(facts, **{field: p}), program) != base for p in probes)
    return cache[key]


def _deciding(res: ProgramResult, rules: dict[str, Rule]) -> list[str]:
    """Rule ids that decided this program's status, following engine._status."""
    hits = [(h, rules[h.rule_id]) for h in res.hits]

    def pick(pred) -> list[str]:
        out = [(h, r) for h, r in hits if pred(h, r)]
        out.sort(key=lambda p: _KIND_ORDER[p[1].kind])
        return [h.rule_id for h, _ in out]

    blockers = pick(lambda h, r: r.kind in (Kind.gate, Kind.soft_gate) and h.met is False)
    if blockers:
        return blockers
    decisive = (Kind.exemption, Kind.compliance, Kind.gate)
    if res.status == Status.exempt:
        return pick(lambda h, r: r.kind == Kind.exemption and h.met is True)
    if res.status == Status.compliant:
        return pick(lambda h, r: r.kind == Kind.compliance and h.met is True)
    if res.status == Status.needs_info:
        gates = pick(lambda h, r: r.kind == Kind.gate and h.met is None)
        return gates or pick(lambda h, r: r.kind in decisive and h.met is None)
    return pick(lambda h, r: r.kind in (Kind.exemption, Kind.compliance) and h.met is False)


def _summary(programs: list[TraceProgram], by_id: dict[str, TraceRule]) -> str:
    parts = []
    for p in programs:
        name = _NAMES[p.program]
        titles = [by_id[i].title for i in p.deciding_rule_ids[:2]]
        if p.status == Status.exempt:
            parts.append(f"{name}: you are exempt from the work rule. The reason: {titles[0]}.")
        elif p.status == Status.compliant:
            parts.append(f"{name}: you meet the work rule. The way you meet it: {titles[0]}.")
        elif p.status == Status.needs_info:
            need = ", ".join(f.replace("_", " ") for f in p.missing_facts[:3]) or "a few more facts"
            parts.append(f"{name}: we can't tell yet. We still need to know this: {need}.")
        elif titles and by_id[p.deciding_rule_ids[0]].kind in _GATES:
            parts.append(f"{name}: you are at risk. You do not pass this rule: {titles[0]}.")
        else:
            parts.append(
                f"{name}: you are at risk. We found no exemption and no way you meet the "
                "work rule yet."
            )
    return " ".join(parts)


# ---------- public API ----------


def explain(facts: Facts) -> ExplainResponse:
    ev: EvaluateResponse = engine.evaluate(facts)
    rules = _rules_by_id()
    order = {p: i for i, p in enumerate(dict.fromkeys(facts.programs))}
    cache: dict = {}
    dump = facts.model_dump(mode="json")

    programs: list[TraceProgram] = []
    trace: list[tuple[int, int, int, TraceRule]] = []
    for res in ev.results:
        deciding = _deciding(res, rules)
        programs.append(
            TraceProgram(
                program=res.program,
                status=res.status,
                deciding_rule_ids=deciding,
                missing_facts=res.missing_facts,
                caveats=res.caveats,
            )
        )
        for idx, hit in enumerate(res.hits):
            rule = rules[hit.rule_id]
            reads = rule_reads(rule)
            fired = hit.rule_id in deciding and hit.met is not None
            if fired:
                role, group = "decided", 0
            elif hit.met is True:
                role, group = "supporting", 1
            elif hit.met is None:
                role, group = "needs_fact", 2
            else:
                role, group = "not_applicable", 3
            used = {f: dump[f] for f in reads if dump[f] is not None}
            missing = [f for f in reads if dump[f] is None and _flips(facts, res.program, f, cache)]
            if hit.rule_id == "MA-EX-SNAP":
                snap = next((r for r in ev.results if r.program == Program.snap), None)
                used["snap_result"] = snap.status.value if snap else "not checked"
            pos = deciding.index(hit.rule_id) if fired else idx
            trace.append(
                (
                    group,
                    order.get(res.program, 0),
                    pos,
                    TraceRule(
                        rule_id=hit.rule_id,
                        title=hit.title,
                        program=res.program,
                        kind=rule.kind.value,
                        result=_result(hit.met),
                        fired=fired,
                        role=role,
                        facts_used=used,
                        facts_missing=missing,
                        citation_url=hit.citation_url,
                        source_url=hit.citation_url,
                        reason=hit.explanation,
                        source_status=hit.source_status,
                    ),
                )
            )
    trace.sort(key=lambda t: t[:3])
    ordered = [t[3] for t in trace]
    verdict = min((p.status for p in programs), key=_RISK_ORDER.index, default=Status.needs_info)
    return ExplainResponse(
        verdict=verdict,
        summary=_summary(programs, {r.rule_id: r for r in ordered}),
        programs=programs,
        rules=ordered,
        rules_version=ev.rules_version,
    )


def validate_changes(facts: Facts, changes: dict[str, Any]) -> Facts:
    """Apply `changes` to `facts`. Raises ValueError for a name not in Facts or a bad value."""
    unknown = sorted(set(changes) - set(Facts.model_fields))
    if unknown:
        raise ValueError(f"Not a Facts field: {', '.join(unknown)}")
    try:
        return _with(facts, **changes)
    except ValidationError as exc:
        bad = ", ".join(".".join(str(x) for x in e["loc"]) for e in exc.errors())
        raise ValueError(f"Invalid value for: {bad}") from exc


def what_if(facts: Facts, changes: dict[str, Any]) -> WhatIfResponse:
    changed = validate_changes(facts, changes)
    before, after = explain(facts), explain(changed)
    b = {(r.program, r.rule_id): r for r in before.rules}
    a = {(r.program, r.rule_id): r for r in after.rules}
    diffs: list[ChangedRule] = []
    for key in dict.fromkeys([*a, *b]):
        rb, ra = b.get(key), a.get(key)
        res_b = rb.result if rb else "not_shown"
        res_a = ra.result if ra else "not_shown"
        fired_b, fired_a = bool(rb and rb.fired), bool(ra and ra.fired)
        if (res_b, fired_b) != (res_a, fired_a):
            src = ra or rb
            assert src is not None
            diffs.append(
                ChangedRule(
                    rule_id=src.rule_id,
                    title=src.title,
                    program=src.program,
                    before=res_b,
                    after=res_a,
                    fired_before=fired_b,
                    fired_after=fired_a,
                )
            )
    diffs.sort(key=lambda d: (not (d.fired_before or d.fired_after), d.program.value))
    flipped = before.verdict != after.verdict or any(
        pb.status != pa.status for pb, pa in zip(before.programs, after.programs, strict=False)
    )
    what = ", ".join(f"{k} to {v!r}" for k, v in changes.items()) or "nothing"
    if flipped:
        moves = [
            f"{_NAMES[pb.program]} moves from {pb.status.value} to {pa.status.value}"
            for pb, pa in zip(before.programs, after.programs, strict=False)
            if pb.status != pa.status
        ]
        lead = [d for d in diffs if d.fired_before != d.fired_after][:2]
        why = (
            " Rules that changed the outcome: " + ", ".join(d.rule_id for d in lead) + "."
            if lead
            else ""
        )
        explanation = f"If {what}, " + " and ".join(moves) + "." + why
    elif diffs:
        explanation = (
            f"If {what}, the verdict stays the same, but {len(diffs)} rule result(s) change."
        )
    else:
        explanation = f"If {what}, no rule result changes, so the verdict stays the same."
    return WhatIfResponse(
        before=before,
        after=after,
        changed_rules=diffs,
        verdict_changed=flipped,
        explanation=explanation,
        applied_changes=changes,
    )
