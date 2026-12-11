"""Placeholder endpoint. Replace with the real feature once the idea is locked (see docs/ideas.md)."""

from fastapi import APIRouter
from pydantic import BaseModel

from ..config import get_settings
from ..llm import complete

router = APIRouter(prefix="/api", tags=["core"])

SYSTEM_PROMPT = "You are the AI core of a Nittany AI Challenge prototype. Be concise and specific."


class AnalyzeRequest(BaseModel):
    input: str


class AnalyzeResponse(BaseModel):
    output: str
    demo: bool = False


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(req: AnalyzeRequest) -> AnalyzeResponse:
    if get_settings().demo_mode:
        return AnalyzeResponse(output=f"[demo] You sent: {req.input}", demo=True)
    return AnalyzeResponse(output=complete(req.input, system=SYSTEM_PROMPT))
