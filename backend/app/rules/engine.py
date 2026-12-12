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
from app.rules.base import PACK, Context, Kind, Rule, Tri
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


# Source statuses that get one plain line under a verdict, most serious first.
UNSETTLED = ("contested", "state-discretionary")


def result_caveats(result: ProgramResult) -> list[str]:
    """Which unsettled source statuses an exempt or compliant verdict rests on.

    Empty unless every rule that decided the verdict has an unsettled source. If one settled
    rule also decides it, the verdict stands without the others, so nothing is flagged. Reads
    the policy pack by rule id, so it gives the same answer for results a client sends back.
    """
    kind = {Status.exempt: Kind.exemption, Status.compliant: Kind.compliance}.get(result.status)
    if kind is None:
        return []
    kinds = {r.rule_id: r.kind for r in RULES[result.program]}
    deciding = [
        PACK.rule_status(h.rule_id)
        for h in result.hits
        if h.met is True and kinds.get(h.rule_id) == kind
    ]
    if not deciding or "current" in deciding:
        return []
    return [s for s in UNSETTLED if s in deciding]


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
            source_status=PACK.rule_status(rule.rule_id),
        )
        for rule, met in results
        if rule.kind not in _STUDENT_ONLY or snap.is_student(facts) is not False
    ]
    result = ProgramResult(
        program=program,
        status=status,
        hits=hits,
        missing_facts=missing,
        deadline=deadline(facts, program),
    )
    result.caveats = result_caveats(result)
    return result


def decision_note(results: list[ProgramResult], lang: Lang = Lang.en, final: bool = True) -> str:
    """Say plainly that the rules engine decided this (not AI) and which rules it relied on.

    `final` adds that DHS makes the final decision. A document that already says so once (the
    packet) passes final=False.
    """
    cited = [h.rule_id for r in results for h in r.hits if h.met is True]
    if lang == Lang.es:
        rules = ", ".join(cited) if cited else "ninguna regla cumplida todavía"
        tail = " El DHS toma la decisión final." if final else ""
        return (
            f"Decidido por el motor de reglas de CoverageKeeper v{RULES_VERSION} ({rules}), "
            f"no por IA.{tail}"
        )
    rules = ", ".join(cited) if cited else "no rule met yet"
    tail = " DHS makes the final decision." if final else ""
    return (
        f"Decided by the CoverageKeeper rules engine v{RULES_VERSION} ({rules}), not by AI.{tail}"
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
    for res in results:  # a result held at needs_info has no verdict to put a caveat on
        res.caveats = result_caveats(res)
    return EvaluateResponse(
        results=results,
        rules_version=RULES_VERSION,
        disclaimer=DISCLAIMER,
        decided_by="rules-engine",
        decision_note=decision_note(results) + note(unverified),
        unverified_fields=unverified,
    )
