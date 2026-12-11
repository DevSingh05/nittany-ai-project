from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_analyze_demo_mode(monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    get_settings.cache_clear()
    res = client.post("/api/analyze", json={"input": "hello"})
    assert res.status_code == 200
    assert res.json()["demo"] is True
    get_settings.cache_clear()
