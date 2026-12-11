"""Cached HTTP GET. Raises SourceUnreachable on any network or HTTP failure. Never returns made-up data."""
from __future__ import annotations

import urllib.error
import urllib.request

from .. import settings
from . import cache

USER_AGENT = "lcri-ready-prototype/0.1 (public data reader)"


class SourceUnreachable(RuntimeError):
    """The upstream public source could not be reached or returned an error."""


def fetch_text(url: str, ttl: int | None = None) -> tuple[str, float, bool]:
    """Return (body, fetched_at epoch seconds, from_cache). A fresh cache entry wins over the network."""
    hit = cache.get(url, ttl)
    if hit is not None:
        return hit[0], hit[1], True
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=settings.http_timeout_seconds()) as resp:
            body = resp.read().decode("utf-8-sig")
    except (urllib.error.URLError, TimeoutError, OSError, UnicodeDecodeError) as e:
        raise SourceUnreachable(f"Could not read {url}: {e}") from e
    return body, cache.put(url, body), False
