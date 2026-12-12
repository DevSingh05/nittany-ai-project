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

from app.rules import medicaid, snap, time_model
from app.rules.base import PACK, Context, Kind, Rule, Tri, hours_total
from app.rules.pack_guard import hold_unverified, note
from app.schemas import (
    EvaluateResponse,
    Facts,
    Lang,
    MonthRecord,
    Program,
    ProgramResult,
    RuleHit,
    Status,
)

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


def timeline(facts: Facts, program: Program, today: date) -> time_model.Timeline:
    """The time model's view of this person (app/rules/time_model.py). Dates only."""
    if program == Program.medicaid:
        return time_model.medicaid_timeline(
            today,
            renewal_date=facts.renewal_date,
            renewal_month=facts.renewal_month,
            last_renewal_month=facts.last_renewal_month,
            application_date=facts.application_date,
            notice_date=facts.notice_date,
        )
    denial = facts.snap_denial_date if facts.snap_denied else None
    return time_model.snap_timeline(
        today, notice_date=facts.notice_date, denial_date=denial, renewal_date=facts.renewal_date
    )


# ---------- monthly history: the best month in the window (issue #85) ----------

BEST_MONTH_PREFIX = "This is about {month}, your best month in the months that count. "


def month_facts(facts: Facts, rec: MonthRecord) -> Facts:
    """`facts` with the single-month numbers replaced by one month's record.

    A blank in the record is unknown for that month. It never falls back to the undated number.
    School is the exception: a record that does not say uses what Facts says about school.
    """
    update: dict = {
        "monthly_work_hours": rec.work_hours,
        "monthly_volunteer_hours": rec.volunteer_hours,
        "monthly_job_training_hours": rec.job_training_hours,
        "monthly_earned_income": rec.earned_income,
        "household_monthly_income": rec.household_income,
    }
    if rec.school_half_time is True:
        update |= {"enrolled_in_school": True, "school_enrollment_level": "half_time"}
    elif rec.school_half_time is False:
        update |= {"enrolled_in_school": False, "school_enrollment_level": None}
    return facts.model_copy(update=update)


def _month_name(month: str) -> str:
    return time_model.first_day(month).strftime("%B %Y")


def window_records(facts: Facts, tl: time_model.Timeline) -> list[MonthRecord]:
    """History records inside the window, oldest first.

    `today` plays no part: a status depends only on the facts and dates the person gave.
    """
    if not facts.monthly_history or tl.window is None:
        return []
    usable = [r for r in facts.monthly_history if r.month in tl.window.months]
    return sorted(usable, key=lambda r: r.month)


def best_month(
    facts: Facts, tl: time_model.Timeline, rules: list[Rule], ctx: Context
) -> tuple[time_model.BestMonth | None, dict[str, tuple[Tri, Facts, str]]]:
    """The strongest month, and each compliance rule's answer over the window.

    A rule is met when it is met in any one window month (DHS FAQ 11: "at least one month since
    your last renewal"). It is unknown when no month meets it and some month cannot be decided.
    The predicates are the same ones the single-month path uses: nothing about a rule changes.
    Returns (None, {}) when there is no usable history, so the caller keeps today's behaviour.
    """
    recs = window_records(facts, tl)
    compliance = [r for r in rules if r.kind == Kind.compliance]
    if not recs or tl.window is None:
        # Nothing in the window. Still name the best edge month, so the screen can say "ask DHS".
        edge = [
            r
            for r in (facts.monthly_history or [])
            if tl.window is not None and r.month in tl.window.edge_months
        ]
        return (_pick(facts, edge, compliance, ctx, in_window=False), {})

    per_rule: dict[str, tuple[Tri, Facts, str]] = {}
    scored = [(month_facts(facts, r), r.month) for r in recs]

    def hours(item: tuple[Facts, str]) -> float:
        return hours_total(item[0])[0]

    for rule in compliance:
        results = [(rule.predicate(mf, ctx), (mf, month)) for mf, month in scored]
        met_in = [item for met, item in results if met is True]
        unknown = [item for met, item in results if met is None]
        if met_in:
            per_rule[rule.rule_id] = (True, *max(met_in, key=hours))
        elif unknown:
            per_rule[rule.rule_id] = (None, *unknown[-1])
        else:
            per_rule[rule.rule_id] = (False, *max(scored, key=hours))
    return _pick(facts, recs, compliance, ctx, in_window=True), per_rule


def _pick(
    facts: Facts, recs: list[MonthRecord], compliance: list[Rule], ctx: Context, *, in_window: bool
) -> time_model.BestMonth | None:
    """Best record: a qualifying month first, then the most hours, then the latest month."""
    best = None
    for rec in recs:
        mf = month_facts(facts, rec)
        via = [r.rule_id for r in compliance if r.predicate(mf, ctx) is True]
        total = hours_total(mf)[0]
        key = (bool(via), total, rec.month)
        if best is None or key > best[0]:
            income = medicaid._household_income(mf)
            best = (
                key,
                time_model.BestMonth(
                    month=rec.month,
                    total_hours=round(total, 2),
                    household_income=income,
                    qualifies=bool(via),
                    in_window=in_window,
                    via=via,
                ),
            )
    return best[1] if best else None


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


def evaluate_program(
    facts: Facts, program: Program, ctx: Context, today: date | None = None
) -> ProgramResult:
    tl = timeline(facts, program, today or date.today())
    results = [(rule, rule.predicate(facts, ctx)) for rule in RULES[program]]
    # Medicaid with a monthly history and a window: each way of complying is judged on the
    # person's best month in the window. Exemptions and everything else are untouched.
    per_month: dict[str, tuple[Tri, Facts, str]] = {}
    if program == Program.medicaid:
        tl.best_month, per_month = best_month(facts, tl, RULES[program], ctx)
        results = [(r, per_month[r.rule_id][0] if r.rule_id in per_month else m) for r, m in results]
    status, gate_only = _status(results)

    missing: list[str] = []
    if status == Status.needs_info:
        for rule, met in results:
            if rule.kind not in _DECIDING:
                continue
            if met is None and (rule.kind == Kind.gate or not gate_only):
                # Unknown because a month in the history is incomplete: ask for the history.
                names = ["monthly_history"] if rule.rule_id in per_month else rule.missing(facts)
                missing += [f for f in names if f not in missing]

    def text(rule: Rule, met: Tri) -> str:
        if rule.rule_id not in per_month:
            return rule.explain(facts, met)
        _, mf, month = per_month[rule.rule_id]
        return BEST_MONTH_PREFIX.format(month=_month_name(month)) + rule.explain(mf, met)

    hits = [
        RuleHit(
            rule_id=rule.rule_id,
            title=rule.title,
            met=met,
            explanation=text(rule, met),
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
        timeline=tl,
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


def evaluate(facts: Facts, today: date | None = None) -> EvaluateResponse:
    """`today` is the reference date for the time model. Tests pass it; the API uses the clock.

    It never changes a status: statuses depend on the facts and on dates the person gave.
    """
    today = today or date.today()
    by_program: dict[Program, ProgramResult] = {}
    ctx = Context()
    for program in _ORDER:
        if program in facts.programs:
            by_program[program] = evaluate_program(facts, program, ctx, today)
            if program == Program.snap:
                ctx = Context(snap_status=by_program[program].status)
        elif program == Program.snap and facts.receives_snap is True:
            # The person gets SNAP but only asked about Medicaid. MA-EX-SNAP still needs to
            # know whether they are exempt from the SNAP work rule; the SNAP result is not shown.
            ctx = Context(snap_status=evaluate_program(facts, program, ctx, today).status)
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
