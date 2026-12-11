"""Risk model (owner: model agent). Interface:

    train_and_save(path) -> metrics dict
    score(inventory: Inventory) -> list[RiskScore]     # only lines whose material is unknown
    make_synthetic_inventory(n, seed) -> Inventory      # known answer kept separately
"""
from ..schemas import Inventory, RiskScore


def score(inventory: Inventory) -> list[RiskScore]:  # pragma: no cover - stub
    raise NotImplementedError
