"""Deterministic rules engine for /api/evaluate. No LLM calls.

Status per program:
1. exempt     - any exemption is met
2. compliant  - else, any way of complying (hours, income, school) is met
3. needs_info - else, some rule can't be decided yet (missing_facts says which Facts to ask)
4. at_risk    - else
A "gate" rule (the SNAP college student rule) can then pull exempt/compliant down to
needs_info (gate unknown) or at_risk (gate failed).
"""

from datetime import date, timedelta

from app.rules import medicaid, snap
from app.rules.base import Context, Kind, Rule, Tri
from app.rules.pack_guard import hold_unverified, note
from app.schemas import EvaluateResponse, Facts, Lang, Program, ProgramResult, RuleHit, Status

RULES_VERSION = "2026-12-12"

DISCLAIMER = (
    "This is information, not a legal decision. DHS makes the decision. Check with your County "
    "Assistance Office (1-877-395-8930, or 215-560-7226 in Philadelphia). Pennsylvania starts "
    "ending Medicaid for not meeting the work rule on July 1, 2027. Until then, you still must "
    "answer notices and renew on time."
)

RULES: dict[Program, list[Rule]] = {
    Program.medicaid: medicaid.RULES,
    Program.snap: snap.RULES,
}

NOTICE_RESPONSE_DAYS: dict[Program, int] = {
    Program.medicaid: medicaid.NOTICE_RESPONSE_DAYS,
    Program.snap: snap.NOTICE_RESPONSE_DAYS,
}

# SNAP first: the Medicaid rule MA-EX-SNAP depends on the SNAP result.
_ORDER = (Program.snap, Program.medicaid)


def fair_hearing_deadline(action_date: date) -> date:
    """Last day to ask for a SNAP fair hearing: 90 days from the CAO's action.

    55 Pa. Code 275.3(b)(4); 7 CFR 273.15(g).
    """
    return action_date + timedelta(days=snap.SNAP_FAIR_HEARING_DAYS)


def deadline(facts: Facts, program: Program) -> date | None:
    """Earliest of (notice_date + response window), renewal_date and, for a SNAP denial, the
    fair-hearing deadline."""
    candidates = []
    if facts.notice_date is not None:
        candidates.append(facts.notice_date + timedelta(days=NOTICE_RESPONSE_DAYS[program]))
    if facts.renewal_date is not None:
        candidates.append(facts.renewal_date)
    if program == Program.snap and facts.snap_denied and facts.snap_denial_date is not None:
        candidates.append(fair_hearing_deadline(facts.snap_denial_date))
    return min(candidates) if candidates else None


_DECIDING = (Kind.exemption, Kind.compliance, Kind.gate)
_STUDENT_ONLY = (Kind.student_exemption, Kind.soft_gate)


def _status(results: list[tuple[Rule, Tri]]) -> tuple[Status, bool]:
    """Return the status and whether only a gate rule is holding it at needs_info."""

    def of(kind: Kind) -> list[Tri]:
        return [met for rule, met in results if rule.kind == kind]

    if any(m is True for m in of(Kind.exemption)):
        status = Status.exempt
    elif any(m is True for m in of(Kind.compliance)):
        status = Status.compliant
    elif any(met is None for rule, met in results if rule.kind in _DECIDING):
        status = Status.needs_info
    else:
        status = Status.at_risk

    gates = of(Kind.gate)
    if any(g is False for g in gates + of(Kind.soft_gate)):
        return Status.at_risk, False
    if any(g is None for g in gates) and status in (Status.exempt, Status.compliant):
        return Status.needs_info, True
    return status, False


def evaluate_program(facts: Facts, program: Program, ctx: Context) -> ProgramResult:
    results = [(rule, rule.predicate(facts, ctx)) for rule in RULES[program]]
    status, gate_only = _status(results)

    missing: list[str] = []
    if status == Status.needs_info:
        for rule, met in results:
            if rule.kind not in _DECIDING:
                continue
            if met is None and (rule.kind == Kind.gate or not gate_only):
                missing += [f for f in rule.missing(facts) if f not in missing]

    hits = [
        RuleHit(
            rule_id=rule.rule_id,
            title=rule.title,
            met=met,
            explanation=rule.explain(facts, met),
            citation_url=rule.citation_url,
            evidence_needed=list(rule.evidence_needed),
        )
        for rule, met in results
        if rule.kind not in _STUDENT_ONLY or snap.is_student(facts) is not False
    ]
    return ProgramResult(
        program=program,
        status=status,
        hits=hits,
        missing_facts=missing,
        deadline=deadline(facts, program),
    )


def decision_note(results: list[ProgramResult], lang: Lang = Lang.en) -> str:
    """Say plainly that the rules engine checked this (not AI), which rules it relied on, and
    that DHS decides."""
    cited = [h.rule_id for r in results for h in r.hits if h.met is True]
    if lang == Lang.es:
        rules = ", ".join(cited) if cited else "ninguna regla cumplida todavía"
        return (
            f"Revisado por el motor de reglas de CoverageKeeper v{RULES_VERSION} ({rules}), "
            "no por IA. El DHS toma la decisión."
        )
    rules = ", ".join(cited) if cited else "no rule met yet"
    return (
        f"Checked by the CoverageKeeper rules engine v{RULES_VERSION} ({rules}), not by AI. "
        "DHS makes the decision."
    )


def evaluate(facts: Facts) -> EvaluateResponse:
    by_program: dict[Program, ProgramResult] = {}
    ctx = Context()
    for program in _ORDER:
        if program in facts.programs:
            by_program[program] = evaluate_program(facts, program, ctx)
            if program == Program.snap:
                ctx = Context(snap_status=by_program[program].status)
        elif program == Program.snap and facts.receives_snap is True:
            # The person gets SNAP but only asked about Medicaid. MA-EX-SNAP still needs to
            # know whether they are exempt from the SNAP work rule; the SNAP result is not shown.
            ctx = Context(snap_status=evaluate_program(facts, program, ctx).status)
    # Keep the order the caller asked for.
    seen = dict.fromkeys(facts.programs)
    results = [by_program[p] for p in seen]
    unverified = hold_unverified(results)
    return EvaluateResponse(
        results=results,
        rules_version=RULES_VERSION,
        disclaimer=DISCLAIMER,
        decided_by="rules-engine",
        decision_note=decision_note(results) + note(unverified),
        unverified_fields=unverified,
    )
