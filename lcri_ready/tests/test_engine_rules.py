"""Rule table integrity, unverified-rule behaviour, validation sample sizes, school queue."""

from dataclasses import replace
from datetime import date

import pytest

from lcri_ready.engine import evaluate, validation_sample_size
from lcri_ready.engine import rules as R
from test_engine_common import L, N, U, finding, inv, line, report


def test_every_rule_has_citation_and_url():
    for r in R.RULES:
        assert r.rule_id and r.title and r.citation and r.source_url.startswith("https://")


def test_rule_ids_unique():
    ids = [r.rule_id for r in R.RULES]
    assert len(ids) == len(set(ids))


def test_pa_rule_is_unverified_and_reported_as_such():
    f = finding(report([line(1)]), "PA-CH109-LCRI")
    assert f.status.value == "unverified_rule"
    assert f.verified is False
    assert f.due_date is None


@pytest.mark.parametrize("as_of", [date(2020, 1, 1), date(2027, 11, 1), date(2099, 1, 1)])
def test_unverified_rule_never_drives_a_decision(as_of):
    f = finding(report([line(1, L, L)], as_of=as_of), "PA-CH109-LCRI")
    assert f.status.value not in {"met", "due", "overdue"}


def test_flipping_verified_off_downgrades_a_real_rule():
    unverified = tuple(replace(r, verified=False) if r.rule_id == "LCRI-REPLACE" else r for r in R.RULES)
    rep = evaluate(inv([line(1, L, L)]), date(2040, 1, 1), rules=unverified)
    f = finding(rep, "LCRI-REPLACE")
    assert f.status.value == "unverified_rule" and f.due_date is None and f.verified is False
    # The other rules are unaffected.
    assert finding(rep, "LCRI-PLAN").status.value == "overdue"


def test_rule_without_evaluator_is_unverified_not_guessed():
    mystery = R.Rule("X-NEW", "New rule", "40 CFR 0", "https://example.gov", verified=True, due_date=date(2030, 1, 1))
    rep = evaluate(inv([line(1)]), date(2031, 1, 1), rules=(mystery,))
    assert rep.findings[0].status.value == "unverified_rule"


@pytest.mark.parametrize(
    "pool,expected",
    [
        (0, 0), (1, 1), (1000, 200), (1499, 300),
        (1500, 322), (2000, 322), (2001, 341), (2150, 341), (3000, 341),
        (3001, 351), (4000, 351), (4001, 361), (6000, 361),
        (6001, 371), (10000, 371), (10001, 381), (50000, 381), (50001, 384),
    ],
)
def test_validation_sample_sizes(pool, expected):
    assert validation_sample_size(pool) == expected


def test_validation_pool_excludes_post_ban_lines():
    lines = [line(1, N, N, install_year=1988), line(2, N, N, install_year=1989), line(3, N, N), line(4, L, N)]
    f = finding(report(lines), "LCRI-INV-VALIDATION")
    assert "pool 2 " in f.detail.lower() or "Validation pool 2" in f.detail


def test_validation_not_applicable_without_non_lead_lines():
    assert finding(report([line(1, L, L)]), "LCRI-INV-VALIDATION").status.value == "not_applicable"


def _schools_verified():
    """The queue logic only runs if someone verifies the rule in rules.json. Tested here with an override."""
    return tuple(replace(r, verified=True) if r.rule_id == "LCRI-SCHOOLS" else r for r in R.RULES)


def test_school_rule_is_unverified_and_makes_no_decision():
    lines = [line(1, U, U, is_school_or_childcare=True), line(3, L, N, is_school_or_childcare=True)]
    for as_of in (date(2026, 1, 1), date(2032, 11, 1), date(2040, 1, 1)):
        f = finding(report(lines, as_of=as_of), "LCRI-SCHOOLS")
        assert f.status.value == "unverified_rule" and f.verified is False and f.due_date is None


def test_school_finding_states_duty_window_and_unconfirmed_schedule():
    f = finding(report([line(1)]), "LCRI-SCHOOLS")
    text = (f.detail + " " + f.action).lower()
    assert "five years" in text and "not confirmed" in text and "pa dep" in text
    assert "20 percent" not in text and "per year" not in text and "at least" not in text


def test_school_queue_logic_when_verified_has_no_per_year_claim():
    lines = [line(1, U, U, is_school_or_childcare=True), line(2, N, N), line(3, L, N, is_school_or_childcare=True)]
    rep = evaluate(inv(lines), date(2032, 11, 1), rules=_schools_verified())
    f = finding(rep, "LCRI-SCHOOLS")
    assert f.status.value == "due" and "1, 3" in f.detail and f.due_date == date(2032, 11, 1)
    assert "per year" not in (f.detail + f.action) and "percent" not in (f.detail + f.action)
    late = finding(evaluate(inv(lines), date(2032, 11, 2), rules=_schools_verified()), "LCRI-SCHOOLS")
    assert late.status.value == "overdue"


def test_no_flagged_schools_needs_info_when_verified():
    rep = evaluate(inv([line(1)]), date(2030, 1, 1), rules=_schools_verified())
    assert finding(rep, "LCRI-SCHOOLS").status.value == "needs_info"


def test_school_queue_omitted_when_rule_unverified():
    unverified = tuple(replace(r, verified=False) if r.rule_id == "LCRI-SCHOOLS" else r for r in R.RULES)
    rep = evaluate(inv([line(1, U, U, is_school_or_childcare=True)]), date(2027, 1, 1), rules=unverified)
    f = finding(rep, "LCRI-SCHOOLS")
    assert f.status.value == "unverified_rule" and "queue" not in f.detail
