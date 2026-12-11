"""GET /api/policy-pack: which state pack the rules run on, how fresh, and what is verified."""

from fastapi import APIRouter

from .. import policy_pack

router = APIRouter(prefix="/api", tags=["policy"])


@router.get("/policy-pack", response_model=policy_pack.PackMetadata)
def get_policy_pack() -> policy_pack.PackMetadata:
    """Metadata only (state, as_of, verified flags, sources). Reads no user data."""
    return policy_pack.metadata(policy_pack.active_pack())
