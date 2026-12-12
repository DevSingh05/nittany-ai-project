"""The time model (issue #85): which months count, how long hold-harmless lasts, what date is next.

Pure functions: dates in, dates out. No model call, no network, no clock (callers pass `today`),
nothing about a person is stored. Every number and date comes from the `date_rules` block of the
state policy pack (app/policy_packs/PA.json), where each rule carries the source it was read
from, the day it was read, a short quote and a status. Every output carries that citation.

Sources, all fetched and read on Dec 12 2026:
- PA DHS "Changes Coming to Medicaid in Pennsylvania" (December 2026 update) and its FAQ (Q6,
  Q8, Q9, Q11, Q14).
- PA DHS "H.R. 1 Community Briefing", Aug 26 2026, slides 8 and 9.
- PA DHS press release of Dec 1 2026 on the hold harmless period.
- CMS SMD# 26-006 (Nov 13 2026), "Optional Hold Harmless Period".
- 42 CFR 435.556 and 435.558 (Cornell LII).
- 7 CFR 273.24, 273.2, 273.15 (Cornell LII); 55 Pa. Code 275.3; PA SNAP Handbook 536.1, 536.3.

What the sources do not settle, and what this module does about it (see NOTES):
"""

import calendar
from datetime import date, timedelta
from typing import Literal

from pydantic import BaseModel

from app.policy_pack import DateRule, active_pack

NOTES = """\
Uncertainties and choices (time model):
- Which months are "since your last renewal". DHS FAQ 11 says "at least one month since your
  last renewal". The DHS briefing (slide 9) says "one of the six months since last renewal".
  42 CFR 435.556(a)(2)(i) says the period "between the effective date of such individual's most
  recent determination or redetermination at renewal ... and the date the individual's renewal
  is due". None says whether the month the renewal is due counts, or the month six months
  before it. So the window is the five full calendar months before the renewal month (and
  after the last renewal month, when that is later): every reading includes those. The month
  the renewal is due and the sixth month back are `edge_months`: shown as "ask DHS if this
  counts", never as a qualifying month.
- Renewals due before February 2027 are done under the old rules (briefing slide 9: "Renewal
  dates in Sept 2026-Jan 2027 ... renewed under the pre-H.R. 1 rules; they will not need to
  renew again for another year"). No window for them. The next renewal is a year later.
- Hold harmless and renewals. The DHS page protects people who "have a Medicaid renewal due
  before July 1, 2027". The DHS press release and CMS say "renewals started after" and
  "renewals initiated through and including June 30, 2027". A renewal due in July 2027 that
  DHS started in June falls between the two wordings. We only know the due date, so a renewal
  due on or after July 1 2027 is treated as enforced: the safer reading.
- Status. Hold harmless is a state choice (CMS: states "are not required to use the option for
  the entire period"), so its rules are marked state-discretionary.
- The first day a person could lose coverage. The sources give a floor for everyone (DHS "will
  not deny or disenroll ... until July 1, 2027") and say the work rule is checked at renewal
  (FAQ 14). 42 CFR 435.558(d)(2)(ii) gives only the latest day to disenroll after a failed
  30-day notice, not the first. So the model returns the July 1 2027 floor and the first
  renewal at which the rule can count against the person. It does not invent a personal
  coverage end date.
- Notice window. 42 CFR 435.558(a)(2) counts 30 calendar days from receipt, and (c)(4) treats
  a notice as received 5 days after its date. `respond_by` is 30 days from the date printed on
  the notice (the earlier, safer date). `latest_by_rule` is 35 days and is not shown as the
  deadline.
- New applicants: the month before the month of application (FAQ 11: "if you apply in March,
  you need to show you met the work requirement in February"). Applications before January 1
  2027 are not asked. The first renewal date of a new applicant depends on the day benefits
  start, which we do not know, so it is not projected.
- SNAP. Pennsylvania uses a fixed three-year period for everyone (Handbook 536.11): January 1
  2024 through December 31 2026, then a new count. The Handbook's 536.3 example ("the third
  month of the subsequent three-year period (e.g., March 31, 2027)") confirms the next period
  starts January 1 2027. Which of a person's months were "countable" is DHS's clock
  (full months only, adjusted by hand in several cases), so no personal cut-off date is
  computed. Only the period dates and the count of three are stated.
"""

__doc__ = (__doc__ or "") + NOTES

PACK = active_pack()
_SRC = PACK.sources


class Cite(BaseModel):
    """Where a date rule comes from. Copied from the policy pack."""

    rule: str  # "medicaid.renewal_lookback_months"
    citation: str
    url: str
    quote: str
    status: str  # current | contested | state-discretionary
    checked_on: date
    valid_from: date | None = None
    valid_to: date | None = None


def _rule(program: str, name: str) -> DateRule:
    return PACK.date_rule(program, name)


def cite(program: str, name: str) -> Cite:
    r = _rule(program, name)
    return Cite(
        rule=f"{program}.{name}",
        citation=r.citation or _SRC[r.source].title,
        url=str(_SRC[r.source].url),
        quote=r.source_quote,
        status=r.status,
        checked_on=r.checked_on,
        valid_from=r.valid_from,
        valid_to=r.valid_to,
    )


# ---------- the numbers, from the pack ----------

REQUIREMENT_STARTS = _rule("medicaid", "requirement_starts").as_date()  # 2027-01-01
NEW_RULES_RENEWALS_FROM = _rule("medicaid", "new_rules_renewals_from").as_date()  # 2027-02-01
HOLD_HARMLESS_ENDS = _rule("medicaid", "hold_harmless_ends").as_date()  # 2027-06-30
ENFORCEMENT_STARTS = _rule("medicaid", "enforcement_starts").as_date()  # 2027-07-01
APPLICANT_LOOKBACK_MONTHS = int(_rule("medicaid", "applicant_lookback_months").value)  # 1
RENEWAL_MONTHS_NEEDED = int(_rule("medicaid", "renewal_months_needed").value)  # 1
RENEWAL_LOOKBACK_MONTHS = int(_rule("medicaid", "renewal_lookback_months").value)  # 6
RENEWAL_CYCLE_MONTHS = int(_rule("medicaid", "renewal_cycle_months").value)  # 6
OLD_RENEWAL_CYCLE_MONTHS = 12  # "they will not need to renew again for another year" (slide 9)
MEDICAID_NOTICE_DAYS = int(_rule("medicaid", "notice_response_days").value)  # 30
MEDICAID_RECEIPT_DAYS = int(_rule("medicaid", "notice_receipt_days").value)  # 5
SNAP_NOTICE_DAYS = int(_rule("snap", "notice_response_days").value)  # 10
SNAP_FAIR_HEARING_DAYS = int(_rule("snap", "fair_hearing_days").value)  # 90
SNAP_TIME_LIMIT_MONTHS = int(_rule("snap", "time_limit_months").value)  # 3
SNAP_PERIOD_ANCHOR = _rule("snap", "fixed_period_start").as_date()  # 2024-01-01
SNAP_PERIOD_YEARS = int(_rule("snap", "fixed_period_years").value)  # 3

assert ENFORCEMENT_STARTS == HOLD_HARMLESS_ENDS + timedelta(days=1)

# ---------- months ----------

Month = str  # "YYYY-MM"


def month_of(d: date) -> Month:
    return f"{d.year:04d}-{d.month:02d}"


def _ym(m: Month) -> tuple[int, int]:
    year, mon = int(m[:4]), int(m[5:7])
    if len(m) != 7 or m[4] != "-" or not 1 <= mon <= 12:
        raise ValueError(f"not a month: {m!r}")
    return year, mon


def shift(m: Month, n: int) -> Month:
    """The month `n` months after `m` (before, when n is negative)."""
    year, mon = _ym(m)
    index = year * 12 + (mon - 1) + n
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def first_day(m: Month) -> date:
    year, mon = _ym(m)
    return date(year, mon, 1)


def last_day(m: Month) -> date:
    """Last day of the month. February 29 in a leap year."""
    year, mon = _ym(m)
    return date(year, mon, calendar.monthrange(year, mon)[1])


def span(first: Month, last: Month) -> list[Month]:
    """Every month from `first` through `last`. Empty when last is before first."""
    out, m = [], first
    while m <= last:
        out.append(m)
        m = shift(m, 1)
    return out


def _month(value: date | Month | None) -> Month | None:
    if value is None:
        return None
    if isinstance(value, date):
        return month_of(value)
    _ym(value)
    return value


# ---------- which months count ----------


class Window(BaseModel):
    """The months in which one qualifying month is enough."""

    kind: Literal["renewal", "application"]
    months: list[Month]  # oldest first. May be empty (last renewal was last month).
    edge_months: list[Month]  # DHS has not said whether these count. Never treated as counting.
    start: date | None  # first day of the first month
    end: date | None  # last day of the last month
    months_needed: int
    source: Cite  # how many months, and since when
    lookback_source: Cite | None = None  # how far back (renewals)


def renewal_window(renewal: date | Month, last_renewal: date | Month | None = None) -> Window | None:
    """Months that count for a renewal due in the month of `renewal`.

    None when the renewal is due before February 2027: those are done under the old rules.
    See NOTES for why the window is five months and what the edge months are.
    """
    due = _month(renewal)
    assert due is not None
    if due < month_of(NEW_RULES_RENEWALS_FROM):
        return None
    last = _month(last_renewal)
    if last is not None and last >= due:
        last = None  # a "last renewal" in or after the month this one is due is not usable
    oldest = shift(due, -RENEWAL_LOOKBACK_MONTHS)
    months = span(shift(oldest, 1), shift(due, -1))
    edges = [oldest, due]
    if last is not None and last >= oldest:
        months = [m for m in months if m > last]
        edges = [last, due]
    return Window(
        kind="renewal",
        months=months,
        edge_months=edges,
        start=first_day(months[0]) if months else None,
        end=last_day(months[-1]) if months else None,
        months_needed=RENEWAL_MONTHS_NEEDED,
        source=cite("medicaid", "renewal_months_needed"),
        lookback_source=cite("medicaid", "renewal_lookback_months"),
    )


def application_window(application: date) -> Window | None:
    """The month a new applicant has to show: the month before the month they apply.

    None for an application before January 1 2027, when the work rule is not asked about.
    """
    if application < REQUIREMENT_STARTS:
        return None
    months = span(
        shift(month_of(application), -APPLICANT_LOOKBACK_MONTHS), shift(month_of(application), -1)
    )
    return Window(
        kind="application",
        months=months,
        edge_months=[],
        start=first_day(months[0]),
        end=last_day(months[-1]),
        months_needed=len(months),
        source=cite("medicaid", "applicant_lookback_months"),
    )


# ---------- hold harmless, and when the work rule can first count ----------

Stage = Literal["old_rules", "hold_harmless", "enforced"]


def renewal_stage(renewal: date | Month) -> Stage:
    """What happens at a renewal due on this date (or in this month).

    old_rules: due before February 2027. The work rule is not checked at this renewal.
    hold_harmless: due February 1 through June 30 2027. DHS asks, but cannot end coverage only
    for the work rule.
    enforced: due on or after July 1 2027.
    """
    if isinstance(renewal, date):
        if renewal < NEW_RULES_RENEWALS_FROM:
            return "old_rules"
        return "hold_harmless" if renewal <= HOLD_HARMLESS_ENDS else "enforced"
    due = _month(renewal)
    assert due is not None
    if due < month_of(NEW_RULES_RENEWALS_FROM):
        return "old_rules"
    return "hold_harmless" if due <= month_of(HOLD_HARMLESS_ENDS) else "enforced"


def application_stage(application: date) -> Stage:
    if application < REQUIREMENT_STARTS:
        return "old_rules"
    return "hold_harmless" if application <= HOLD_HARMLESS_ENDS else "enforced"


class HoldHarmless(BaseModel):
    """Does the hold-harmless period cover this person's renewal or application?"""

    # True: covered. False: not covered (due or submitted on or after July 1 2027).
    # None: we have no renewal or application date, or the renewal is under the old rules.
    protected: bool | None
    stage: Stage | None
    basis: Literal["renewal", "application", "none"]
    until: date  # last day of the period: June 30 2027
    enforcement_starts: date  # July 1 2027
    over: bool  # the period has ended as of `today`
    source: Cite


def hold_harmless(
    today: date, renewal: date | Month | None = None, application: date | None = None
) -> HoldHarmless:
    stage: Stage | None = None
    basis: Literal["renewal", "application", "none"] = "none"
    if renewal is not None:
        stage, basis = renewal_stage(renewal), "renewal"
    elif application is not None:
        stage, basis = application_stage(application), "application"
    protected = None if stage in (None, "old_rules") else stage == "hold_harmless"
    return HoldHarmless(
        protected=protected,
        stage=stage,
        basis=basis,
        until=HOLD_HARMLESS_ENDS,
        enforcement_starts=ENFORCEMENT_STARTS,
        over=today > HOLD_HARMLESS_ENDS,
        source=cite("medicaid", "hold_harmless_covers"),
    )


class WorkRuleRenewal(BaseModel):
    """The first renewal at which not meeting the work rule can end coverage."""

    month: Month
    date: date | None  # the exact due date, only when the person gave it for this renewal
    is_next_renewal: bool  # False: it is the renewal after the next one
    source: Cite


def first_enforced_renewal(renewal: date | Month) -> WorkRuleRenewal | None:
    """From the next renewal, the first one that falls on or after July 1 2027.

    old_rules renewal: the next one is a year later. hold_harmless renewal: six months later.
    None for a renewal due before September 2026, which the DHS examples do not cover.
    """
    due = _month(renewal)
    assert due is not None
    stage = renewal_stage(renewal)
    if stage == "enforced":
        exact = renewal if isinstance(renewal, date) else None
        return WorkRuleRenewal(
            month=due, date=exact, is_next_renewal=True, source=cite("medicaid", "enforcement_starts")
        )
    if stage == "hold_harmless":
        nxt = shift(due, RENEWAL_CYCLE_MONTHS)
        src = cite("medicaid", "renewal_cycle_months")
    else:
        if due < "2026-09":
            return None
        nxt = shift(due, OLD_RENEWAL_CYCLE_MONTHS)
        src = cite("medicaid", "new_rules_renewals_from")
    assert renewal_stage(nxt) == "enforced"
    return WorkRuleRenewal(month=nxt, date=None, is_next_renewal=False, source=src)


# ---------- notices ----------


class NoticeWindow(BaseModel):
    notice_date: date
    respond_by: date  # the date we tell the person: counted from the date on the notice
    received_on: date | None = None  # Medicaid: treated as received 5 days after its date
    latest_by_rule: date | None = None  # Medicaid: 30 days from receipt. Not shown as the deadline.
    days: int
    source: Cite


def medicaid_notice_window(notice_date: date) -> NoticeWindow:
    received = notice_date + timedelta(days=MEDICAID_RECEIPT_DAYS)
    return NoticeWindow(
        notice_date=notice_date,
        respond_by=notice_date + timedelta(days=MEDICAID_NOTICE_DAYS),
        received_on=received,
        latest_by_rule=received + timedelta(days=MEDICAID_NOTICE_DAYS),
        days=MEDICAID_NOTICE_DAYS,
        source=cite("medicaid", "notice_response_days"),
    )


def snap_notice_window(notice_date: date) -> NoticeWindow:
    return NoticeWindow(
        notice_date=notice_date,
        respond_by=notice_date + timedelta(days=SNAP_NOTICE_DAYS),
        days=SNAP_NOTICE_DAYS,
        source=cite("snap", "notice_response_days"),
    )


def snap_fair_hearing_deadline(action_date: date) -> date:
    return action_date + timedelta(days=SNAP_FAIR_HEARING_DAYS)


# ---------- SNAP: the fixed three-year period ----------


class SnapPeriod(BaseModel):
    """Pennsylvania's fixed three-year period that contains `today`. The same for everyone."""

    start: date
    end: date
    next_start: date  # a new count of three months starts here
    time_limit_months: int
    source: Cite
    limit_source: Cite


def snap_period(today: date) -> SnapPeriod | None:
    """None before the anchor period (January 1 2024), which the Handbook does not describe."""
    if today < SNAP_PERIOD_ANCHOR:
        return None
    blocks = (today.year - SNAP_PERIOD_ANCHOR.year) // SNAP_PERIOD_YEARS
    start = date(SNAP_PERIOD_ANCHOR.year + blocks * SNAP_PERIOD_YEARS, 1, 1)
    next_start = date(start.year + SNAP_PERIOD_YEARS, 1, 1)
    return SnapPeriod(
        start=start,
        end=next_start - timedelta(days=1),
        next_start=next_start,
        time_limit_months=SNAP_TIME_LIMIT_MONTHS,
        # The Handbook names the 2024-2026 period. Later periods follow from "a fixed
        # three-year period for everyone" and the 536.3 example (see NOTES).
        source=cite("snap", "fixed_period_start" if blocks == 0 else "fixed_period_years"),
        limit_source=cite("snap", "time_limit_months"),
    )


# ---------- the timeline for one person ----------

DateKind = Literal[
    "answer_letter_by",  # last day to answer a DHS letter
    "renewal_due",  # the renewal has to be sent back by this date (or in this month)
    "hold_harmless_ends",  # last day of the hold-harmless period
    "first_loss_possible",  # nobody loses Medicaid for the work rule before this day
    "work_rule_renewal",  # first renewal at which the work rule can end coverage
    "fair_hearing_by",  # SNAP: last day to ask for a fair hearing
    "snap_period_ends",  # SNAP: last day of the current three-year period
    "snap_new_count",  # SNAP: a new count of three months starts
]


class KeyDate(BaseModel):
    kind: DateKind
    date: date
    month_only: bool = False  # only the month is known. `date` is then its first day.
    source: Cite | None = None  # None: a date the person gave us, not a rule


class BestMonth(BaseModel):
    """The strongest month in the person's monthly history. Set by the rules engine."""

    month: Month
    total_hours: float
    household_income: float | None  # None when it is not known for that month
    qualifies: bool  # a way of complying is met in this month
    in_window: bool  # False: it is an edge month, so DHS may not count it
    via: list[str]  # rule IDs met in that month


class Timeline(BaseModel):
    as_of: date
    window: Window | None = None
    hold_harmless: HoldHarmless | None = None
    work_rule_renewal: WorkRuleRenewal | None = None
    notice: NoticeWindow | None = None
    snap_period: SnapPeriod | None = None
    dates: list[KeyDate] = []
    # The first date still ahead that the person has to act by: a letter or a renewal.
    next_date: KeyDate | None = None
    best_month: BestMonth | None = None
    open_months: list[Month] = []  # window months that are not over yet as of `as_of`


_ACT_BY = ("answer_letter_by", "renewal_due", "fair_hearing_by")


def _finish(tl: Timeline) -> Timeline:
    tl.dates.sort(key=lambda d: (d.date, d.kind))
    ahead = [d for d in tl.dates if d.kind in _ACT_BY and _still_ahead(d, tl.as_of)]
    tl.next_date = ahead[0] if ahead else None
    return tl


def _still_ahead(d: KeyDate, today: date) -> bool:
    if d.month_only:
        return last_day(month_of(d.date)) >= today
    return d.date >= today


def medicaid_timeline(
    today: date,
    *,
    renewal_date: date | None = None,
    renewal_month: Month | None = None,
    last_renewal_month: Month | None = None,
    application_date: date | None = None,
    notice_date: date | None = None,
) -> Timeline:
    """Everything the time model can say about a Medicaid enrollee or applicant.

    Missing dates are fine: whatever cannot be worked out is left as None.
    `renewal_date` (exact) wins over `renewal_month`.
    """
    renewal: date | Month | None = renewal_date or renewal_month
    tl = Timeline(as_of=today)
    tl.hold_harmless = hold_harmless(today, renewal, application_date)

    if renewal is not None:
        tl.window = renewal_window(renewal, last_renewal_month)
        tl.work_rule_renewal = first_enforced_renewal(renewal)
        exact = isinstance(renewal, date)
        tl.dates.append(
            KeyDate(
                kind="renewal_due",
                date=renewal if exact else first_day(renewal),
                month_only=not exact,
                source=cite("medicaid", "renewal_months_needed"),
            )
        )
    elif application_date is not None:
        tl.window = application_window(application_date)

    if tl.window is not None:
        tl.open_months = [m for m in tl.window.months if last_day(m) >= today]

    if notice_date is not None:
        tl.notice = medicaid_notice_window(notice_date)
        tl.dates.append(
            KeyDate(kind="answer_letter_by", date=tl.notice.respond_by, source=tl.notice.source)
        )

    tl.dates.append(
        KeyDate(
            kind="hold_harmless_ends",
            date=HOLD_HARMLESS_ENDS,
            source=cite("medicaid", "hold_harmless_ends"),
        )
    )
    tl.dates.append(
        KeyDate(
            kind="first_loss_possible",
            date=ENFORCEMENT_STARTS,
            source=cite("medicaid", "enforcement_starts"),
        )
    )
    wr = tl.work_rule_renewal
    if wr is not None and not wr.is_next_renewal:
        tl.dates.append(
            KeyDate(
                kind="work_rule_renewal",
                date=first_day(wr.month),
                month_only=True,
                source=wr.source,
            )
        )
    return _finish(tl)


def snap_timeline(
    today: date,
    *,
    notice_date: date | None = None,
    denial_date: date | None = None,
    renewal_date: date | None = None,
) -> Timeline:
    """SNAP dates: the letter, the fair hearing, and the statewide three-year period."""
    tl = Timeline(as_of=today)
    if renewal_date is not None:
        tl.dates.append(KeyDate(kind="renewal_due", date=renewal_date))
    if notice_date is not None:
        tl.notice = snap_notice_window(notice_date)
        tl.dates.append(
            KeyDate(kind="answer_letter_by", date=tl.notice.respond_by, source=tl.notice.source)
        )
    if denial_date is not None:
        tl.dates.append(
            KeyDate(
                kind="fair_hearing_by",
                date=snap_fair_hearing_deadline(denial_date),
                source=cite("snap", "fair_hearing_days"),
            )
        )
    tl.snap_period = snap_period(today)
    if tl.snap_period is not None:
        tl.dates.append(
            KeyDate(kind="snap_period_ends", date=tl.snap_period.end, source=tl.snap_period.source)
        )
        tl.dates.append(
            KeyDate(
                kind="snap_new_count",
                date=tl.snap_period.next_start,
                source=cite("snap", "fixed_period_years"),
            )
        )
    return _finish(tl)
