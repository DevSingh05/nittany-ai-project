"""The labeled policy scenarios in evals/ must all pass, and every rule must be exercised."""

import pytest

from evals.run_rules import report, run_case
from evals.scenarios import CASES


@pytest.mark.parametrize("case", CASES, ids=[c.id for c in CASES])
def test_scenario(case):
    got, _ = run_case(case)
    assert got == case.expected.value, case.why


def test_every_rule_fires():
    text, _, wrong = report()
    assert wrong == 0
    assert "never met" not in text


def test_scenarios_have_no_false_ok():
    from evals.run_rules import false_ok

    assert false_ok() == 0


def test_handbook_examples():
    """DHS's own worked examples. One known disagreement, and it is the only false OK."""
    from evals.run_handbook import KNOWN_DISAGREEMENTS, false_ok, run

    rows = run()
    assert len(rows) == 17
    assert {r["id"] for r in rows if not r["ok"]} == KNOWN_DISAGREEMENTS
    assert false_ok(rows) == len(KNOWN_DISAGREEMENTS) == 1
    for r in rows:
        assert r["source"] and r["url"].startswith("http") and r["example"] and r["dhs_outcome"]
