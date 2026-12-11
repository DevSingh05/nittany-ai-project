"""Thin adapter layer over the real engine and model. There are no fallbacks and no placeholder data.

If the engine or model is missing, not implemented or fails, an AdapterError is raised and the API turns it
into a 500 or 503 with a message. Nothing is ever substituted.
"""
from __future__ import annotations

from datetime import date

from ..schemas import ComplianceReport, Inventory, RiskScore


class AdapterError(RuntimeError):
    """The engine or model could not produce a result. `status` is the HTTP status to answer with."""

    def __init__(self, message: str, status: int = 500):
        super().__init__(message)
        self.status = status


def get_sample(n: int = 200, seed: int = 7) -> Inventory:
    try:
        from ..model import make_synthetic_inventory
    except ImportError as e:
        raise AdapterError(f"The synthetic sample generator is not available: {e}", 503) from e
    try:
        out = make_synthetic_inventory(n, seed)
    except NotImplementedError as e:
        raise AdapterError("The synthetic sample generator is not implemented.", 503) from e
    except Exception as e:
        raise AdapterError(f"The synthetic sample generator failed: {type(e).__name__}: {e}") from e
    if isinstance(out, tuple):  # (inventory, known_answer). The answer is never exposed.
        out = out[0]
    return out


def run_score(inv: Inventory) -> list[RiskScore]:
    try:
        from ..model import score
    except ImportError as e:
        raise AdapterError(f"The risk model is not available: {e}", 503) from e
    try:
        from ..model import real_train
        if real_train.applies(inv):  # Norfolk public record only. Every other inventory keeps the synthetic model
            return real_train.score(inv)
        return score(inv)
    except NotImplementedError as e:
        raise AdapterError("The risk model is not implemented.", 503) from e
    except FileNotFoundError as e:
        raise AdapterError(f"The trained risk model file is missing. Train it with python -m lcri_ready.model. {e}", 503) from e
    except Exception as e:
        raise AdapterError(f"The risk model failed: {type(e).__name__}: {e}") from e


def run_evaluate(inv: Inventory, as_of: date) -> ComplianceReport:
    try:
        from ..engine import evaluate
    except ImportError as e:
        raise AdapterError(f"The compliance engine is not available: {e}", 503) from e
    try:
        return evaluate(inv, as_of)
    except NotImplementedError as e:
        raise AdapterError("The compliance engine is not implemented.", 503) from e
    except Exception as e:
        raise AdapterError(f"The compliance engine failed: {type(e).__name__}: {e}") from e


def run_whatif(line, street_rate: float | None = None, street_n: int | None = None) -> dict:
    try:
        from ..model.whatif import run_whatif as _run
    except ImportError as e:
        raise AdapterError(f"The risk model is not available: {e}", 503) from e
    try:
        return _run(line, street_rate, street_n)
    except FileNotFoundError as e:
        raise AdapterError(f"The trained risk model file is missing. Train it with python -m lcri_ready.model. {e}", 503) from e
    except Exception as e:
        raise AdapterError(f"The what-if scoring failed: {type(e).__name__}: {e}") from e
