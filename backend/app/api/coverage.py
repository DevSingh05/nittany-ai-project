"""CoverageKeeper endpoints. Each route is a thin call into its module."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.ai.extract import extract_document
from app.ai.interview import run_interview
from app.api.limits import rate_limit
from app.demo.personas import list_personas
from app.rules.engine import evaluate as evaluate_facts
from app.rules.explain import (
    ExplainRequest,
    ExplainResponse,
    WhatIfRequest,
    WhatIfResponse,
    explain,
    what_if,
)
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


@router.post("/explain", response_model=ExplainResponse)
def explain_route(req: ExplainRequest) -> ExplainResponse:
    """Decision trace for the same facts as /evaluate (app/rules/explain.py). No model calls."""
    return explain(req.facts)


@router.post("/whatif", response_model=WhatIfResponse)
def whatif_route(req: WhatIfRequest) -> WhatIfResponse:
    """Re-run the deterministic engine with changed facts. No model calls."""
    try:
        return what_if(req.facts, req.changes)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/documents/extract",
    response_model=ExtractedDocument,
    dependencies=[Depends(rate_limit("extract"))],
)
async def extract(file: Annotated[UploadFile, File()]) -> ExtractedDocument:
    """Claude vision extraction (app/extract.py)."""
    return await extract_document(file)


@router.post(
    "/interview", response_model=InterviewResponse, dependencies=[Depends(rate_limit("interview"))]
)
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
