"""Server options come from environment variables with documented defaults."""
from datetime import date

import pytest
from fastapi.testclient import TestClient

from lcri_ready import settings
from lcri_ready.api.main import app
from lcri_ready.model import _load

client = TestClient(app, raise_server_exceptions=False)


def test_defaults(monkeypatch):
    for k in ("LCRI_MAX_UPLOAD_MB", "LCRI_SAMPLE_MIN", "LCRI_SAMPLE_MAX", "LCRI_AS_OF", "LCRI_MODEL_PATH",
              "LCRI_CACHE_TTL_HOURS", "LCRI_HTTP_TIMEOUT_SECONDS"):
        monkeypatch.delenv(k, raising=False)
    assert settings.max_upload_bytes() == 2 * 1024 * 1024
    assert settings.sample_limits() == (10, 2000)
    assert settings.default_as_of() == date.today()
    assert settings.cache_ttl_seconds() == 24 * 3600 and settings.http_timeout_seconds() == 60
    assert settings.model_path().name == "risk_model.joblib"


def test_as_of_default_is_configurable_and_used_by_the_api(monkeypatch):
    monkeypatch.setenv("LCRI_AS_OF", "2028-01-15")
    inv = client.get("/api/lcri/sample?n=20").json()["inventory"]
    assert client.post("/api/lcri/compliance", json=inv).json()["report"]["as_of"] == "2028-01-15"


def test_sample_limits_are_configurable(monkeypatch):
    monkeypatch.setenv("LCRI_SAMPLE_MAX", "50")
    assert client.get("/api/lcri/sample?n=100").status_code == 422
    assert client.get("/api/lcri/sample?n=40").status_code == 200


def test_bad_values_fail_loudly(monkeypatch):
    monkeypatch.setenv("LCRI_MAX_UPLOAD_MB", "lots")
    with pytest.raises(RuntimeError, match="LCRI_MAX_UPLOAD_MB"):
        settings.max_upload_bytes()
    monkeypatch.setenv("LCRI_AS_OF", "tomorrow")
    with pytest.raises(RuntimeError, match="LCRI_AS_OF"):
        settings.default_as_of()


def test_configured_model_path_must_exist(monkeypatch, tmp_path):
    _load.cache_clear()
    monkeypatch.setenv("LCRI_MODEL_PATH", str(tmp_path / "nope.joblib"))
    inv = client.get("/api/lcri/sample?n=40").json()["inventory"]
    r = client.post("/api/lcri/risk", json=inv)
    assert r.status_code == 503 and "model" in r.json()["detail"].lower()
    _load.cache_clear()
