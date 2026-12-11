"""Adapter layer: call the real engine/model; ONLY on NotImplementedError (or the function not existing
yet) fall back to clearly labelled DEMO STUB data. Each adapter returns (result, is_stub).

The stubs below are not the engine and not the model. They exist so the UI can be built and tested before
those land. They make no compliance decision (every stub finding is `unverified_rule`) and their ranking is a
plain age heuristic. When the real implementations stop raising, these are never called.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

from ..schemas import (
    ComplianceReport, Factor, Finding, FindingStatus, Inventory, Material, Provenance,
    RiskScore, RiskTier, ServiceLine, WaterSystem,
)


def _real_sample(n: int, seed: int) -> Inventory | None:
    try:
        from ..model import make_synthetic_inventory  # type: ignore[attr-defined]
    except ImportError:
        return None
    try:
        out = make_synthetic_inventory(n, seed)
    except NotImplementedError:
        return None
    if isinstance(out, tuple):  # (inventory, known_answer) is allowed; the answer is never exposed
        out = out[0]
    return out


def _stub_sample(n: int, seed: int) -> Inventory:
    rng = random.Random(seed)
    lines = []
    for i in range(n):
        yr = rng.randint(1900, 2015)
        u = rng.choices(list(Material), weights=[0.1, 0.05, 0.35, 0.5])[0]
        lines.append(ServiceLine(
            line_id=f"STUB-{i + 1:04d}", address=f"{rng.randint(1, 400)} Demo St",
            utility_side=u, customer_side=Material.UNKNOWN if u == Material.UNKNOWN else u,
            year_built=yr, verified=rng.random() < 0.1, is_school_or_childcare=rng.random() < 0.02,
            source="demo stub generator"))
    return Inventory(
        system=WaterSystem(pws_id="PA0000000", name="Demo Borough Water (synthetic)", county="Demo County",
                           population_served=1200, provenance=Provenance.SYNTHETIC),
        lines=lines)


def get_sample(n: int = 200, seed: int = 7) -> tuple[Inventory, bool]:
    real = _real_sample(n, seed)
    if real is not None:
        return real, False
    return _stub_sample(n, seed), True


def run_score(inv: Inventory) -> tuple[list[RiskScore], bool]:
    try:
        from ..model import score
        return score(inv), False
    except NotImplementedError:
        pass
    out = []
    for ln in inv.lines:
        if ln.utility_side != Material.UNKNOWN and ln.customer_side != Material.UNKNOWN:
            continue
        age = (ln.year_built or 1970)
        p = min(0.95, max(0.02, (1990 - age) / 100 + 0.1))
        tier = RiskTier.TIER_1 if p >= 0.5 else RiskTier.TIER_2 if p >= 0.25 else RiskTier.TIER_3
        out.append(RiskScore(
            line_id=ln.line_id, p_lead=round(p, 3), p_low=round(max(0, p - 0.2), 3),
            p_high=round(min(1, p + 0.2), 3), tier=tier,
            top_factors=[Factor(feature="year_built", contribution=round(p - 0.1, 2),
                                note=f"Built {age}: older homes are more likely to have lead lines (demo heuristic)")],
            caveat="DEMO STUB ranking (age only). Not the real model. Verify by physical inspection."))
    return out, True


def run_evaluate(inv: Inventory, as_of: date) -> tuple[ComplianceReport, bool]:
    try:
        from ..engine import evaluate
        return evaluate(inv, as_of), False
    except NotImplementedError:
        pass
    counts = {"lead": 0, "grr": 0, "non_lead": 0, "unknown": 0, "total": len(inv.lines)}
    for ln in inv.lines:
        sides = {ln.utility_side, ln.customer_side}
        if Material.LEAD in sides:
            counts["lead"] += 1
        elif Material.GRR in sides:
            counts["grr"] += 1
        elif Material.UNKNOWN in sides:
            counts["unknown"] += 1
        else:
            counts["non_lead"] += 1
    pct = round(100 * counts["unknown"] / counts["total"], 1) if counts["total"] else 0.0
    placeholder = [
        ("initial_inventory", "Initial service line inventory", date(2024, 10, 16)),
        ("public_inventory", "Make the inventory publicly available", date(2024, 10, 16)),
        ("replacement_plan", "Lead service line replacement plan", date(2027, 11, 1)),
    ]
    findings = [Finding(
        rule_id=rid, title=title, status=FindingStatus.UNVERIFIED_RULE, due_date=due + timedelta(0),
        detail="DEMO STUB: the compliance engine is not connected, so no decision was made. Date is a placeholder.",
        citation="(placeholder)", verified=False, action="Wait for the real engine; do not rely on this row.")
        for rid, title, due in placeholder]
    return ComplianceReport(pws_id=inv.system.pws_id, as_of=as_of, provenance=inv.system.provenance,
                            counts=counts, percent_unknown=pct, findings=findings), True
