"""CoverageKeeper endpoints. Each route is a thin call into its module."""

from typing import Annotated

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import Response

from app.ai.extract import extract_document
from app.ai.interview import run_interview
from app.demo.personas import list_personas
from app.rules.engine import evaluate as evaluate_facts
from app.schemas import (
    EvaluateRequest,
    EvaluateResponse,
    ExtractedDocument,
    InterviewRequest,
    InterviewResponse,
    PacketRequest,
    Persona,
)
from app.services.packet import build_packet
from app.services.script import ScriptResponse, build_script

router = APIRouter(prefix="/api", tags=["coverage"])


@router.post("/evaluate", response_model=EvaluateResponse)
def evaluate(req: EvaluateRequest) -> EvaluateResponse:
    """Deterministic rules engine (app/rules/). No LLM."""
    return evaluate_facts(req.facts)


@router.post("/documents/extract", response_model=ExtractedDocument)
async def extract(file: Annotated[UploadFile, File()]) -> ExtractedDocument:
    """Claude vision extraction (app/extract.py)."""
    return await extract_document(file)


@router.post("/interview", response_model=InterviewResponse)
def interview(req: InterviewRequest) -> InterviewResponse:
    """Claude interviewer (app/interview.py). Never decides eligibility."""
    return run_interview(req)


@router.post("/packet")
def packet(req: PacketRequest) -> Response:
    """PDF proof packet (app/packet.py)."""
    return build_packet(req)


@router.post("/script", response_model=ScriptResponse)
def script(req: PacketRequest) -> ScriptResponse:
    """"What to tell DHS" script (app/script.py). Templates only. No LLM."""
    return build_script(req)


@router.get("/personas", response_model=list[Persona])
def personas() -> list[Persona]:
    """Demo personas (app/demo/personas.py)."""
    return list_personas()
