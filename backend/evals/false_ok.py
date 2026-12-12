"""The "false OK" count: the error we most want to be zero.

A false OK is a case where the engine says the person is fine (exempt or compliant) and the
reference label says they are not (at_risk) or that it cannot be known yet (needs_info). It is
counted separately from plain disagreement because it is the one that can cost someone their
coverage or food: they are told to relax when they should act.
"""

OK = ("exempt", "compliant")
NOT_OK = ("at_risk", "needs_info")


def is_false_ok(got: str, label: str) -> bool:
    return got in OK and label in NOT_OK


def count_false_ok(pairs: list[tuple[str, str]]) -> int:
    """`pairs` is (engine status, reference label) for each case."""
    return sum(is_false_ok(got, label) for got, label in pairs)
