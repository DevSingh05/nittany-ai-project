"""Keep typed text out of the server access log.

uvicorn's access log line holds the request path WITH its query string, for example
`GET /api/lcri/systems?q=Smith+Borough HTTP/1.1`. The system search text and the upload metadata (name, county)
travel in the query string, so by default they would be written to the log. This filter cuts the query string
before the line is formatted. The method, path, status code and the client address still appear.

It acts on the `uvicorn.access` logger, which uvicorn configures before it imports the app. A reverse proxy or
hosting platform in front of the app keeps its own logs, which this code cannot change.
"""
from __future__ import annotations

import logging

ACCESS_LOGGER = "uvicorn.access"
REMOVED = "[query removed]"


class StripQueryFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) >= 3 and isinstance(args[2], str) and "?" in args[2]:
            record.args = (*args[:2], args[2].split("?", 1)[0] + "?" + REMOVED, *args[3:])
        return True


def install() -> None:
    """Attach the filter once. Safe to call again."""
    log = logging.getLogger(ACCESS_LOGGER)
    if not any(isinstance(f, StripQueryFilter) for f in log.filters):
        log.addFilter(StripQueryFilter())


def installed() -> bool:
    return any(isinstance(f, StripQueryFilter) for f in logging.getLogger(ACCESS_LOGGER).filters)
