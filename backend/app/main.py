from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .routers import core

app = FastAPI(title="Nittany AI Project API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(core.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
