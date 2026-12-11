"""Stub fallback: only on NotImplementedError, always flagged. Real results are never flagged."""
from fastapi.testclient import TestClient

import lcri_ready.engine as engine
import lcri_ready.model as model
from lcri_ready.api.main import app
from lcri_ready.schemas import ComplianceReport, Provenance, RiskScore, RiskTier

client = TestClient(app)


def _inv():
    return client.get("/api/lcri/sample?n=20").json()["inventory"]


def _raise(*a, **k):
    raise NotImplementedError


def test_stub_flag_when_not_implemented(monkeypatch):
    inv = _inv()
    monkeypatch.setattr(model, "score", _raise)
    monkeypatch.setattr(engine, "evaluate", _raise)
    monkeypatch.setattr(model, "make_synthetic_inventory", _raise, raising=False)
    s = client.get("/api/lcri/sample?n=20").json()
    assert s["stub"] is True and s["show_synthetic_banner"] is True
    r = client.post("/api/lcri/risk", json=inv).json()
    assert r["stub"] is True and all("DEMO STUB" in x["caveat"] for x in r["scores"])
    c = client.post("/api/lcri/compliance", json=inv).json()
    assert c["stub"] is True
    assert {f["status"] for f in c["report"]["findings"]} == {"unverified_rule"}


def test_real_results_are_not_flagged(monkeypatch):
    inv = _inv()

    def fake_score(i):
        return [RiskScore(line_id="X", p_lead=.5, p_low=.4, p_high=.6, tier=RiskTier.TIER_1)]

    def fake_eval(i, as_of):
        return ComplianceReport(pws_id="P", as_of=as_of, provenance=Provenance.SYNTHETIC,
                                counts={"total": 0}, percent_unknown=0.0, findings=[])

    monkeypatch.setattr(model, "score", fake_score)
    monkeypatch.setattr(engine, "evaluate", fake_eval)
    assert client.post("/api/lcri/risk", json=inv).json()["stub"] is False
    j = client.post("/api/lcri/compliance", json={"inventory": inv, "as_of": "2026-12-11"}).json()
    assert j["stub"] is False and j["report"]["as_of"] == "2026-12-11"


def test_other_errors_are_not_swallowed(monkeypatch):
    inv = _inv()

    def boom(i):
        raise RuntimeError("real bug")

    monkeypatch.setattr(model, "score", boom)
    c = TestClient(app, raise_server_exceptions=False)
    assert c.post("/api/lcri/risk", json=inv).status_code == 500
