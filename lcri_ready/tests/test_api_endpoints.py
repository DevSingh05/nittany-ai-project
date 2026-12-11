"""API endpoint tests (FastAPI TestClient). Run on the real engine and model."""
import re

from fastapi.testclient import TestClient

from lcri_ready.api.main import app

client = TestClient(app)

CSV = (
    "line_id,address,utility_side,customer_side,year_built,verified\n"
    "A1,1 Main St,lead,unknown,1920,yes\n"
    "A2,2 Main St,unknown,unknown,1950,no\n"
    "A3,3 Main St,copper,plastic,2005,yes\n"
)


def _inv():
    r = client.post("/api/lcri/inventory/validate", content=CSV, headers={"content-type": "text/csv"})
    return r.json()["inventory"]


def test_health():
    j = client.get("/api/lcri/health").json()
    assert j["ok"] is True and j["stores_data"] is False


def test_sample_is_a_valid_synthetic_inventory():
    j = client.get("/api/lcri/sample?n=50").json()
    assert j["inventory"]["system"]["provenance"] == "synthetic"
    assert len(j["inventory"]["lines"]) >= 10
    assert j["show_synthetic_banner"] is True
    assert "stub" not in j and j["provenance_detail"]["overall"] == "synthetic"


def test_template_csv_round_trips():
    r = client.get("/api/lcri/template.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    v = client.post("/api/lcri/inventory/validate", content=r.text, headers={"content-type": "text/csv"}).json()
    assert v["ok"] is True and v["rows_read"] == 3


def test_validate_csv_summary():
    j = client.post("/api/lcri/inventory/validate", content=CSV, headers={"content-type": "text/csv"}).json()
    assert j["ok"] and j["rows_read"] == 3
    assert j["summary"]["counts"] == {"lead": 1, "grr": 0, "non_lead": 1, "unknown": 1, "total": 3}
    assert j["inventory"]["system"]["provenance"] == "system_supplied"


def test_validate_json_and_invalid_json():
    inv = _inv()
    assert client.post("/api/lcri/inventory/validate", json=inv).json()["rows_read"] == 3
    assert client.post("/api/lcri/inventory/validate", json={"nope": 1}).status_code == 422
    bad = client.post("/api/lcri/inventory/validate", content="{bad", headers={"content-type": "application/json"})
    assert bad.status_code == 400


def test_risk_returns_scores_for_unknown_lines_only():
    j = client.post("/api/lcri/risk", json=_inv()).json()
    ids = {s["line_id"] for s in j["scores"]}
    assert "A3" not in ids
    for s in j["scores"]:
        assert 0 <= s["p_low"] <= s["p_high"] <= 1


def test_compliance_with_and_without_as_of():
    inv = _inv()
    j = client.post("/api/lcri/compliance", json={"inventory": inv, "as_of": "2026-12-11"}).json()
    assert j["report"]["as_of"] == "2026-12-11" and "findings" in j["report"]
    assert client.post("/api/lcri/compliance", json=inv).status_code == 200
    assert client.post("/api/lcri/compliance", json={"inventory": inv, "as_of": "nope"}).status_code == 422


def test_exports_are_csv():
    inv = _inv()
    r = client.post("/api/lcri/export/risk.csv", json=inv)
    assert r.status_code == 200 and r.text.splitlines()[0].startswith("rank,line_id")
    r = client.post("/api/lcri/export/findings.csv", json={"inventory": inv})
    assert r.status_code == 200 and r.text.splitlines()[0].startswith("rule_id,title,status")


def test_static_page_served_and_has_banner_and_labels():
    r = client.get("/")
    assert r.status_code == 200
    # The banner text now lives in web/content.json and is shown by the page when provenance is synthetic.
    assert 'id="banner"' in r.text
    assert "Synthetic demo data. Not a real water system." in client.get("/content.json").text
    assert 'aria-live="polite"' in r.text and "<label" in r.text
    assert client.get("/app.js").status_code == 200 and client.get("/style.css").status_code == 200


def test_no_safe_label_anywhere():
    inv = _inv()
    bodies = [
        client.get("/api/lcri/sample").text,
        client.post("/api/lcri/risk", json=inv).text,
        client.post("/api/lcri/compliance", json=inv).text,
        client.post("/api/lcri/export/risk.csv", json=inv).text,
        client.get("/").text,
        client.get("/app.js").text,
    ]
    for b in bodies:
        assert not re.search(r"\bsafe\b", b, re.I)
