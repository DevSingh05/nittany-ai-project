"""Shared builders for engine tests."""

from datetime import date

from lcri_ready.engine import evaluate
from lcri_ready.schemas import Finding, Inventory, Material, ServiceLine, WaterSystem

L, G, N, U = Material.LEAD, Material.GRR, Material.NON_LEAD, Material.UNKNOWN


def line(i, util=U, cust=U, **kw):
    return ServiceLine(line_id=str(i), address=f"{i} Main St", utility_side=util, customer_side=cust, **kw)


def inv(lines, pop=1200):
    return Inventory(system=WaterSystem(pws_id="PA0000001", name="Demo", population_served=pop), lines=list(lines))


def report(lines, as_of=date(2027, 1, 1), **kw):
    return evaluate(inv(lines, **kw), as_of)


def finding(rep, rule_id) -> Finding:
    return next(f for f in rep.findings if f.rule_id == rule_id)
