"""FastAPI app (owner: web agent). Endpoints:

    GET  /api/lcri/health
    GET  /api/lcri/sample                  -> a synthetic Inventory
    POST /api/lcri/inventory/validate      -> CSV or Inventory JSON, returns problems
    POST /api/lcri/risk                    -> Inventory -> list[RiskScore]
    POST /api/lcri/compliance              -> Inventory (+ as_of) -> ComplianceReport
"""
from fastapi import FastAPI

app = FastAPI(title="LCRI-Ready")


@app.get("/api/lcri/health")
def health() -> dict:
    return {"ok": True}
