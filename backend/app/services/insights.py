"""Read-only insights from public data (issue #32).

Serves the PA college student SNAP gap estimate and model built by
`ml/student_snap_gap/run.py` from ACS 2023 PUMS. The numbers are precomputed and
committed as small files in `app/data/`; nothing here touches personal data or a model
at request time. For outreach planning by region and group, never for scoring people.
"""

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SUMMARY = DATA_DIR / "student_snap_gap.json"
GEOJSON = DATA_DIR / "student_snap_gap.geojson"

router = APIRouter(prefix="/api/insights", tags=["insights"])


@lru_cache
def load_summary() -> dict[str, Any]:
    return json.loads(SUMMARY.read_text())


@lru_cache
def load_geojson_bytes() -> bytes:
    return GEOJSON.read_bytes()


@router.get("")
def insights() -> dict[str, Any]:
    """Headline, MOE, model metrics and coefficients, region and per-PUMA estimates."""
    try:
        return load_summary()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail="insights data not built") from e


@router.get("/geo")
def insights_geo() -> Response:
    """Simplified PA PUMA polygons (GeoJSON) carrying the per-PUMA estimate and MOE."""
    try:
        body = load_geojson_bytes()
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail="insights geodata not built") from e
    return Response(content=body, media_type="application/geo+json")
