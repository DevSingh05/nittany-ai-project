"""Request limits for the public API: a rate limit and readable validation errors (issue #87).

**Rate limit.** A sliding one-minute window per client address, on the two routes that can call a
model: /api/documents/extract and /api/interview. It is off in demo mode (no model is called, and
the demo must not lock out a shared kiosk) and on when a live model key is set. RATE_LIMIT=on or
off overrides that.

**What it does not do.** The counters live in this process. On Vercel each serverless instance has
its own memory and instances come and go, so a caller who lands on several instances gets several
allowances. Treat this as a floor that stops a simple loop. A real deployment with a live key also
needs a rate-limit rule in Vercel's firewall (or another shared store) in front of these routes.

The client address is the first entry of X-Forwarded-For, which Vercel sets. Behind a proxy that
passes a caller's own X-Forwarded-For through, a caller could pick their own address.
"""

import threading
import time
from collections import deque
from collections.abc import Callable

from fastapi import HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.ai import llm
from app.config import get_settings

WINDOW_SECONDS = 60.0
MAX_CLIENTS = 10_000  # addresses remembered at once, so the table cannot grow without bound


class SlidingWindow:
    """Allows `limit` calls per key in any `window` seconds. Thread-safe, in memory."""

    def __init__(self, window: float = WINDOW_SECONDS, max_keys: int = MAX_CLIENTS) -> None:
        self.window = window
        self.max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, now: float | None = None) -> float:
        """Record a call. Returns 0 if it is allowed, else the seconds to wait."""
        now = time.monotonic() if now is None else now
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= limit:
                return max(0.001, self.window - (now - hits[0]))
            hits.append(now)
            if len(self._hits) > self.max_keys:
                self._prune(now)
            return 0.0

    def _prune(self, now: float) -> None:
        """Drop addresses with no recent call; if still too many, drop the least recent."""
        for key in [k for k, h in self._hits.items() if not h or now - h[-1] >= self.window]:
            del self._hits[key]
        extra = len(self._hits) - self.max_keys
        if extra > 0:
            for key in sorted(self._hits, key=lambda k: self._hits[k][-1])[:extra]:
                del self._hits[key]

    def clear(self) -> None:
        with self._lock:
            self._hits.clear()


WINDOWS: dict[str, SlidingWindow] = {"extract": SlidingWindow(), "interview": SlidingWindow()}


def enabled() -> bool:
    s = get_settings()
    mode = s.rate_limit.strip().lower()
    if mode in ("on", "true", "1"):
        return True
    if mode in ("off", "false", "0"):
        return False
    return not s.demo_mode and llm.key_set()


def client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    first = forwarded.split(",")[0].strip()
    if first:
        return first
    return request.client.host if request.client else "unknown"


def rate_limit(name: str) -> Callable[[Request], None]:
    """A route dependency: 429 with Retry-After once a client passes the per-minute limit."""

    def check(request: Request) -> None:
        if not enabled():
            return
        limit = getattr(get_settings(), f"rate_limit_{name}_per_minute")
        wait = WINDOWS[name].check(client_key(request), limit)
        if wait:
            seconds = int(wait) + 1
            raise HTTPException(
                status_code=429,
                detail=(
                    f"Too many requests. This limit is {limit} a minute. "
                    f"Try again in {seconds} seconds."
                ),
                headers={"Retry-After": str(seconds)},
            )

    return check


# ---------- readable validation errors ----------


def _where(loc: tuple) -> str:
    """("body", "messages", 3, "content") -> "messages[3].content"."""
    out = ""
    for part in loc[1:] if loc and loc[0] in ("body", "query", "path") else loc:
        out += f"[{part}]" if isinstance(part, int) else (f".{part}" if out else str(part))
    return out or "request"


def _sentence(err: dict) -> str:
    where, kind, ctx = _where(tuple(err.get("loc", ()))), err.get("type", ""), err.get("ctx") or {}
    if kind == "string_too_long":
        return f"{where} is too long. The limit is {ctx.get('max_length')} characters."
    if kind == "too_long":
        return (
            f"{where} has too many items: {ctx.get('actual_length')}. "
            f"The limit is {ctx.get('max_length')}."
        )
    if kind == "missing":
        return f"{where} is required."
    return f"{where}: {err.get('msg', 'is not valid')}."


def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    """422 with a plain sentence in `detail` (what the web app shows) and the full list in
    `errors`. The rejected input is not echoed back."""
    errors = [{k: v for k, v in e.items() if k != "input"} for e in exc.errors()]
    shown = [_sentence(e) for e in errors[:3]]
    if len(errors) > 3:
        shown.append(f"And {len(errors) - 3} more.")
    return JSONResponse(
        status_code=422,
        content={"detail": " ".join(shown), "errors": jsonable_encoder(errors)},
    )
