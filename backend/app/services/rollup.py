"""Hours and income roll-up: POST /api/rollup.

The person lists shifts, seasonal pay, school credit hours, volunteer hours and job training hours.
We add them up month by month and run each month through the same Medicaid rules the rest of the
app uses (MA-CE-HOURS and MA-CE-INCOME in rules/medicaid.py), so the browser and the backend agree.

Built around the renewal window (issue #85, app/rules/time_model.py). A renewing enrollee needs
one qualifying month in the window, not 80 hours every month (DHS FAQ 11: "at least one month
since your last renewal"). So the answer is the person's best month and which months count. A
month under the line is just a month under the line: it is not a failure.

The income test is household income (42 CFR 435.552(f)(2)). The log holds the person's own pay,
so the request carries the rest of the household's monthly income. When that is unknown, own pay
of $580 or more still counts, and own pay under $580 is "cannot tell", never "below".

This only counts what the person typed. It never says whether coverage will be kept or lost.
Nothing is stored or logged.
"""

import calendar
from datetime import date as Date
from enum import StrEnum
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.rules import medicaid, time_model
from app.rules.base import WORK_HOURS_PER_MONTH, Context, Kind, Tri
from app.rules.engine import RULES_VERSION, _status
from app.schemas import MONTH_PATTERN, Facts, RuleHit, Status

router = APIRouter(prefix="/api", tags=["rollup"])

# School credit hours that count toward the 80 hours: credit hours x 3 x 4.33 (see NOTES in
# rules/medicaid.py, 42 CFR 435.552 less-than-half-time school). Facts has no credit-hour field, so
# the roll-up turns credit hours into hours here, before the engine sees them.
SCHOOL_HOURS_PER_CREDIT = 3
WEEKS_PER_MONTH = 4.33

MAX_MONTHS = 36
MAX_SEASONAL_MONTHS = 12  # a seasonal period averages over at most a year
MAX_ENTRIES = 500

NOTE = (
    "This adds up what you entered. It does not decide your coverage. DHS makes the decision. "
    "Either the hours or the income is enough for a month. You do not need both."
)


class ActivityKind(StrEnum):
    shift = "shift"  # one shift or one day of work: date, hours, pay
    seasonal = "seasonal"  # totals for a period, spread evenly across its months
    school = "school"  # credit hours a month for a range of months
    volunteer = "volunteer"  # a date, or hours a month for a range of months
    training = "training"  # job training, same as volunteer


class RollupEntry(BaseModel):
    kind: ActivityKind
    # One day. Used by shift, volunteer and training.
    date: Date | None = None
    # A range of months "YYYY-MM". Used by seasonal and school, and by monthly volunteer/training.
    start_month: str | None = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    end_month: str | None = Field(default=None, pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    # None means the person does not know. Never treated as zero.
    hours: float | None = Field(default=None, ge=0, le=100_000)
    pay: float | None = Field(default=None, ge=0, le=10_000_000)
    credit_hours: float | None = Field(default=None, ge=0, le=100)  # school only

    @model_validator(mode="after")
    def _check(self) -> "RollupEntry":
        if self.kind in (ActivityKind.seasonal, ActivityKind.school):
            if self.start_month is None:
                raise ValueError(f"{self.kind.value} needs start_month")
        elif self.date is None and self.start_month is None:
            raise ValueError(f"{self.kind.value} needs a date or start_month")
        if self.date is not None and self.start_month is not None:
            raise ValueError("give a date or a month range, not both")
        if self.start_month and self.end_month and self.end_month < self.start_month:
            raise ValueError("end_month is before start_month")
        return self


class RollupRequest(BaseModel):
    entries: list[RollupEntry] = Field(max_length=MAX_ENTRIES)
    # "Today", so a month still in progress is not called below the line. Defaults to the clock.
    as_of: Date | None = None
    # The time model's inputs. All optional: without them we cannot say which months count.
    renewal_month: str | None = Field(default=None, pattern=MONTH_PATTERN)  # next renewal due
    last_renewal_month: str | None = Field(default=None, pattern=MONTH_PATTERN)
    applying_month: str | None = Field(default=None, pattern=MONTH_PATTERN)  # new applicants
    # Monthly income, before taxes, of the other people in the household. None = unknown.
    other_household_income: float | None = Field(default=None, ge=0, le=10_000_000)


class MonthRow(BaseModel):
    month: str  # "YYYY-MM"
    work_hours: float
    school_hours: float
    volunteer_hours: float
    training_hours: float
    total_hours: float
    income: float  # the person's own pay
    household_income: float | None  # own pay plus the rest of the household. None = unknown.
    in_window: bool  # one of the months that count for the renewal or application
    edge: bool  # DHS has not said whether this month counts
    hours_complete: bool  # false when some hours or school credits were left blank
    income_complete: bool  # false when some pay was left blank
    no_entries: bool
    partial: bool  # the month is not over yet (as_of falls inside it)
    # met: hours or income reaches the rule. below: neither does. unknown: cannot tell yet.
    # in_progress: the month is not over and neither is reached yet.
    # "below" is not a failure: a renewing enrollee needs one month that meets the rule.
    status: Literal["met", "below", "unknown", "in_progress"]
    counts_via: list[Literal["hours", "income"]]  # which of the two reach the rule
    shortfall_hours: float | None  # hours still needed, None when not short or not known
    shortfall_income: float | None
    hits: list[RuleHit]  # MA-CE-HOURS and MA-CE-INCOME from the rules engine, with citations


class RollupResponse(BaseModel):
    months: list[MonthRow]
    hours_threshold: float
    income_threshold: float
    months_met: list[str]
    months_below: list[str]
    months_unknown: list[str]
    months_in_progress: list[str]
    # ----- the renewal window (time model) -----
    # met: a month in the window meets the rule. not_yet: none does so far.
    # edge_only: only a month DHS may not count meets it. no_window: no renewal month given.
    # old_rules: the renewal is before February 2027, so the work rule is not checked at it.
    # before_start: applying before January 1 2027. empty: nothing entered.
    summary: Literal[
        "met", "not_yet", "edge_only", "no_window", "old_rules", "before_start", "empty"
    ]
    window: time_model.Window | None = None
    best_month: time_model.BestMonth | None = None
    best_month_proof: Literal["paystub", "letter"] | None = None  # what to save for that month
    open_months: list[str] = []  # window months not over yet
    hold_harmless: time_model.HoldHarmless | None = None
    work_rule_renewal: time_model.WorkRuleRenewal | None = None
    as_of: Date
    note: str
    rules_version: str
    decided_by: str = "rules-engine"


def _parse(m: str) -> tuple[int, int]:
    return int(m[:4]), int(m[5:7])


def _fmt(y: int, m: int) -> str:
    return f"{y:04d}-{m:02d}"


def _span(start: str, end: str) -> list[str]:
    (y, m), (ey, em) = _parse(start), _parse(end)
    out = []
    while (y, m) <= (ey, em):
        out.append(_fmt(y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _months_of(e: RollupEntry) -> list[str]:
    if e.date is not None:
        return [_fmt(e.date.year, e.date.month)]
    assert e.start_month is not None
    return _span(e.start_month, e.end_month or e.start_month)


class _Acc:
    def __init__(self) -> None:
        self.work = self.school = self.vol = self.train = self.income = 0.0
        self.hours_complete = self.income_complete = True
        self.count = 0


def _add(acc: dict[str, _Acc], e: RollupEntry, months: list[str]) -> None:
    n = len(months)
    # Seasonal totals are averaged across the period. Everything else counts in full each month.
    share = n if e.kind == ActivityKind.seasonal else 1
    for m in months:
        a = acc.setdefault(m, _Acc())
        a.count += 1
        if e.kind == ActivityKind.school:
            if e.credit_hours is None:
                a.hours_complete = False
            else:
                a.school += e.credit_hours * SCHOOL_HOURS_PER_CREDIT * WEEKS_PER_MONTH
            continue
        if e.hours is None:
            a.hours_complete = False
        else:
            hrs = e.hours / share
            if e.kind in (ActivityKind.shift, ActivityKind.seasonal):
                a.work += hrs
            elif e.kind == ActivityKind.volunteer:
                a.vol += hrs
            else:
                a.train += hrs
        if e.kind in (ActivityKind.shift, ActivityKind.seasonal):
            if e.pay is None:
                a.income_complete = False
            else:
                a.income += e.pay / share


def _month_end(m: str) -> Date:
    y, mo = _parse(m)
    return Date(y, mo, calendar.monthrange(y, mo)[1])


def _row(
    month: str,
    a: _Acc | None,
    as_of: Date,
    other_income: float | None,
    window: time_model.Window | None,
) -> MonthRow:
    rules = {r.rule_id: r for r in medicaid.RULES}
    ce_hours, ce_income = rules["MA-CE-HOURS"], rules["MA-CE-INCOME"]

    if a is None:
        # Nothing entered for this month: we know nothing about it, so it is unknown, not zero.
        facts = Facts()
        hours_complete = income_complete = False
        a = _Acc()
        no_entries = True
    else:
        facts = Facts(
            monthly_work_hours=round(a.work + a.school, 2),
            monthly_volunteer_hours=round(a.vol, 2),
            monthly_job_training_hours=round(a.train, 2),
            monthly_earned_income=round(a.income, 2),
            # The test is household income (42 CFR 435.552(f)(2)): own pay plus the rest of the
            # household. Unknown stays unknown, and the rule then never says "no" on own pay.
            household_monthly_income=None
            if other_income is None
            else round(a.income + other_income, 2),
        )
        hours_complete, income_complete = a.hours_complete, a.income_complete
        no_entries = False

    ctx = Context()
    met_hours: Tri = ce_hours.predicate(facts, ctx)
    met_income: Tri = ce_income.predicate(facts, ctx)
    # A blank means "don't know". If what we do know is below the line, the answer is unknown.
    if not hours_complete and met_hours is False:
        met_hours = None
    if not income_complete and met_income is False:
        met_income = None
    # Same rule as the engine: any one way of complying is enough.
    status, _ = _status([(ce_hours, met_hours), (ce_income, met_income)])

    partial = month == _fmt(as_of.year, as_of.month) and as_of < _month_end(month)
    row_status: Literal["met", "below", "unknown", "in_progress"]
    if status == Status.compliant:
        row_status = "met"
    elif status == Status.at_risk:
        row_status = "in_progress" if partial else "below"
    else:
        row_status = "in_progress" if partial and not no_entries else "unknown"

    counts_via: list[Literal["hours", "income"]] = []
    if met_hours is True:
        counts_via.append("hours")
    if met_income is True:
        counts_via.append("income")
    total = round(a.work + a.school + a.vol + a.train, 2)
    # What is still needed, for each test that is known to be under its line.
    not_met = status != Status.compliant
    hits = [
        RuleHit(
            rule_id=rule.rule_id,
            title=rule.title,
            met=met,
            explanation=rule.explain(facts, met),
            citation_url=rule.citation_url,
            evidence_needed=list(rule.evidence_needed),
        )
        for rule, met in ((ce_hours, met_hours), (ce_income, met_income))
        if rule.kind == Kind.compliance
    ]
    return MonthRow(
        month=month,
        work_hours=round(a.work, 2),
        school_hours=round(a.school, 2),
        volunteer_hours=round(a.vol, 2),
        training_hours=round(a.train, 2),
        total_hours=total,
        income=round(a.income, 2),
        household_income=facts.household_monthly_income,
        in_window=window is not None and month in window.months,
        edge=window is not None and month in window.edge_months,
        hours_complete=hours_complete,
        income_complete=income_complete,
        no_entries=no_entries,
        partial=partial,
        status=row_status,
        counts_via=counts_via,
        shortfall_hours=round(max(0.0, WORK_HOURS_PER_MONTH - total), 2)
        if not_met and met_hours is False
        else None,
        shortfall_income=round(
            max(0.0, medicaid.INCOME_THRESHOLD - (facts.household_monthly_income or 0.0)), 2
        )
        if not_met and met_income is False
        else None,
        hits=hits,
    )


def _best(rows: list[MonthRow], as_of: Date, *, edge: bool) -> time_model.BestMonth | None:
    """The strongest month: one that meets the rule first, then most hours, then the latest.

    Months after `as_of` are left out: they have not happened yet.
    """
    now = _fmt(as_of.year, as_of.month)
    pool = [r for r in rows if not r.no_entries and r.month <= now]
    if not pool:
        return None
    row = max(pool, key=lambda r: (r.status == "met", r.total_hours, r.month))
    ids = {"hours": "MA-CE-HOURS", "income": "MA-CE-INCOME"}
    return time_model.BestMonth(
        month=row.month,
        total_hours=row.total_hours,
        household_income=row.household_income,
        qualifies=row.status == "met",
        in_window=not edge,
        via=[ids[v] for v in row.counts_via],
    )


def rollup(req: RollupRequest, today: Date | None = None) -> RollupResponse:
    as_of = req.as_of or today or Date.today()

    # ----- which months count (time model) -----
    window = hold = work_rule = None
    stage = None
    if req.renewal_month is not None:
        stage = time_model.renewal_stage(req.renewal_month)
        window = time_model.renewal_window(req.renewal_month, req.last_renewal_month)
        hold = time_model.hold_harmless(as_of, renewal=req.renewal_month)
        work_rule = time_model.first_enforced_renewal(req.renewal_month)
    elif req.applying_month is not None:
        applying = time_model.first_day(req.applying_month)
        stage = time_model.application_stage(applying)
        window = time_model.application_window(applying)
        hold = time_model.hold_harmless(as_of, application=applying)

    acc: dict[str, _Acc] = {}
    spans: list[list[str]] = []
    for e in req.entries:
        months = _months_of(e)
        limit = MAX_SEASONAL_MONTHS if e.kind == ActivityKind.seasonal else MAX_MONTHS
        if len(months) > limit:
            raise ValueError(f"{e.kind.value} range is longer than {limit} months")
        spans.append(months)
        _add(acc, e, months)

    rows: list[MonthRow] = []
    if acc:
        first = min(m[0] for m in spans)
        last = max(m[-1] for m in spans)
        all_months = _span(first, last)
        if len(all_months) > MAX_MONTHS:
            raise ValueError(f"entries cover more than {MAX_MONTHS} months")
        rows = [_row(m, acc.get(m), as_of, req.other_household_income, window) for m in all_months]

    best = None
    summary: str
    if not rows:
        summary = "empty"
    elif stage == "old_rules":
        summary = "old_rules" if req.renewal_month is not None else "before_start"
    elif window is None:
        summary = "no_window"
        best = _best(rows, as_of, edge=False)
    else:
        best = _best([r for r in rows if r.in_window], as_of, edge=False)
        if best is not None and best.qualifies:
            summary = "met"
        else:
            on_edge = _best([r for r in rows if r.edge], as_of, edge=True)
            if on_edge is not None and on_edge.qualifies:
                best, summary = on_edge, "edge_only"
            else:
                summary = "not_yet"
    proof = None
    if best is not None:
        row = next(r for r in rows if r.month == best.month)
        proof = "paystub" if row.work_hours > 0 or row.income > 0 else "letter"

    return RollupResponse(
        months=rows,
        hours_threshold=WORK_HOURS_PER_MONTH,
        income_threshold=medicaid.INCOME_THRESHOLD,
        months_met=[r.month for r in rows if r.status == "met"],
        months_below=[r.month for r in rows if r.status == "below"],
        months_unknown=[r.month for r in rows if r.status == "unknown"],
        months_in_progress=[r.month for r in rows if r.status == "in_progress"],
        summary=summary,
        window=window,
        best_month=best,
        best_month_proof=proof,
        open_months=[m for m in window.months if time_model.last_day(m) >= as_of] if window else [],
        hold_harmless=hold,
        work_rule_renewal=work_rule,
        as_of=as_of,
        note=NOTE,
        rules_version=RULES_VERSION,
    )


@router.post("/rollup", response_model=RollupResponse)
def rollup_route(req: RollupRequest) -> RollupResponse:
    """Monthly hours and income against the Medicaid thresholds. Deterministic, no LLM."""
    try:
        return rollup(req)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
