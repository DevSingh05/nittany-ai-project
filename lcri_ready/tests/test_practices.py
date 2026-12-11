"""GET /api/lcri/data-practices. Each claim is re-checked against the source files, so a change in behaviour
that makes a fact untrue fails here. The privacy policy text is written from this endpoint."""
import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from uvicorn.logging import AccessFormatter

from lcri_ready import settings
from lcri_ready.api import privacy_log
from lcri_ready.api.main import app
from lcri_ready.data import cache

PKG = Path(__file__).resolve().parent.parent
WEB = PKG / "web"
client = TestClient(app)


def _py_files(skip_tests=True):
    return [p for p in PKG.rglob("*.py") if "tests" not in p.parts and "__pycache__" not in p.parts]


def _facts():
    return {f["id"]: f for f in client.get("/api/lcri/data-practices").json()["facts"]}


def test_every_fact_names_files_that_exist():
    j = client.get("/api/lcri/data-practices").json()
    assert j["scope"]
    for f in j["facts"]:
        assert f["fact"] and f["evidence"]
        for ev in f["evidence"]:
            rel = ev.split(" (")[0]
            assert (PKG / rel).exists(), (f["id"], rel)


def test_uploads_are_not_written_anywhere(tmp_path, monkeypatch):
    for p in (PKG / "api").glob("*.py"):
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"\bopen\(|write_text|write_bytes|tempfile|shutil|sqlite|\.dump\(", text), p.name
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.chdir(tmp_path)
    csv = "line_id,address\nA,1 Secret Lane\n"
    assert client.post("/api/lcri/inventory/validate?name=Private+Utility", content=csv,
                       headers={"content-type": "text/csv"}).status_code == 200
    assert list(tmp_path.rglob("*")) == []
    assert _facts()["uploads_not_stored"]["limit"].startswith("Uploads larger than")


def test_application_code_has_no_logging_or_printing():
    allowed_print = {"data/loaders/download.py", "model/__main__.py"}
    for p in _py_files():
        rel = p.relative_to(PKG).as_posix()
        text = p.read_text(encoding="utf-8")
        if rel != "api/privacy_log.py":
            assert not re.search(r"^\s*(import logging|from logging)", text, re.M), rel
            assert not re.search(r"\blogger\b|getLogger", text), rel
        if rel not in allowed_print:
            assert not re.search(r"^\s*print\(", text, re.M), rel


def test_access_log_query_strings_are_cut():
    assert privacy_log.installed() and _facts()["access_log_query_strings"]["filter_installed"] is True
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                            ("127.0.0.1:5000", "GET", "/api/lcri/systems?q=Smith+Borough&state=PA", "1.1", 200), None)
    for f in logging.getLogger("uvicorn.access").filters:
        f.filter(rec)
    line = AccessFormatter('%(client_addr)s - "%(request_line)s" %(status_code)s').format(rec)
    assert "Smith" not in line and "q=" not in line and "/api/lcri/systems" in line and "200" in line


def test_access_log_filter_is_idempotent_and_leaves_plain_paths():
    privacy_log.install()
    privacy_log.install()
    assert sum(isinstance(f, privacy_log.StripQueryFilter) for f in logging.getLogger("uvicorn.access").filters) == 1
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, "x", ("c", "GET", "/api/lcri/health", "1.1", 200), None)
    privacy_log.StripQueryFilter().filter(rec)
    assert rec.args[2] == "/api/lcri/health"


def test_cache_is_only_used_by_the_http_reader_and_holds_no_urls(tmp_path, monkeypatch):
    users = [p.relative_to(PKG).as_posix() for p in _py_files()
             if re.search(r"\bcache\.(get|put)\(", p.read_text(encoding="utf-8")) and p.name != "cache.py"]
    assert users == ["data/http.py"]
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path))
    url = "https://data.epa.gov/efservice/water_system/pws_name/CONTAINING/SMITHBOROUGH/JSON"
    cache.put(url, '[{"pws_name": "A PUBLIC NAME"}]')
    files = list(tmp_path.iterdir())
    assert len(files) == 2
    for f in files:
        assert "SMITHBOROUGH" not in f.name and "SMITHBOROUGH" not in f.read_text(encoding="utf-8")
    assert cache.get(url) is not None


def test_cache_folder_is_ignored_by_git_and_reported():
    assert "cache/" in (PKG / "data" / ".gitignore").read_text(encoding="utf-8").split()
    f = _facts()["disk_cache"]
    assert f["cache_dir"] == str(settings.cache_dir()) and f["ttl_hours"] == settings.cache_ttl_seconds() // 3600


def test_outbound_hosts_match_the_code():
    for p in _py_files():
        text = p.read_text(encoding="utf-8")
        if re.search(r"^\s*(import|from) (urllib\.request|requests|httpx|http\.client|socket|aiohttp)", text, re.M):
            assert p.relative_to(PKG).as_posix() == "data/http.py"
    hosts = {h["host"] for h in _facts()["external_calls"]["hosts"]}
    assert hosts == {"data.epa.gov", "data.norfolk.gov", "tigerweb.geo.census.gov"}
    registry = json.loads((PKG / "data" / "datasets.json").read_text(encoding="utf-8"))["datasets"]
    assert {re.sub(r"^https://([^/]+)/.*", r"\1", d["api_url"]) for d in registry} <= hosts
    assert "uploaded inventories" in _facts()["external_calls"]["hosts"][0]["not_sent"]


def test_system_search_text_goes_to_epa_and_nowhere_else(monkeypatch):
    seen = []
    from lcri_ready.data import http
    monkeypatch.setattr(http, "fetch_text", lambda url, ttl=None: (seen.append(url) or ("[]", 0.0, False)))
    from lcri_ready.data import systems
    systems.search_systems("Springfield", "PA")
    assert len(seen) == 1 and seen[0].startswith("https://data.epa.gov/") and "SPRINGFIELD" in seen[0]


def test_no_cookies_or_sessions():
    src = (PKG / "api" / "main.py").read_text(encoding="utf-8")
    assert not re.search(r"set_cookie|SessionMiddleware|add_middleware|Cookie\(", src)
    for path in ("/api/lcri/health", "/api/lcri/rules", "/api/lcri/data-practices", "/api/lcri/template.csv"):
        assert "set-cookie" not in {k.lower() for k in client.get(path).headers}
    r = client.post("/api/lcri/whatif", json={"line": {}})
    assert "set-cookie" not in {k.lower() for k in r.headers}


def test_no_analytics_in_dependencies_or_page():
    deps = (PKG / "pyproject.toml").read_text(encoding="utf-8").lower()
    for name in ("analytics", "segment", "sentry", "mixpanel", "posthog", "amplitude", "datadog", "newrelic",
                 "opentelemetry"):
        assert name not in deps
    if not WEB.is_dir():
        pytest.skip("no web folder")
    page = "\n".join(p.read_text(encoding="utf-8") for p in WEB.glob("*.html"))
    assert not re.search(r"<(script|link|img|iframe)[^>]+(src|href)=[\"']?(https?:)?//", page, re.I)
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert not re.search(r"localStorage|sessionStorage|document\.cookie|gtag|analytics|indexedDB", js)
    assert "@import" not in (WEB / "style.css").read_text(encoding="utf-8")
