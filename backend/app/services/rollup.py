"""Hours and income roll-up: POST /api/rollup.

The person lists shifts, seasonal pay, school credit hours, volunteer hours and job training hours.
We add them up month by month and run each month through the same Medicaid rules the rest of the
app uses (MA-CE-HOURS and MA-CE-INCOME in rules/medicaid.py), so the browser and the backend agree.

This only counts what the person typed. It never says whether coverage will be kept or lost.
Nothing is stored or logged.
"""

import calendar
from datetime import date as Date
from enum import StrEnum
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from app.rules import medicaid
from app.rules.base import WORK_HOURS_PER_MONTH, Context, Kind, Tri
from app.rules.engine import RULES_VERSION, _status
from app.schemas import Facts, RuleHit, Status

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
    "This adds up what you entered. It does not decide your coverage. Either the hours or the "
    "income is enough for a month, you do not need both."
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
    # "Today", so a month still in progress is not called short. Optional.
    as_of: Date | None = None


class MonthRow(BaseModel):
    month: str  # "YYYY-MM"
    work_hours: float
    school_hours: float
    volunteer_hours: float
    training_hours: float
    total_hours: float
    income: float
    hours_complete: bool  # false when some hours or school credits were left blank
    income_complete: bool  # false when some pay was left blank
    no_entries: bool
    partial: bool  # the month is not over yet (as_of falls inside it)
    # met: hours or income reaches the rule. short: neither does. unknown: cannot tell yet.
    # in_progress: the month is not over and neither is reached yet.
    status: Literal["met", "short", "unknown", "in_progress"]
    counts_via: list[Literal["hours", "income"]]  # which of the two reach the rule
    shortfall_hours: float | None  # hours still needed, None when not short or not known
    shortfall_income: float | None
    hits: list[RuleHit]  # MA-CE-HOURS and MA-CE-INCOME from the rules engine, with citations


class RollupResponse(BaseModel):
    months: list[MonthRow]
    hours_threshold: float
    income_threshold: float
    months_met: list[str]
    months_short: list[str]
    months_unknown: list[str]
    months_in_progress: list[str]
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


def _row(month: str, a: _Acc | None, as_of: Date | None) -> MonthRow:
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
            # The log holds only the person's own pay. The real test is household income
            # (42 CFR 435.552(f)(2)), which can only be higher, so a "short" here means "your
            # own pay alone is short". TODO(#85): the tracker rebuild should ask for household
            # income and use the renewal window.
            household_monthly_income=round(a.income, 2),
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

    partial = bool(as_of and month == _fmt(as_of.year, as_of.month) and as_of < _month_end(month))
    row_status: Literal["met", "short", "unknown", "in_progress"]
    if status == Status.compliant:
        row_status = "met"
    elif status == Status.at_risk:
        row_status = "in_progress" if partial else "short"
    else:
        row_status = "in_progress" if partial and not no_entries else "unknown"

    counts_via: list[Literal["hours", "income"]] = []
    if met_hours is True:
        counts_via.append("hours")
    if met_income is True:
        counts_via.append("income")
    total = round(a.work + a.school + a.vol + a.train, 2)
    short = status == Status.at_risk  # both known and neither reaches the rule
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
        hours_complete=hours_complete,
        income_complete=income_complete,
        no_entries=no_entries,
        partial=partial,
        status=row_status,
        counts_via=counts_via,
        shortfall_hours=round(max(0.0, WORK_HOURS_PER_MONTH - total), 2) if short else None,
        shortfall_income=round(max(0.0, medicaid.INCOME_THRESHOLD - a.income), 2)
        if short
        else None,
        hits=hits,
    )


def rollup(req: RollupRequest) -> RollupResponse:
    acc: dict[str, _Acc] = {}
    spans: list[list[str]] = []
    for e in req.entries:
        months = _months_of(e)
        limit = MAX_SEASONAL_MONTHS if e.kind == ActivityKind.seasonal else MAX_MONTHS
        if len(months) > limit:
            raise ValueError(f"{e.kind.value} range is longer than {limit} months")
        spans.append(months)
        _add(acc, e, months)
    if not acc:
        return RollupResponse(
            months=[],
            hours_threshold=WORK_HOURS_PER_MONTH,
            income_threshold=medicaid.INCOME_THRESHOLD,
            months_met=[],
            months_short=[],
            months_unknown=[],
            months_in_progress=[],
            note=NOTE,
            rules_version=RULES_VERSION,
        )
    first = min(m[0] for m in spans)
    last = max(m[-1] for m in spans)
    all_months = _span(first, last)
    if len(all_months) > MAX_MONTHS:
        raise ValueError(f"entries cover more than {MAX_MONTHS} months")
    rows = [_row(m, acc.get(m), req.as_of) for m in all_months]
    return RollupResponse(
        months=rows,
        hours_threshold=WORK_HOURS_PER_MONTH,
        income_threshold=medicaid.INCOME_THRESHOLD,
        months_met=[r.month for r in rows if r.status == "met"],
        months_short=[r.month for r in rows if r.status == "short"],
        months_unknown=[r.month for r in rows if r.status == "unknown"],
        months_in_progress=[r.month for r in rows if r.status == "in_progress"],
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
