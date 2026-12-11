"""Next-step drafts: appeal request, clinician letter, proof bundle (app/ring2.py)."""

from fastapi import APIRouter
from fastapi.responses import Response

from app.services import ring2

router = APIRouter(prefix="/api", tags=["next-steps"])


@router.post("/appeal")
def appeal(req: ring2.Ring2Request) -> Response:
    """PDF draft of a fair hearing request."""
    return ring2.appeal_pdf(req)


@router.post("/appeal/preview", response_model=ring2.DraftPreview)
def appeal_preview(req: ring2.Ring2Request) -> ring2.DraftPreview:
    return ring2.appeal_preview(req)


@router.post("/clinician-letter")
def clinician_letter(req: ring2.Ring2Request) -> Response:
    """PDF draft of a letter asking a clinician to describe the person's condition."""
    return ring2.clinician_pdf(req)


@router.post("/clinician-letter/preview", response_model=ring2.DraftPreview)
def clinician_letter_preview(req: ring2.Ring2Request) -> ring2.DraftPreview:
    return ring2.clinician_preview(req)


@router.post("/bundle")
def bundle(req: ring2.BundleRequest) -> Response:
    """PDF proof bundle with the chosen sections and an optional privacy option."""
    return ring2.bundle_pdf(req)


@router.post("/bundle/preview", response_model=ring2.DraftPreview)
def bundle_preview(req: ring2.BundleRequest) -> ring2.DraftPreview:
    return ring2.bundle_preview(req)
