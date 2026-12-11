"""Runtime settings read from environment variables. This docstring is the reference for them.

  LCRI_MAX_UPLOAD_MB          upload size limit in MB. Default 2 (about 20,000 lines).
  LCRI_AS_OF                  default as_of date YYYY-MM-DD when a request has none. Default is today.
  LCRI_SAMPLE_MIN / _MAX      allowed n for GET /api/lcri/sample. Defaults 10 and 2000.
  LCRI_MODEL_PATH             trained model file. Default data/risk_model.joblib. If set and missing, risk
                              endpoints answer 503 instead of training a replacement in memory.
  LCRI_MODEL_CONFIG           alternate model/config.json. Changing values changes the metrics.
  LCRI_RULES_PATH             alternate engine/rules.json. A malformed file stops the app at start.
  LCRI_CACHE_DIR              folder for cached public data downloads. Default data/cache (never committed).
  LCRI_CACHE_TTL_HOURS        cache lifetime for downloads. Default 24.
  LCRI_HTTP_TIMEOUT_SECONDS   timeout for each public data request. Default 60.
  LCRI_LIVE=1                 enables the optional live network test. Off by default.

Read at call time (not import time) so tests and operators can change them without a reload.
"""
from __future__ import annotations

import os
from datetime import date
from pathlib import Path

PKG_DIR = Path(__file__).resolve().parent


def _int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw == "":
        return default
    try:
        return int(raw)
    except ValueError:
        raise RuntimeError(f"Environment variable {name} must be an integer, got {raw!r}.") from None


def cache_dir() -> Path:
    return Path(os.environ.get("LCRI_CACHE_DIR") or PKG_DIR / "data" / "cache")


def cache_ttl_seconds() -> int:
    return _int("LCRI_CACHE_TTL_HOURS", 24) * 3600


def http_timeout_seconds() -> int:
    return _int("LCRI_HTTP_TIMEOUT_SECONDS", 60)


def max_upload_bytes() -> int:
    return _int("LCRI_MAX_UPLOAD_MB", 2) * 1024 * 1024


def sample_limits() -> tuple[int, int]:
    """(minimum, maximum) lines for GET /api/lcri/sample."""
    return _int("LCRI_SAMPLE_MIN", 10), _int("LCRI_SAMPLE_MAX", 2000)


def default_as_of() -> date:
    """as_of used when a request has none. LCRI_AS_OF (YYYY-MM-DD) overrides today's date."""
    raw = os.environ.get("LCRI_AS_OF")
    if not raw:
        return date.today()
    try:
        return date.fromisoformat(raw)
    except ValueError:
        raise RuntimeError(f"LCRI_AS_OF must be a date like 2026-12-11, got {raw!r}.") from None


def model_path() -> Path:
    return Path(os.environ.get("LCRI_MODEL_PATH") or PKG_DIR / "data" / "risk_model.joblib")
