"""End to end: the API must run on the real engine and model, not the demo stubs."""
import json

from fastapi.testclient import TestClient

from lcri_ready.api.main import app

client = TestClient(app)


def _sample():
    return client.get("/api/lcri/sample?n=300").json()


def test_real_paths_are_used_not_stubs():
    s = _sample()
    inv = s["inventory"]
    assert s["stub"] is False and inv["system"]["provenance"] == "synthetic"
    risk = client.post("/api/lcri/risk", json=inv).json()
    comp = client.post("/api/lcri/compliance", json=inv).json()
    assert risk["stub"] is False and comp["stub"] is False
    assert "safe" not in json.dumps([s, risk, comp]).lower()


def test_counts_match_between_model_and_engine():
    inv = _sample()["inventory"]
    risk = client.post("/api/lcri/risk", json=inv).json()
    rep = client.post("/api/lcri/compliance", json=inv).json()
    rep = rep.get("report", rep)
    assert len(risk["scores"]) == rep["counts"]["unknown"]  # only unknown lines are ranked


def test_unverified_rules_never_decide():
    inv = _sample()["inventory"]
    rep = client.post("/api/lcri/compliance", json=inv).json()
    rep = rep.get("report", rep)
    for f in rep["findings"]:
        if not f["verified"]:
            assert f["status"] == "unverified_rule"
