from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.ai import llm
from app.api import coverage, limits, policy, ring2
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

app.add_exception_handler(RequestValidationError, limits.validation_error)

app.include_router(coverage.router)
app.include_router(ring2.router)
app.include_router(policy.router)
app.include_router(insights.router)
app.include_router(reminders.router)
app.include_router(rollup.router)


@app.get("/health")
def health() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "provider": llm.provider(),
        "key_set": llm.key_set(),
        "demo_mode": get_settings().demo_mode,
        "rules_version": RULES_VERSION,
        "rate_limit": limits.enabled(),
    }
