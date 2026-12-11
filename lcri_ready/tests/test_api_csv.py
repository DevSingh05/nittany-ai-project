"""CSV parsing: bad rows are reported, never crash; oversize uploads are refused."""
from fastapi.testclient import TestClient

from lcri_ready.api import csv_io
from lcri_ready import settings
from lcri_ready.api.main import app
from lcri_ready.schemas import Inventory, WaterSystem

client = TestClient(app)


def post_csv(text):
    return client.post("/api/lcri/inventory/validate", content=text, headers={"content-type": "text/csv"})


def test_bad_rows_reported_good_rows_kept():
    text = (
        "line_id,address,utility_side,customer_side,year_built,verified\n"
        "G1,1 A St,lead,unknown,1930,yes\n"
        ",2 A St,lead,lead,1930,no\n"
        "G3,3 A St,mystery,lead,1930,no\n"
        "G4,4 A St,lead,lead,abcd,no\n"
        "G5,5 A St,lead,lead,1930,maybe\n"
        "G1,6 A St,lead,lead,1930,no\n"
        "G7,,lead,lead,1930,no\n"
        "G8,8 A St,galvanized,pvc,1975,no\n"
    )
    r = post_csv(text)
    assert r.status_code == 200
    j = r.json()
    assert [ln["line_id"] for ln in j["inventory"]["lines"]] == ["G1", "G8"]
    assert j["rows_rejected"] == 6 and j["ok"] is False
    assert {p["row"] for p in j["problems"]} == {3, 4, 5, 6, 7, 8}


def test_missing_required_columns_and_garbage():
    j = post_csv("foo,bar\n1,2\n").json()
    assert j["inventory"]["lines"] == [] and "Missing required column" in j["problems"][0]["message"]
    r = post_csv("")
    assert r.status_code == 200 and r.json()["inventory"]["lines"] == []
    r = client.post("/api/lcri/inventory/validate", content=b"\xff\xfe\x00junk\x00",
                    headers={"content-type": "text/csv"})
    assert r.status_code == 200


def test_ragged_rows_and_bom_do_not_crash():
    j = post_csv("﻿line_id,address,verified\nR1,1 St\nR2,2 St,yes,extra,more\n").json()
    assert {ln["line_id"] for ln in j["inventory"]["lines"]} == {"R1", "R2"}


def test_oversize_upload_rejected():
    big = "x" * (settings.max_upload_bytes() + 10)
    assert post_csv(big).status_code == 413
    r = client.post("/api/lcri/risk", content=big, headers={"content-type": "application/json"})
    assert r.status_code == 413


def test_export_neutralizes_formula_cells():
    lines, _ = csv_io.parse_csv('line_id,address\nF1,"=HYPERLINK(1)"\n')
    inv = Inventory(system=WaterSystem(pws_id="X", name="X", population_served=1), lines=lines)
    assert "'=HYPERLINK" in csv_io.inventory_to_csv(inv)


def test_upload_limit_comes_from_environment(monkeypatch):
    monkeypatch.setenv("LCRI_MAX_UPLOAD_MB", "1")
    assert settings.max_upload_bytes() == 1024 * 1024
    assert post_csv("x" * (1024 * 1024 + 10)).status_code == 413
    assert post_csv("line_id,address\nA1,1 Main St\n").status_code == 200
