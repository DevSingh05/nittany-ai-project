"""When the engine or model really fails, the API says so with a 5xx and a message. It never fakes data."""
from fastapi.testclient import TestClient

import lcri_ready.engine as engine
import lcri_ready.model as model
from lcri_ready.api.main import app
from lcri_ready.schemas import ComplianceReport, Provenance, RiskScore, RiskTier

client = TestClient(app, raise_server_exceptions=False)


def _inv():
    return client.get("/api/lcri/sample?n=20").json()["inventory"]


def _not_impl(*a, **k):
    raise NotImplementedError


def test_not_implemented_is_503_with_message(monkeypatch):
    inv = _inv()
    monkeypatch.setattr(model, "score", _not_impl)
    monkeypatch.setattr(engine, "evaluate", _not_impl)
    r = client.post("/api/lcri/risk", json=inv)
    assert r.status_code == 503 and "not implemented" in r.json()["detail"] and "scores" not in r.json()
    c = client.post("/api/lcri/compliance", json=inv)
    assert c.status_code == 503 and "report" not in c.json()


def test_generator_failure_is_503(monkeypatch):
    monkeypatch.setattr(model, "make_synthetic_inventory", _not_impl)
    r = client.get("/api/lcri/sample?n=20")
    assert r.status_code == 503 and "inventory" not in r.json()


def test_missing_model_file_is_503_with_hint(monkeypatch):
    def gone(i):
        raise FileNotFoundError("risk_model.joblib")

    monkeypatch.setattr(model, "score", gone)
    r = client.post("/api/lcri/risk", json=_inv())
    assert r.status_code == 503 and "python -m lcri_ready.model" in r.json()["detail"]


def test_unexpected_error_is_500_with_message(monkeypatch):
    inv = _inv()

    def boom(i, d):
        raise RuntimeError("real bug")

    monkeypatch.setattr(engine, "evaluate", boom)
    r = client.post("/api/lcri/compliance", json=inv)
    assert r.status_code == 500 and "real bug" in r.json()["detail"]
    assert client.post("/api/lcri/export/findings.csv", json=inv).status_code == 500


def test_real_results_carry_no_stub_key(monkeypatch):
    inv = _inv()
    monkeypatch.setattr(model, "score", lambda i: [RiskScore(line_id="X", p_lead=.5, p_low=.4, p_high=.6, tier=RiskTier.TIER_1)])
    monkeypatch.setattr(engine, "evaluate", lambda i, a: ComplianceReport(
        pws_id="P", as_of=a, provenance=Provenance.SYNTHETIC, counts={"total": 0}, percent_unknown=0.0, findings=[]))
    assert "stub" not in client.post("/api/lcri/risk", json=inv).json()
    j = client.post("/api/lcri/compliance", json={"inventory": inv, "as_of": "2026-12-11"}).json()
    assert "stub" not in j and j["report"]["as_of"] == "2026-12-11"
