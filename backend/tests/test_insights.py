from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_insights_summary():
    res = client.get("/api/insights")
    assert res.status_code == 200
    d = res.json()
    for key in ["headline", "estimate", "model", "pumas", "regions", "caveats", "use"]:
        assert key in d
    est = d["estimate"]
    assert est["eligible"] > 0 and est["eligible_moe90"] > 0
    assert 0 <= est["pct_not_snap"] <= 1
    m = d["model"]
    assert 0.5 <= m["holdout_auc"] <= 1 and m["baseline_auc"] == 0.5
    assert m["coefficients"] and "odds_ratio" in m["coefficients"][0]
    assert len(d["pumas"]) == 95
    # small samples must not carry a number
    for row in d["pumas"]:
        if row["status"] == "suppressed":
            assert row["not_snap"] is None
    assert "never" in d["use"].lower()


def test_insights_geo():
    res = client.get("/api/insights/geo")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/geo+json")
    assert len(res.content) < 500_000
    g = res.json()
    assert g["type"] == "FeatureCollection"
    assert len(g["features"]) == 95
    props = g["features"][0]["properties"]
    assert {"puma", "name", "status", "not_snap", "not_snap_moe90"} <= props.keys()
