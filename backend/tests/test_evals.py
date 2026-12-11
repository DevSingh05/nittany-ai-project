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
