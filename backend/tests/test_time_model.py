"""The time model (issue #85): which months count, hold harmless, the next real date.

Sources for every expected value are quoted in app/policy_packs/PA.json (`date_rules`) and in
app/rules/time_model.py. The reference "today" is always passed in.
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient

from app import policy_pack
from app.ai.interview import demo_plan, parse_month, time_questions
from app.demo.personas import ALL_PERSONAS
from app.main import app
from app.policy_pack import MAX_QUOTE_WORDS, DateRule
from app.rules import time_model as tm
from app.rules.engine import evaluate
from app.schemas import Facts, Lang, MonthRecord, PacketRequest, Program, Status
from app.services.rollup import RollupRequest, rollup
from app.services.script import build_script
from evals.scenarios import BASE

client = TestClient(app)
TODAY = policy_pack.active_pack().as_of  # 2026-12-12
BOTH = [Program.medicaid, Program.snap]


# ---------- months ----------


def test_month_arithmetic_and_leap_years():
    assert tm.shift("2027-01", -1) == "2026-12"
    assert tm.shift("2026-12", 1) == "2027-01"
    assert tm.shift("2027-09", -6) == "2027-03"
    assert tm.shift("2027-03", 12) == "2028-03"
    assert tm.last_day("2027-02") == date(2027, 2, 28)
    assert tm.last_day("2028-02") == date(2028, 2, 29)  # leap year
    assert tm.last_day("2100-02") == date(2100, 2, 28)  # century, not a leap year
    assert tm.first_day("2028-02") == date(2028, 2, 1)
    assert tm.span("2026-11", "2027-02") == ["2026-11", "2026-12", "2027-01", "2027-02"]
    assert tm.span("2027-02", "2027-01") == []
    assert tm.month_of(date(2028, 2, 29)) == "2028-02"
    for bad in ("2027-13", "2027-00", "202703", "27-03"):
        with pytest.raises(ValueError):
            tm.first_day(bad)


# ---------- which months count ----------


def test_renewal_window_is_the_five_full_months_before_the_renewal_month():
    w = tm.renewal_window(date(2027, 9, 30))
    assert w.months == ["2027-04", "2027-05", "2027-06", "2027-07", "2027-08"]
    assert w.edge_months == ["2027-03", "2027-09"]  # DHS has not said: never counted
    assert (w.start, w.end) == (date(2027, 4, 1), date(2027, 8, 31))
    assert w.months_needed == 1
    assert "at least one month since your last renewal" in w.source.quote
    assert "one of the six months since last renewal" in w.lookback_source.quote
    # The day of the month does not matter, and a month string means the same.
    assert tm.renewal_window(date(2027, 9, 1)).months == w.months
    assert tm.renewal_window("2027-09").months == w.months


def test_renewal_window_ends_on_february_29_in_a_leap_year():
    w = tm.renewal_window(date(2028, 3, 15))
    assert w.months[-1] == "2028-02" and w.end == date(2028, 2, 29)
    assert tm.renewal_window(date(2027, 3, 15)).end == date(2027, 2, 28)


def test_renewal_window_crosses_the_year_and_counts_months_before_2027():
    w = tm.renewal_window(date(2027, 3, 31))
    assert w.months == ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02"]


def test_last_renewal_shortens_the_window():
    # Renewed in June: only months after June and before September.
    w = tm.renewal_window("2027-09", "2027-06")
    assert w.months == ["2027-07", "2027-08"] and w.edge_months == ["2027-06", "2027-09"]
    # Exactly six months before: the same as not knowing.
    assert tm.renewal_window("2027-09", "2027-03").months == tm.renewal_window("2027-09").months
    # A year before: the six-month look-back still caps it.
    assert tm.renewal_window("2027-09", "2026-09").months == tm.renewal_window("2027-09").months
    # Renewed last month: no month counts for certain.
    w = tm.renewal_window("2027-09", "2027-08")
    assert w.months == [] and w.start is None and w.end is None
    # A "last renewal" in or after the renewal month is ignored.
    assert tm.renewal_window("2027-09", "2027-09").months == tm.renewal_window("2027-09").months
    assert tm.renewal_window("2027-09", "2028-01").months == tm.renewal_window("2027-09").months


def test_renewals_before_february_2027_have_no_window():
    assert tm.renewal_window(date(2027, 1, 31)) is None  # last day under the old rules
    assert tm.renewal_window(date(2027, 2, 1)) is not None  # first day under the new rules
    assert tm.renewal_window("2026-12") is None


def test_applicants_show_the_month_before_they_apply():
    w = tm.application_window(date(2027, 3, 15))  # DHS: apply in March, show February
    assert w.months == ["2027-02"] and w.edge_months == [] and w.kind == "application"
    assert "the month before the month you applied" in w.source.quote
    # DHS briefing: apply in January 2027, show December 2026.
    assert tm.application_window(date(2027, 1, 1)).months == ["2026-12"]
    assert tm.application_window(date(2026, 12, 31)) is None  # not asked before January 1 2027
    assert tm.application_window(date(2028, 3, 1)).end == date(2028, 2, 29)


# ---------- hold harmless ----------


@pytest.mark.parametrize(
    ("renewal", "stage", "protected"),
    [
        (date(2027, 1, 31), "old_rules", None),
        (date(2027, 2, 1), "hold_harmless", True),
        (date(2027, 6, 30), "hold_harmless", True),  # the last protected day
        (date(2027, 7, 1), "enforced", False),  # the first enforced day
        ("2027-06", "hold_harmless", True),
        ("2027-07", "enforced", False),
        ("2027-01", "old_rules", None),
    ],
)
def test_hold_harmless_by_renewal_date(renewal, stage, protected):
    hh = tm.hold_harmless(TODAY, renewal=renewal)
    assert (hh.stage, hh.protected, hh.basis) == (stage, protected, "renewal")
    assert hh.until == date(2027, 6, 30) and hh.enforcement_starts == date(2027, 7, 1)
    assert hh.source.status == "state-discretionary"
    assert "renewal due before July 1, 2027" in hh.source.quote


@pytest.mark.parametrize(
    ("applied", "stage", "protected"),
    [
        (date(2026, 12, 31), "old_rules", None),
        (date(2027, 1, 1), "hold_harmless", True),
        (date(2027, 6, 30), "hold_harmless", True),
        (date(2027, 7, 1), "enforced", False),
    ],
)
def test_hold_harmless_by_application_date(applied, stage, protected):
    hh = tm.hold_harmless(TODAY, application=applied)
    assert (hh.stage, hh.protected, hh.basis) == (stage, protected, "application")


def test_hold_harmless_with_no_dates_and_after_it_ends():
    hh = tm.hold_harmless(TODAY)
    assert hh.protected is None and hh.basis == "none" and hh.over is False
    assert tm.hold_harmless(date(2027, 6, 30)).over is False
    assert tm.hold_harmless(date(2027, 7, 1)).over is True


def test_first_renewal_where_the_work_rule_can_end_coverage():
    # Enforced: this renewal, with the exact date the person gave.
    wr = tm.first_enforced_renewal(date(2027, 7, 1))
    assert (wr.month, wr.date, wr.is_next_renewal) == ("2027-07", date(2027, 7, 1), True)
    # Hold harmless: six months later. DHS: "next Medicaid renewal is due in March 2027, they
    # will renew again six months later in September 2027".
    wr = tm.first_enforced_renewal(date(2027, 3, 31))
    assert (wr.month, wr.date, wr.is_next_renewal) == ("2027-09", None, False)
    assert tm.first_enforced_renewal(date(2027, 6, 30)).month == "2027-12"
    assert tm.first_enforced_renewal(date(2027, 2, 1)).month == "2027-08"
    # Old rules: a year later. DHS: renew in November 2026, next due November 2027.
    assert tm.first_enforced_renewal("2026-11").month == "2027-11"
    assert tm.first_enforced_renewal(date(2027, 1, 31)).month == "2028-01"
    assert tm.first_enforced_renewal("2026-08") is None  # before the dates DHS describes


# ---------- notices ----------


def test_medicaid_notice_window_is_30_days_from_the_date_on_the_letter():
    n = tm.medicaid_notice_window(date(2026, 12, 4))
    assert n.respond_by == date(2027, 1, 3) and n.days == 30
    assert n.received_on == date(2026, 12, 9)  # 42 CFR 435.558(c)(4): 5 days after its date
    assert n.latest_by_rule == date(2027, 1, 8)  # 30 days from receipt; not shown as the deadline
    assert "30 calendar days" in n.source.quote
    # Across a leap day.
    assert tm.medicaid_notice_window(date(2028, 2, 1)).respond_by == date(2028, 3, 2)
    assert tm.medicaid_notice_window(date(2027, 2, 1)).respond_by == date(2027, 3, 3)


def test_snap_notice_and_fair_hearing():
    assert tm.snap_notice_window(date(2026, 12, 1)).respond_by == date(2026, 12, 11)
    assert tm.snap_fair_hearing_deadline(date(2026, 12, 1)) == date(2027, 3, 1)


# ---------- SNAP three-year period ----------


def test_snap_fixed_three_year_period():
    p = tm.snap_period(date(2026, 12, 31))
    assert (p.start, p.end, p.next_start) == (date(2024, 1, 1), date(2026, 12, 31), date(2027, 1, 1))
    assert p.time_limit_months == 3
    assert "January 1, 2024 through December 31, 2026" in p.source.quote
    assert "three countable months during any three-year period" in p.limit_source.quote
    p = tm.snap_period(date(2027, 1, 1))  # the next period, which the 536.3 example confirms
    assert (p.start, p.end) == (date(2027, 1, 1), date(2029, 12, 31))
    assert tm.snap_period(date(2024, 1, 1)).start == date(2024, 1, 1)
    assert tm.snap_period(date(2023, 12, 31)) is None


# ---------- the timeline ----------


def kinds(tl: tm.Timeline) -> list[str]:
    return [d.kind for d in tl.dates]


def test_timeline_with_no_dates_still_gives_the_statewide_floor():
    tl = tm.medicaid_timeline(TODAY)
    assert tl.window is None and tl.next_date is None and tl.work_rule_renewal is None
    assert kinds(tl) == ["hold_harmless_ends", "first_loss_possible"]
    assert [d.date for d in tl.dates] == [date(2027, 6, 30), date(2027, 7, 1)]
    assert all(d.source and d.source.quote and d.source.url.startswith("http") for d in tl.dates)


def test_timeline_next_date_is_the_first_one_still_ahead():
    tl = tm.medicaid_timeline(
        TODAY, renewal_date=date(2027, 3, 31), notice_date=date(2026, 12, 4)
    )
    assert (tl.next_date.kind, tl.next_date.date) == ("answer_letter_by", date(2027, 1, 3))
    assert tl.hold_harmless.protected is True
    assert tl.work_rule_renewal.month == "2027-09"
    assert "work_rule_renewal" in kinds(tl)
    assert tl.open_months == ["2026-12", "2027-01", "2027-02"]  # window months not over yet
    # Once the letter's date has passed, the renewal is next.
    later = tm.medicaid_timeline(
        date(2027, 1, 4), renewal_date=date(2027, 3, 31), notice_date=date(2026, 12, 4)
    )
    assert (later.next_date.kind, later.next_date.date) == ("renewal_due", date(2027, 3, 31))
    # On the last day itself it is still the next date.
    same_day = tm.medicaid_timeline(date(2027, 1, 3), notice_date=date(2026, 12, 4))
    assert same_day.next_date.kind == "answer_letter_by"
    assert tm.medicaid_timeline(date(2027, 4, 1), renewal_date=date(2027, 3, 31)).next_date is None


def test_timeline_month_only_renewal():
    tl = tm.medicaid_timeline(TODAY, renewal_month="2027-08")
    nxt = tl.next_date
    assert nxt.kind == "renewal_due" and nxt.month_only and nxt.date == date(2027, 8, 1)
    assert tl.hold_harmless.protected is False and tl.work_rule_renewal.date is None
    # Still "ahead" on the last day of that month.
    assert tm.medicaid_timeline(date(2027, 8, 31), renewal_month="2027-08").next_date is not None
    assert tm.medicaid_timeline(date(2027, 9, 1), renewal_month="2027-08").next_date is None
    # An exact date wins over the month.
    both = tm.medicaid_timeline(TODAY, renewal_date=date(2027, 3, 31), renewal_month="2027-08")
    assert both.next_date.date == date(2027, 3, 31)


def test_timeline_for_a_new_applicant():
    tl = tm.medicaid_timeline(date(2027, 8, 1), application_date=date(2027, 8, 10))
    assert tl.window.months == ["2027-07"] and tl.hold_harmless.protected is False
    assert tl.work_rule_renewal is None  # depends on the day benefits start: not projected


def test_snap_timeline():
    tl = tm.snap_timeline(TODAY, notice_date=date(2026, 12, 9), denial_date=date(2026, 12, 1))
    assert kinds(tl) == [
        "answer_letter_by", "snap_period_ends", "snap_new_count", "fair_hearing_by",
    ]  # fmt: skip
    assert tl.next_date.date == date(2026, 12, 19)
    assert tl.snap_period.end == date(2026, 12, 31)


# ---------- the policy pack carries every date rule with its source ----------


def test_every_date_rule_is_sourced_quoted_and_verified():
    pack = policy_pack.active_pack()
    rules = [(p, k, r) for p, pp in pack.programs.items() for k, r in pp.date_rules.items()]
    assert len(rules) >= 15
    for program, name, rule in rules:
        where = f"{program}.{name}"
        assert rule.verified, where
        assert rule.checked_on == date(2026, 12, 12), where
        assert 0 < len(rule.source_quote.split()) < MAX_QUOTE_WORDS, where
        assert rule.status in ("current", "contested", "state-discretionary"), where
        assert str(pack.sources[rule.source].url).startswith("http"), where
        assert pack.sources[rule.source].checked_on is not None, where
    assert f"{'medicaid'}.date_rules.hold_harmless_ends" in [p for p, _, _ in pack.entries()]
    assert pack.unverified_fields() == []


def test_date_rule_validity_and_quote_length():
    hh = policy_pack.active_pack().date_rule("medicaid", "hold_harmless_ends")
    assert not hh.in_force(date(2026, 12, 31))
    assert hh.in_force(date(2027, 1, 1)) and hh.in_force(date(2027, 6, 30))
    assert not hh.in_force(date(2027, 7, 1))
    base = hh.model_dump()
    with pytest.raises(ValueError):
        DateRule.model_validate({**base, "source_quote": "word " * MAX_QUOTE_WORDS})
    with pytest.raises(ValueError):
        DateRule.model_validate({**base, "valid_from": "2027-07-01", "valid_to": "2027-06-30"})


def test_engine_and_time_model_agree_on_the_pack_numbers():
    from app.rules import medicaid, snap

    assert tm.MEDICAID_NOTICE_DAYS == medicaid.NOTICE_RESPONSE_DAYS == 30
    assert tm.SNAP_NOTICE_DAYS == snap.NOTICE_RESPONSE_DAYS == 10
    assert tm.SNAP_FAIR_HEARING_DAYS == snap.SNAP_FAIR_HEARING_DAYS == 90
    pack = policy_pack.active_pack().programs["medicaid"]
    assert pack.key_dates["hold_harmless_ends"].value == pack.date_rules["hold_harmless_ends"].value
    assert pack.key_dates["enforcement_starts"].value == pack.date_rules["enforcement_starts"].value


# ---------- the engine: best month in the window ----------


def rec(month: str, hours: float | None = 0, income: float | None = 0) -> MonthRecord:
    return MonthRecord(
        month=month, work_hours=hours, volunteer_hours=0, job_training_hours=0,
        earned_income=income, household_income=income,
    )  # fmt: skip


def person(**change) -> Facts:
    data = {**BASE, "household_monthly_income": 0, "programs": ["medicaid"], **change}
    return Facts.model_validate(data)


def medicaid_result(facts: Facts, today: date = TODAY):
    return evaluate(facts, today=today).results[0]


def test_best_month_decides_and_is_named():
    history = [rec("2027-04", 20, 150), rec("2027-05", 90, 500), rec("2027-06", 85, 480)]
    res = medicaid_result(person(renewal_date=date(2027, 9, 30), monthly_history=history))
    assert res.status == Status.compliant
    best = res.timeline.best_month
    assert (best.month, best.total_hours, best.qualifies, best.in_window) == (
        "2027-05", 90, True, True,
    )  # fmt: skip
    assert best.via == ["MA-CE-HOURS"]
    hours = next(h for h in res.hits if h.rule_id == "MA-CE-HOURS")
    assert hours.met is True and "May 2027" in hours.explanation and "90 hours" in hours.explanation


def test_no_history_means_todays_single_month_behaviour():
    with_dates = person(renewal_date=date(2027, 9, 30), monthly_work_hours=90)
    without = person(monthly_work_hours=90)
    a, b = medicaid_result(with_dates), medicaid_result(without)
    assert a.status == b.status == Status.compliant
    assert [(h.rule_id, h.met, h.explanation) for h in a.hits] == [
        (h.rule_id, h.met, h.explanation) for h in b.hits
    ]
    assert a.timeline.best_month is None


def test_edge_month_is_named_but_never_counted():
    history = [rec("2027-03", 90, 700), rec("2027-04", 20, 150)]
    res = medicaid_result(person(renewal_date=date(2027, 9, 30), monthly_history=history))
    assert res.status == Status.at_risk
    assert res.timeline.best_month.month == "2027-04" and not res.timeline.best_month.qualifies
    only_edge = person(renewal_date=date(2027, 9, 30), monthly_history=[rec("2027-03", 90, 700)])
    res = medicaid_result(only_edge)
    assert res.status == Status.at_risk  # falls back to the undated 0 hours
    best = res.timeline.best_month
    assert (best.month, best.qualifies, best.in_window) == ("2027-03", True, False)


def test_unknown_month_asks_for_the_history_not_a_single_number():
    history = [rec("2027-04", 20, 150), rec("2027-05", None, None)]
    res = medicaid_result(person(renewal_date=date(2027, 9, 30), monthly_history=history))
    assert res.status == Status.needs_info and res.missing_facts == ["monthly_history"]


def test_today_never_changes_a_status():
    history = [rec("2027-05", 90, 500)]
    facts = person(renewal_date=date(2027, 9, 30), monthly_history=history)
    for today in (date(2026, 12, 12), date(2027, 6, 30), date(2027, 7, 1), date(2028, 2, 29)):
        assert medicaid_result(facts, today).status == Status.compliant
    low = person(renewal_date=date(2027, 3, 31))
    for today in (date(2026, 12, 12), date(2027, 6, 30), date(2027, 7, 1)):
        assert medicaid_result(low, today).status == Status.at_risk


def test_history_does_not_touch_exemptions_or_snap():
    history = [rec("2027-05", 90, 500)]
    base = person(programs=BOTH, receives_snap=True, renewal_date=date(2027, 9, 30))
    plain = evaluate(base, today=TODAY)
    with_history = evaluate(base.model_copy(update={"monthly_history": history}), today=TODAY)
    snap_a = next(r for r in plain.results if r.program == Program.snap)
    snap_b = next(r for r in with_history.results if r.program == Program.snap)
    assert snap_a.model_dump(exclude={"timeline"}) == snap_b.model_dump(exclude={"timeline"})
    ma_a = {h.rule_id: h.met for r in plain.results if r.program == Program.medicaid for h in r.hits}
    ma_b = {
        h.rule_id: h.met for r in with_history.results if r.program == Program.medicaid
        for h in r.hits
    }  # fmt: skip
    changed = {k for k in ma_a if ma_a[k] != ma_b[k]}
    assert changed == {"MA-CE-HOURS"}  # only a way of complying moved


def test_api_accepts_the_new_optional_fields_and_rejects_bad_months():
    body = {"facts": {"age": 30, "renewal_month": "2027-08", "last_renewal_month": "2027-02"}}
    out = client.post("/api/evaluate", json=body).json()
    tl = out["results"][0]["timeline"]
    assert tl["window"]["months"][0] == "2027-03" and tl["hold_harmless"]["protected"] is False
    bad = {"facts": {"age": 30, "renewal_month": "August"}}
    assert client.post("/api/evaluate", json=bad).status_code == 422
    bad = {"facts": {"age": 30, "monthly_history": [{"month": "2027-13"}]}}
    assert client.post("/api/evaluate", json=bad).status_code == 422
    # Old clients that send none of the new fields still work.
    assert client.post("/api/evaluate", json={"facts": {"age": 30}}).status_code == 200


# ---------- demo people ----------


@pytest.mark.parametrize("persona", ALL_PERSONAS, ids=lambda p: p.id)
def test_demo_people_have_a_real_next_date_and_are_inside_hold_harmless(persona):
    for res in evaluate(persona.facts, today=TODAY).results:
        tl = res.timeline
        if res.deadline is not None:
            assert tl.next_date is not None and tl.next_date.date == res.deadline
            assert tl.next_date.date >= TODAY
        if res.program == Program.medicaid and persona.facts.renewal_date is not None:
            assert tl.hold_harmless.protected is True  # every demo renewal is Feb to Jun 2027
            assert tl.work_rule_renewal.month >= "2027-07"
            assert tl.window.end < persona.facts.renewal_date


# ---------- the tracker ----------


def roll(entries, **more) -> dict:
    req = RollupRequest.model_validate({"entries": entries, "as_of": "2027-08-25", **more})
    return rollup(req).model_dump(mode="json")


SHIFTS = [
    {"kind": "shift", "date": "2027-04-10", "hours": 30, "pay": 240},
    {"kind": "shift", "date": "2027-05-10", "hours": 90, "pay": 500},
    {"kind": "shift", "date": "2027-06-10", "hours": 40, "pay": 300},
]


def test_tracker_names_the_best_month_and_does_not_count_low_months_as_failures():
    out = roll(SHIFTS, renewal_month="2027-09", other_household_income=0)
    assert out["summary"] == "met"
    assert out["best_month"]["month"] == "2027-05" and out["best_month"]["total_hours"] == 90
    assert out["best_month_proof"] == "paystub"
    assert out["window"]["start"] == "2027-04-01" and out["window"]["end"] == "2027-08-31"
    assert out["months_below"] == ["2027-04", "2027-06"]
    assert "months_short" not in out and "short" not in {m["status"] for m in out["months"]}
    assert out["open_months"] == ["2027-08"]
    assert out["work_rule_renewal"]["month"] == "2027-09"


def test_tracker_without_a_renewal_month_cannot_say_which_months_count():
    out = roll(SHIFTS, other_household_income=0)
    assert out["summary"] == "no_window" and out["window"] is None
    assert out["best_month"]["month"] == "2027-05"
    assert all(not m["in_window"] and not m["edge"] for m in out["months"])


def test_tracker_window_outcomes():
    low = [s for s in SHIFTS if s["hours"] < 80]
    assert roll(low, renewal_month="2027-09", other_household_income=0)["summary"] == "not_yet"
    edge = [{"kind": "shift", "date": "2027-03-10", "hours": 90, "pay": 500}, *low]
    out = roll(edge, renewal_month="2027-09", other_household_income=0)
    assert out["summary"] == "edge_only" and out["best_month"]["in_window"] is False
    assert roll(SHIFTS, renewal_month="2027-01")["summary"] == "old_rules"
    assert roll([], renewal_month="2027-09")["summary"] == "empty"
    out = roll(SHIFTS, applying_month="2027-06", other_household_income=0)
    assert out["summary"] == "met" and out["window"]["months"] == ["2027-05"]
    assert roll(SHIFTS, applying_month="2027-07", other_household_income=0)["summary"] == "not_yet"
    assert roll(SHIFTS, applying_month="2026-12")["summary"] == "before_start"


def test_tracker_ignores_months_that_have_not_started():
    future = [*SHIFTS[:1], {"kind": "shift", "date": "2027-11-10", "hours": 90, "pay": 500}]
    out = roll(future, renewal_month="2028-01", other_household_income=0)
    assert out["summary"] == "not_yet"  # as of August 25, November has not happened


def test_tracker_income_test_is_household_income():
    stub = [{"kind": "shift", "date": "2027-05-10", "hours": 30, "pay": 300}]
    # Rest of the household unknown: own pay under $580 is "cannot tell", never "below".
    unknown = roll(stub)["months"][0]
    assert unknown["status"] == "unknown" and unknown["household_income"] is None
    assert unknown["shortfall_hours"] == 50 and unknown["shortfall_income"] is None
    # Lives alone: $300 is the household income, and it is below $580.
    alone = roll(stub, other_household_income=0)["months"][0]
    assert alone["status"] == "below" and alone["shortfall_income"] == 280
    # A partner earns $400: the household has $700.
    shared = roll(stub, other_household_income=400)["months"][0]
    assert shared["status"] == "met" and shared["counts_via"] == ["income"]
    assert shared["household_income"] == 700 and shared["income"] == 300
    # Own pay of $580 or more is enough even when the rest is unknown.
    own = roll([{"kind": "shift", "date": "2027-05-10", "hours": 30, "pay": 600}])["months"][0]
    assert own["status"] == "met"


def test_tracker_route_and_hold_harmless():
    body = {"entries": SHIFTS, "renewal_month": "2027-03", "as_of": "2026-12-12"}
    out = client.post("/api/rollup", json=body).json()
    assert out["hold_harmless"]["protected"] is True and out["hold_harmless"]["until"] == "2027-06-30"
    assert out["work_rule_renewal"]["month"] == "2027-09"
    assert client.post("/api/rollup", json={**body, "renewal_month": "2027-3"}).status_code == 422


# ---------- the script says what each date is ----------


def script_text(facts: Facts, lang: Lang = Lang.en, today: date = TODAY) -> str:
    results = evaluate(facts, today=today).results
    script = build_script(PacketRequest(facts=facts, results=results, lang=lang)).scripts[0]
    return script.deadline_text


def test_script_names_each_date():
    facts = person(renewal_date=date(2027, 3, 31), notice_date=date(2026, 12, 4))
    text = script_text(facts)
    assert "Answer the DHS letter by January 3, 2027" in text and "30 days" in text
    assert "Your renewal is due March 31, 2027" in text
    assert "will not end Medicaid only for the work rule before" in text
    assert "renewal in September 2027" in text
    assert "October 2026 through February 2027" in text
    es = script_text(facts, Lang.es)
    assert "3 de enero de 2027" in es and "septiembre de 2027" in es and "30 días" in es


def test_script_for_an_enforced_renewal_and_for_no_dates():
    text = script_text(person(renewal_month="2027-08"))
    assert "due in August 2027" in text and "DHS can end Medicaid" in text
    assert "renewal in" not in text.split("DHS can end")[1]  # this renewal is the one
    text = script_text(person())
    assert "30 days from the date on the letter" in text and "July 1, 2027" in text
    exempt = script_text(person(parent_of_child_under_14=True, renewal_month="2027-08"))
    assert "need one month" not in exempt


def test_script_kind_of_next_date():
    facts = person(renewal_date=date(2027, 3, 31), notice_date=date(2026, 12, 4))
    results = evaluate(facts, today=TODAY).results
    script = build_script(PacketRequest(facts=facts, results=results)).scripts[0]
    assert (script.next_date, script.next_date_kind) == (date(2027, 1, 3), "answer_letter_by")
    assert script.deadline == date(2027, 1, 3)


# ---------- the interview asks for the renewal months only when they matter ----------


def test_renewal_month_is_asked_only_when_it_matters():
    at_risk = person()
    assert time_questions(at_risk) == ["renewal_month"]
    assert demo_plan(at_risk) == ["renewal_month"]  # after everything the engine needs
    assert time_questions(person(parent_of_child_under_14=True)) == []  # exempt
    assert time_questions(person(programs=["snap"])) == []  # Medicaid not checked
    assert time_questions(person(renewal_date=date(2027, 3, 31))) == []  # already known
    assert time_questions(person(application_date=date(2027, 8, 10))) == []  # a new applicant


def test_last_renewal_month_is_asked_only_for_an_enforced_renewal():
    assert time_questions(person(renewal_month="2027-06")) == []
    assert time_questions(person(renewal_month="2027-07")) == ["last_renewal_month"]
    assert time_questions(person(renewal_date=date(2027, 7, 1))) == ["last_renewal_month"]
    done = person(renewal_month="2027-07", last_renewal_month="2027-01")
    assert time_questions(done) == []


@pytest.mark.parametrize(
    ("text", "field", "expected"),
    [
        ("March 2027", "renewal_month", "2027-03"),
        ("marzo de 2027", "renewal_month", "2027-03"),
        ("2027-08", "renewal_month", "2027-08"),
        ("8/2027", "renewal_month", "2027-08"),
        ("in June", "renewal_month", "2027-06"),  # the next June after December 2026
        ("December", "renewal_month", "2026-12"),  # this month
        ("I may renew in June", "renewal_month", "2027-06"),
        ("June", "last_renewal_month", "2026-06"),  # the last June before December 2026
        ("december", "last_renewal_month", "2026-12"),
        ("enero", "last_renewal_month", "2026-01"),
        ("soon", "renewal_month", None),
        ("I do not know", "renewal_month", None),
    ],
)
def test_month_answers(text, field, expected):
    assert parse_month(text, field, today=TODAY) == expected
    assert parse_month("we will decide in mayor's office", field, today=TODAY) is None


def test_interview_route_asks_and_stores_the_renewal_month(monkeypatch):
    from app.config import get_settings

    monkeypatch.setenv("DEMO_MODE", "true")
    get_settings.cache_clear()
    try:
        facts = person(monthly_work_hours=90).model_dump(mode="json")
        first = client.post("/api/interview", json={"messages": [], "facts": facts}).json()
        assert first["field"] == "renewal_month" and first["done"] is False
        msgs = [
            {"role": "assistant", "content": first["reply"]},
            {"role": "user", "content": "August 2027"},
        ]
        nxt = client.post("/api/interview", json={"messages": msgs, "facts": facts}).json()
        assert nxt["facts"]["renewal_month"] == "2027-08"
        assert nxt["field"] == "last_renewal_month"  # August 2027 is an enforced renewal
        es = client.post("/api/interview", json={"messages": [], "facts": facts, "lang": "es"})
        assert "renovación de Medicaid" in es.json()["reply"]
    finally:
        get_settings.cache_clear()
