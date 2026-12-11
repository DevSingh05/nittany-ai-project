"""Small on-disk cache with a time to live. Entries live under settings.cache_dir() (ignored by version control).

Files are named by a hash of the request URL and hold the public response body. The URL itself is not stored."""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from .. import settings


def _paths(key: str) -> tuple[Path, Path]:
    h = hashlib.sha256(key.encode()).hexdigest()[:40]
    d = settings.cache_dir()
    return d / f"{h}.body", d / f"{h}.meta.json"


def get(key: str, ttl: int | None = None) -> tuple[str, float] | None:
    """Return (body, fetched_at epoch seconds) if present and fresh, else None."""
    body_p, meta_p = _paths(key)
    ttl = settings.cache_ttl_seconds() if ttl is None else ttl
    try:
        meta = json.loads(meta_p.read_text(encoding="utf-8"))
        if time.time() - meta["fetched_at"] > ttl:
            return None
        return body_p.read_text(encoding="utf-8"), float(meta["fetched_at"])
    except (OSError, ValueError, KeyError):
        return None


def put(key: str, body: str) -> float:
    body_p, meta_p = _paths(key)
    body_p.parent.mkdir(parents=True, exist_ok=True)
    now = time.time()
    body_p.write_text(body, encoding="utf-8")
    meta_p.write_text(json.dumps({"fetched_at": now}), encoding="utf-8")  # the URL can hold typed search text, so it is not stored
    return now
