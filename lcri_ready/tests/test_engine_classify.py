import pytest

from lcri_ready.engine import classify_line
from test_engine_common import G, L, N, U, finding, line, report


@pytest.mark.parametrize(
    "util,cust,expected",
    [
        (L, N, L), (N, L, L), (L, U, L), (U, L, L), (L, G, L),
        (G, N, G), (N, G, G), (G, U, G),
        (U, N, U), (N, U, U), (U, U, U),
        (N, N, N),
    ],
)
def test_worse_of_two_sides(util, cust, expected):
    assert classify_line(line(1, util, cust)) == expected


def test_counts_and_percent_unknown():
    rep = report([line(1, L, N), line(2, G, G), line(3, N, N), line(4, N, U), line(5, U, U), line(6, N, N), line(7, N, N), line(8, N, N)])
    assert rep.counts == {"lead": 1, "grr": 1, "non_lead": 4, "unknown": 2, "total": 8}
    assert rep.percent_unknown == 25.0


def test_mixed_sides_are_never_counted_non_lead():
    rep = report([line(1, N, U)])
    assert rep.counts["non_lead"] == 0 and rep.counts["unknown"] == 1


def test_empty_inventory():
    rep = report([])
    assert rep.counts == {"lead": 0, "grr": 0, "non_lead": 0, "unknown": 0, "total": 0}
    assert rep.percent_unknown == 0.0
    assert finding(rep, "LCRI-PLAN").status.value == "needs_info"
    assert finding(rep, "LCRI-INV-UNKNOWN").status.value == "needs_info"


def test_all_unknown_inventory():
    rep = report([line(i) for i in range(10)])
    assert rep.percent_unknown == 100.0
    f = finding(rep, "LCRI-INV-UNKNOWN")
    assert f.status.value == "due" and "10 unknown" in f.action
    assert finding(rep, "LCRI-PLAN").status.value == "due"
    replace = finding(rep, "LCRI-REPLACE")
    assert replace.status.value == "met"
    assert "Unknown lines may still turn out to be lead" in replace.detail


def test_all_non_lead_inventory_has_no_plan_or_updates():
    rep = report([line(i, N, N) for i in range(5)])
    assert finding(rep, "LCRI-PLAN").status.value == "not_applicable"
    assert finding(rep, "LCRI-INV-UPDATE").status.value == "not_applicable"
    assert finding(rep, "LCRI-INV-UNKNOWN").status.value == "met"


def test_report_carries_provenance_and_disclaimer_and_never_says_safe():
    rep = report([line(1, N, N), line(2)])
    assert rep.provenance.value == "synthetic" and rep.disclaimer
    assert "safe" not in rep.model_dump_json().lower()
