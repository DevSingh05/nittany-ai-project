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
    from ..extract import extract_document

    return await extract_document(file)


@router.post("/interview", response_model=InterviewResponse)
def interview(req: InterviewRequest) -> InterviewResponse:
    """Claude interview. Owner: AI issue. Implement in app/interview.py."""
    from ..interview import run_interview

    return run_interview(req)


@router.post("/packet")
def packet(req: PacketRequest) -> Response:
    """PDF packet (application/pdf). Owner: AI issue. Implement in app/packet.py."""
    from ..packet import build_packet

    return build_packet(req)


@router.get("/personas", response_model=list[Persona])
def personas() -> list[Persona]:
    """Demo personas. Owner: AI issue. Implement in app/demo/."""
    from ..demo.personas import list_personas

    return list_personas()
