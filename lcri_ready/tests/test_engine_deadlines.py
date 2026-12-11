"""Boundary tests: the day before, the day of, and the day after each deadline."""

from datetime import date, timedelta

import pytest

from test_engine_common import L, N, U, finding, line, report

LINES = [line(1, L, N), line(2, U, U), line(3, N, N)]


def status(rule_id, as_of, lines=LINES):
    return finding(report(lines, as_of=as_of), rule_id).status.value


@pytest.mark.parametrize(
    "rule_id,due",
    [
        ("LCRI-INV-BASELINE", date(2027, 11, 1)),
        ("LCRI-PLAN", date(2027, 11, 1)),
        ("LCRI-INV-UNKNOWN", date(2037, 12, 31)),
        ("LCRI-REPLACE", date(2037, 12, 31)),
        ("LCRI-INV-VALIDATION", date(2034, 12, 31)),
    ],
)
def test_due_inclusive_then_overdue(rule_id, due):
    assert status(rule_id, due - timedelta(days=1)) == "due"
    assert status(rule_id, due) == "due"
    assert status(rule_id, due + timedelta(days=1)) == "overdue"


def test_due_date_is_reported():
    f = finding(report(LINES), "LCRI-INV-BASELINE")
    assert f.due_date == date(2027, 11, 1)
    assert f.verified is True and f.citation and f.source_url
    assert f.action


def test_detail_counts_days():
    f = finding(report(LINES, as_of=date(2027, 10, 31)), "LCRI-INV-BASELINE")
    assert "1 days from" in f.detail
    f = finding(report(LINES, as_of=date(2027, 11, 2)), "LCRI-INV-BASELINE")
    assert "1 days before" in f.detail


def test_annual_update_picks_next_jan_30():
    due = lambda d: finding(report(LINES, as_of=d), "LCRI-INV-UPDATE").due_date
    assert due(date(2026, 12, 11)) == date(2029, 1, 30)  # before the first update
    assert due(date(2029, 1, 29)) == date(2029, 1, 30)
    assert due(date(2029, 1, 30)) == date(2029, 1, 30)  # inclusive
    assert due(date(2029, 1, 31)) == date(2030, 1, 30)  # rolls to next year
    assert status("LCRI-INV-UPDATE", date(2029, 1, 31)) == "due"


def test_replacement_rate_before_and_after_first_assessment():
    pool = 20
    lines = [line(i) for i in range(pool)]
    f = finding(report(lines, as_of=date(2030, 12, 31)), "LCRI-REPLACE-RATE")
    assert f.status.value == "due" and "2 full replacements" in f.detail
    after = finding(report(lines, as_of=date(2031, 1, 1)), "LCRI-REPLACE-RATE")
    # No replacement history is available, so the engine must not claim OVERDUE or MET.
    assert after.status.value == "needs_info"


def test_replacement_rate_rounds_up():
    f = finding(report([line(i) for i in range(11)]), "LCRI-REPLACE-RATE")
    assert "2 full replacements" in f.detail


def test_no_met_or_overdue_claim_without_data_for_rate():
    f = finding(report([line(1, N, N)]), "LCRI-REPLACE-RATE")
    assert f.status.value == "not_applicable"
