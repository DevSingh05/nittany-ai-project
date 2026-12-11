"""Real public data access. Unit tests replay RECORDED responses (tests/fixtures), never the network.

The recorded files are real responses captured on 2026-12-11 from EPA Envirofacts and data.norfolk.gov.
One live test runs only when LCRI_LIVE=1.
"""
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.data import cache, datasets, http, systems
from lcri_ready.data.loaders.socrata import map_rows
from lcri_ready.schemas import Provenance

FIX = Path(__file__).parent / "fixtures"
client = TestClient(app)


def _fx(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def _isolated_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path / "cache"))


def _route(monkeypatch, routes: dict[str, str]):
    calls: list[str] = []

    def fake(url, ttl=None):
        calls.append(url)
        for frag, body in routes.items():
            if frag in url:
                return body, 1_700_000_000.0, False
        raise http.SourceUnreachable(f"no recorded response for {url}")

    monkeypatch.setattr(http, "fetch_text", fake)
    return calls


def _norfolk_routes():
    rows = _fx("norfolk_rows_40.json")
    return {
        "count%28": json.dumps([{"count": "40"}]),
        "62wx-9fci.json": rows,
        "primacy_agency_code/VA": _fx("envirofacts_va_norfolk.json"),
        "pwsid/VA3710100": json.dumps({"error": "Query failed"}),  # the upstream 500 quirk is treated as unreachable
        "geographic_area": "[]",
    }


def test_systems_search_returns_real_fields(monkeypatch):
    _route(monkeypatch, {"pws_name/CONTAINING": _fx("envirofacts_pa_dublin.json"),
                         "geographic_area": _fx("envirofacts_geo_pa1090107.json")})
    j = client.get("/api/lcri/systems?q=borough of dub&state=PA").json()
    s = j["systems"][0]
    assert (s["pws_id"], s["name"], s["county"], s["population_served"]) == ("PA1090107", "BOROUGH OF DUBLIN", "Bucks", 2200)
    assert s["system_type"] == "Community water system" and s["source_url"].startswith("https://data.epa.gov/")
    assert s["fetched_at"].endswith("+00:00") and j["source"].startswith("EPA Envirofacts")


def test_systems_unreachable_is_a_clear_error_not_fake_data(monkeypatch):
    _route(monkeypatch, {})
    r = client.get("/api/lcri/systems?q=borough&state=PA")
    assert r.status_code == 502 and "Source unreachable" in r.json()["detail"]
    assert "systems" not in r.json()


def test_systems_validates_input():
    assert client.get("/api/lcri/systems?q=ab").status_code == 422
    assert client.get("/api/lcri/systems?q=borough&state=PENN").status_code == 422


def test_datasets_listing(monkeypatch):
    _route(monkeypatch, _norfolk_routes())
    d = client.get("/api/lcri/datasets").json()["datasets"][0]
    assert d["id"] == "norfolk-va-lcri-inventory" and d["provenance"] == "public_record"
    assert d["row_count"] == 40 and d["source_url"].startswith("https://data.norfolk.gov/")
    assert d["license"] and "Virginia" in d["note"]


def test_datasets_listing_when_source_down_has_null_count_and_error(monkeypatch):
    _route(monkeypatch, {})
    d = client.get("/api/lcri/datasets").json()["datasets"][0]
    assert d["row_count"] is None and "row_count_error" in d


def test_load_maps_real_rows_and_runs_engine(monkeypatch):
    calls = _route(monkeypatch, _norfolk_routes())
    r = client.post("/api/lcri/datasets/norfolk-va-lcri-inventory/load?limit=5&as_of=2026-12-11")
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["rows_mapped"] == 40 and j["rows_unmapped"] == 0 and j["total_lines"] == 40
    assert len(j["inventory"]["lines"]) == 5 and j["inventory_truncated"] is True
    sysm = j["inventory"]["system"]
    assert sysm["provenance"] == "public_record" and sysm["pws_id"] == "VA3710100" and sysm["population_served"] == 234220
    ln = j["inventory"]["lines"][0]
    assert ln["line_id"] == "SL000001" and ln["install_year"] == 1958 and "norfolk-va-lcri-inventory" in ln["source"]
    assert j["report"]["provenance"] == "public_record" and j["report"]["counts"]["total"] == 40
    assert j["provenance_detail"]["overall"] == "public_record" and j["provenance_detail"]["synthetic_fields"] == []
    assert j["show_synthetic_banner"] is False
    assert j["determined_by"]["utility_side_determined_by"]
    assert any("water_system/pwsid/VA3710100" in c for c in calls)


def test_load_when_source_unreachable_is_502_and_substitutes_nothing(monkeypatch):
    _route(monkeypatch, {})
    r = client.post("/api/lcri/datasets/norfolk-va-lcri-inventory/load")
    assert r.status_code == 502 and "nothing was substituted" in r.json()["detail"]


def test_load_unknown_dataset_404():
    assert client.post("/api/lcri/datasets/nope/load").status_code == 404


def test_unrecognised_and_missing_values_are_reported_not_defaulted():
    ds = datasets.get_dataset("norfolk-va-lcri-inventory")
    good = {"inventoryid": "A", "address": "1 X St", "utilmaterial": "Lead", "custmaterial": "Galvanized Requiring Replacement",
            "utilinstalldate": "1920-01-01T00:00:00.000", "utilverified": True, "custverified": True}
    rows = [good,
            {**good, "inventoryid": "B", "utilmaterial": "Copper-ish"},
            {**good, "inventoryid": None},
            {**good, "inventoryid": "A"},
            {**good, "inventoryid": "C", "custmaterial": None}]
    lines, unmapped, _ = map_rows(rows, ds)
    assert [x.line_id for x in lines] == ["A"]
    assert lines[0].verified is True and lines[0].install_year == 1920
    assert {u["line_id"] for u in unmapped} == {"B", None, "A", "C"}
    assert Provenance.PUBLIC_RECORD.value == "public_record"


def test_cache_ttl(tmp_path, monkeypatch):
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path / "c2"))
    cache.put("k", "body")
    assert cache.get("k", ttl=60)[0] == "body"
    assert cache.get("k", ttl=-1) is None
    assert cache.get("missing") is None


def test_cache_dir_is_ignored_by_version_control():
    ignore = (Path(__file__).parent.parent / "data" / ".gitignore").read_text()
    assert "cache/" in ignore.split()


@pytest.mark.skipif(os.environ.get("LCRI_LIVE") != "1", reason="live network test, set LCRI_LIVE=1 to run")
def test_live_envirofacts_and_norfolk(tmp_path, monkeypatch):
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path / "live"))
    found = systems.search_systems("PHILADELPHIA WATER", "PA")
    assert any(s["pws_id"] == "PA1510001" for s in found)
    d = datasets.get_dataset("norfolk-va-lcri-inventory")
    assert datasets.describe(d)["row_count"] > 1000
