from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.ai import llm
from app.api import core, coverage, policy, ring2
from app.config import get_settings
from app.rules.engine import RULES_VERSION
from app.services import insights, reminders, rollup

app = FastAPI(title="CoverageKeeper API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(core.router)
app.include_router(coverage.router)
app.include_router(ring2.router)
app.include_router(policy.router)
app.include_router(insights.router)
app.include_router(reminders.router)
app.include_router(rollup.router)


@app.get("/health")
def health() -> dict[str, str | bool]:
    s = get_settings()
    key_set = bool(s.anthropic_api_key if llm.provider() == "anthropic" else s.gemini_api_key)
    return {
        "status": "ok",
        "provider": llm.provider(),
        "key_set": key_set,
        "demo_mode": s.demo_mode,
        "rules_version": RULES_VERSION,
    }
