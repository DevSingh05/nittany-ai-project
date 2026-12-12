from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


def test_placeholder_analyze_route_is_gone():
    """The scaffold's /api/analyze passed raw input to the model. It must not come back."""
    assert client.post("/api/analyze", json={"input": "hello"}).status_code == 404
    assert "/api/analyze" not in app.openapi()["paths"]
