"""CoverageKeeper endpoints. Stubs: each is owned by one build issue (see the docstrings)."""

from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response

from ..schemas import (
    EvaluateRequest,
    EvaluateResponse,
    ExtractedDocument,
    InterviewRequest,
    InterviewResponse,
    PacketRequest,
    Persona,
)

router = APIRouter(prefix="/api", tags=["coverage"])


@router.post("/evaluate", response_model=EvaluateResponse)
def evaluate(req: EvaluateRequest) -> EvaluateResponse:
    """Rules engine. Owner: rules issue. Implement in app/rules/."""
    return __import__("app.rules.engine", fromlist=["evaluate"]).evaluate(req.facts)


@router.post("/documents/extract", response_model=ExtractedDocument)
async def extract(file: Annotated[UploadFile, File()]) -> ExtractedDocument:
    """Claude vision extraction. Owner: AI issue. Implement in app/extract.py."""
    raise HTTPException(501, "not implemented")


@router.post("/interview", response_model=InterviewResponse)
def interview(req: InterviewRequest) -> InterviewResponse:
    """Claude interview. Owner: AI issue. Implement in app/interview.py."""
    raise HTTPException(501, "not implemented")


@router.post("/packet")
def packet(req: PacketRequest) -> Response:
    """PDF packet (application/pdf). Owner: AI issue. Implement in app/packet.py."""
    raise HTTPException(501, "not implemented")


@router.get("/personas", response_model=list[Persona])
def personas() -> list[Persona]:
    """Demo personas. Owner: AI issue. Implement in app/demo/."""
    raise HTTPException(501, "not implemented")
