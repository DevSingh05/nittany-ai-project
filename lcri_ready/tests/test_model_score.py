"""Behaviour of score(): determinism, tiers, intervals, missing inputs. All on SYNTHETIC data."""

import pytest

from lcri_ready.model import make_synthetic_inventory, score
from lcri_ready.model import features as F
from lcri_ready.schemas import Inventory, Provenance, RiskTier


@pytest.fixture(scope="module")
def inv() -> Inventory:
    return make_synthetic_inventory(800, seed=3)[0]


@pytest.fixture(scope="module")
def scores(inv):
    return score(inv)


def test_synthetic_provenance_and_truth_kept_separate(inv):
    inventory, truth = make_synthetic_inventory(200, seed=1)
    assert inventory.system.provenance == Provenance.SYNTHETIC
    assert len(truth) == 200
    # unknown lines carry no material, so the answer is only in `truth`
    unknown = [ln for ln in inventory.lines if F.is_unknown(ln)]
    assert 0.2 < len(unknown) / 200 < 0.8


def test_synthetic_deterministic():
    a, ta = make_synthetic_inventory(300, seed=5)
    b, tb = make_synthetic_inventory(300, seed=5)
    assert a == b and ta == tb
    assert make_synthetic_inventory(300, seed=6)[1] != ta


def test_score_deterministic(inv, scores):
    again = score(inv)
    assert [s.model_dump() for s in again] == [s.model_dump() for s in scores]


def test_only_unknown_lines_scored(inv, scores):
    unknown_ids = {ln.line_id for ln in inv.lines if F.is_unknown(ln)}
    assert {s.line_id for s in scores} == unknown_ids


def test_sorted_by_priority(scores):
    ps = [s.p_lead for s in scores]
    assert ps == sorted(ps, reverse=True)


def test_interval_ordering(scores):
    for s in scores:
        assert 0 <= s.p_low <= s.p_lead <= s.p_high <= 1


def test_tiers_never_say_safe(scores):
    allowed = {RiskTier.TIER_1, RiskTier.TIER_2, RiskTier.TIER_3}
    for s in scores:
        assert s.tier in allowed
        assert "safe" not in s.tier.value
        assert "safe" not in s.caveat.lower().replace("verify", "")
        assert "SYNTHETIC" in s.caveat
        assert s.p_lead not in (0.0, 1.0)  # never certain either way
    assert {s.tier for s in scores} >= {RiskTier.TIER_1, RiskTier.TIER_3}


def test_tier_thresholds_follow_probability(scores):
    for s in scores:
        if s.tier == RiskTier.TIER_1:
            assert s.p_lead >= 0.5
        if s.tier == RiskTier.TIER_3:
            assert s.p_lead < 0.2


def test_budget_makes_exactly_that_many_tier_1(inv):
    s = score(inv, budget=25)
    assert sum(x.tier == RiskTier.TIER_1 for x in s) == 25
    assert all(x.tier == RiskTier.TIER_1 for x in s[:25])


def test_top_factors_present_and_signed(scores):
    with_factors = [s for s in scores if any(f.contribution for f in s.top_factors)]
    assert len(with_factors) > len(scores) * 0.5
    assert any(f.contribution < 0 for s in scores for f in s.top_factors)
    assert any(f.contribution > 0 for s in scores for f in s.top_factors)


def test_missing_inputs_widen_interval_and_say_so(inv):
    base = next(ln for ln in inv.lines if F.is_unknown(ln) and ln.install_year and ln.year_built)
    blank = base.model_copy(update={"line_id": "BLANK", "install_year": None, "year_built": None})
    s = {x.line_id: x for x in score(Inventory(system=inv.system, lines=[base, blank]))}
    full, none = s[base.line_id], s["BLANK"]
    assert (none.p_high - none.p_low) > (full.p_high - full.p_low) + 0.2
    notes = " ".join(f.note for f in none.top_factors)
    assert "did not guess" in notes and "widened" in notes
    assert none.p_lead not in (0.0, 1.0)


def test_no_unknown_lines_returns_empty(inv):
    known = [ln for ln in inv.lines if not F.is_unknown(ln)]
    assert score(Inventory(system=inv.system, lines=known)) == []
