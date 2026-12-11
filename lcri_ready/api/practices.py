"""Facts about what this backend does with data, for the privacy policy text.

Every entry names the file that proves it. Values that can be read from the code (hosts, limits, folders) are
read from the code here, not retyped. tests/test_practices.py re-checks each claim against the source files, so
a change in behaviour that makes a fact false fails the tests. Facts about things outside this code (a hosting
platform, a reverse proxy, the browser page) are labelled as such.
"""
from __future__ import annotations

import urllib.parse

from .. import settings
from ..data import datasets, pa_counties, systems
from . import privacy_log

NOT_COVERED = (
    "This describes the code in lcri_ready. A hosting platform or proxy in front of the app can keep its own "
    "logs, and this code cannot see or change them."
)


def _hosts() -> list[dict]:
    epa = urllib.parse.urlparse(systems.BASE).netloc
    socrata = sorted({urllib.parse.urlparse(d["api_url"]).netloc for d in datasets._registry()})
    return [
        {"host": epa, "used_for": "GET /api/lcri/systems (system search), dataset loads and the PA violation and headline figures",
         "sent": ["state code", "the search text the user typed (upper-cased, in the URL path)", "a PWSID",
                  "a date and a row range (violations, from the days setting)",
                  "a fixed User-Agent string"],
         "not_sent": ["uploaded inventories", "addresses from uploads"],
         "file": "data/systems.py"},
        {"host": urllib.parse.urlparse(pa_counties.LAYER_URL).netloc,
         "used_for": "GET /api/lcri/pa/counties (Pennsylvania county outlines)",
         "sent": ["a fixed query for the state's counties", "a fixed User-Agent string"],
         "not_sent": ["uploaded inventories", "search text", "anything typed by the user"],
         "file": "data/pa_counties.py"},
        *[{"host": h, "used_for": "dataset list (row count) and POST /api/lcri/datasets/{id}/load",
           "sent": ["a fixed query naming the dataset's own columns", "a fixed User-Agent string"],
           "not_sent": ["uploaded inventories", "search text", "anything typed by the user"],
           "file": "data/datasets.py"} for h in socrata],
        *[{"host": h, "used_for": "GET /api/lcri/lookup (address lookup in the public inventory)",
           "sent": ["the street address text the user typed, cleaned to letters, digits and a few marks and cut into "
                    "at most 6 words, inside a server-side filter on the address column", "a row limit of 10",
                    "a fixed User-Agent string"],
           "not_sent": ["uploaded inventories", "the visitor's address or browser details"],
           "not_cached": "These requests skip the disk cache, so the typed address is not written to the cache folder.",
           "file": "data/lookup.py"} for h in socrata],
    ]


def facts() -> dict:
    return {
        "scope": NOT_COVERED,
        "facts": [
            {"id": "uploads_not_stored", "topic": "uploads",
             "fact": "Uploaded CSV and JSON inventories are read into memory for one request and are not written "
                     "to disk or kept between requests. There is no database.",
             "limit": f"Uploads larger than {settings.max_upload_bytes() // (1024 * 1024)} MB are refused.",
             "evidence": ["api/main.py (_read_body reads the stream into memory, no file is opened for writing)",
                          "api/adapters.py"]},
            {"id": "app_does_not_log", "topic": "logging",
             "fact": "The application code makes no logging calls and does not print request data. Request bodies "
                     "are never logged by this code.",
             "evidence": ["api/main.py", "api/adapters.py", "api/csv_io.py"]},
            {"id": "access_log_query_strings", "topic": "logging",
             "fact": "The web server (uvicorn) writes an access log line per request with the client address, "
                     "method, path and status. By default that line also holds the query string, which is where "
                     "the system search text (q) and the upload metadata (name, county, pws_id) travel. "
                     "This app installs a filter that cuts the query string out of that line.",
             "filter_installed": privacy_log.installed(),
             "still_logged": ["client address", "method", "path", "status code"],
             "evidence": ["api/privacy_log.py", "api/main.py (installs the filter at import)"]},
            {"id": "disk_cache", "topic": "disk cache",
             "fact": "Responses from the public data hosts are cached on disk, under the folder below, and are "
                     "reused for a time limit. Files are never deleted automatically. The cache never holds "
                     "uploads or address lookups, which skip it. It does hold the results of system searches, so the folder can reveal what "
                     "system names were searched for, because the file name is a hash of the full request URL "
                     "and the file holds the matching results. It does not store the URL itself.",
             "cache_dir": str(settings.cache_dir()),
             "ttl_hours": settings.cache_ttl_seconds() // 3600,
             "committed_to_git": False,
             "evidence": ["data/cache.py", "data/http.py (the only caller of the cache)", "data/.gitignore"]},
            {"id": "external_calls", "topic": "external hosts",
             "fact": "The server calls only the public hosts below, from the server, not from the browser. "
                     "Their operators see the server's address, not the visitor's.",
             "hosts": _hosts(),
             "evidence": ["data/http.py (the only outbound HTTP code)", "data/systems.py", "data/datasets.json", "data/lookup.py"]},
            {"id": "no_cookies_or_sessions", "topic": "cookies",
             "fact": "The server sets no cookies, has no session or login, and has no user accounts.",
             "evidence": ["api/main.py (no middleware, no Set-Cookie)"]},
            {"id": "no_analytics", "topic": "analytics",
             "fact": "There is no analytics, tracking or advertising code in the server, its dependencies or the "
                     "page it serves. The page loads no third party scripts, fonts or images.",
             "evidence": ["pyproject.toml (dependencies)", "web/index.html", "web/app.js"]},
            {"id": "browser_storage", "topic": "browser",
             "fact": "The page keeps the loaded inventory in memory in the open browser tab only. It does not "
                     "use cookies, localStorage or sessionStorage, so closing the tab discards it.",
             "outside_server_code": True,
             "evidence": ["web/app.js"]},
            {"id": "lookup_and_letter_not_kept", "topic": "address lookup",
             "fact": "An address lookup sends the typed text to the City's public inventory service from the server, "
                     "without caching it on disk, and the answer is returned and forgotten. The request letter is built "
                     "in memory from the typed address and is returned as text. Neither route stores or logs the address.",
             "evidence": ["api/lookup.py", "data/lookup.py", "data/http.py (use_cache=False skips the cache)"]},
            {"id": "what_if_not_kept", "topic": "what-if",
             "fact": "A what-if request is scored in memory and the hypothetical line is not stored or logged.",
             "evidence": ["api/main.py", "model/whatif.py"]},
        ],
    }

