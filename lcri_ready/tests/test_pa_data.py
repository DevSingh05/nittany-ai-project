"""PA violations, county outlines and headline figures. Recorded EPA, Census and Norfolk responses, no network.

tests/fixtures/pa_recorded.json maps each request URL to the body returned on 2026-12-11. A URL that was not
recorded behaves like an unreachable source."""
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.data import headline, http, pa_counties, pa_violations

REC = json.loads((Path(__file__).parent / "fixtures" / "pa_recorded.json").read_text(encoding="utf-8"))
client = TestClient(app)


@pytest.fixture(autouse=True)
def recorded(monkeypatch):
    monkeypatch.setenv("LCRI_AS_OF", "2026-12-11")
    calls = []

    def fake(url, ttl=None):
        calls.append(url)
        if url not in REC:
            raise http.SourceUnreachable(f"not recorded: {url}")
        return REC[url], 1_797_000_000.0, False

    monkeypatch.setattr(http, "fetch_text", fake)
    return calls


def _get(path):
    return client.get(path)


def test_violations_shape():
    j = _get("/api/lcri/pa/violations").json()
    assert {"window_start", "window_end", "days", "source", "source_url", "fetched_at", "caveat", "counties",
            "items"} <= set(j)
    assert (j["window_start"], j["window_end"], j["days"]) == ("2025-12-11", "2026-12-11", 365)
    assert "EPA" in j["source"] and j["source_url"].startswith("https://data.epa.gov/")
    c = j["counties"][0]
    assert set(c) == {"county", "systems", "violations", "health_based", "population_served"}
    it = j["items"][0]
    assert set(it) >= {"pwsid", "name", "county", "population_served", "violation_code", "violation_label",
                       "is_health_based", "begin_date", "end_date", "status"}


def test_counts_seen_in_the_recorded_response():
    j = _get("/api/lcri/pa/violations").json()
    assert j["totals"] == {"systems": 68, "violations": 73, "health_based_violations": 2,
                           "health_based_systems": 2, "population_served": 47124}
    assert len(j["items"]) == 73 and all(i["begin_date"] >= "2025-12-11" for i in j["items"])
    top = j["counties"][0]
    assert (top["county"], top["violations"], top["systems"]) == ("Chester", 23, 21)


def test_population_is_summed_per_distinct_system_not_per_violation():
    j = _get("/api/lcri/pa/violations").json()
    for c in j["counties"]:
        rows = [i for i in j["items"] if (i["county"] or pa_violations.NO_COUNTY) == c["county"]]
        once = {i["pwsid"]: i["population_served"] for i in rows}
        assert c["population_served"] == sum(once.values()) and c["systems"] == len(once)
        assert c["violations"] == len(rows) and c["health_based"] == sum(i["is_health_based"] for i in rows)
    assert sum(c["population_served"] for c in j["counties"]) == j["totals"]["population_served"]
    assert any(c["violations"] > c["systems"] for c in j["counties"])  # a system with several violations exists


def test_labels_come_from_the_source_code_table():
    items = _get("/api/lcri/pa/violations").json()["items"]
    labels = {i["violation_code"]: i["violation_label"] for i in items}
    assert labels["66"] == "Lead Consumer Notice" and labels["52"] == "Follow-up Or Routine LCR Tap M/R"
    assert {i["status"] for i in items} == {"Open", "Returned to Compliance"}
    assert all(i["is_health_based"] == (i["violation_code"] == "57") for i in items)


def test_systems_the_source_cannot_name_are_kept_and_grouped_honestly():
    j = _get("/api/lcri/pa/violations").json()
    nameless = [i for i in j["items"] if i["name"] is None]
    assert len(nameless) == 3 and all(i["county"] is None for i in nameless)
    assert next(c for c in j["counties"] if c["county"] == pa_violations.NO_COUNTY)["violations"] == 3


def test_caveat_and_no_safe_label():
    j = _get("/api/lcri/pa/violations").json()
    assert "not measurements" in j["caveat"] and "illness or deaths" in j["caveat"]
    # A real system name can contain the word (Safe Harbor), so check everything we write ourselves.
    for i in j["items"]:
        i.pop("name")
    assert "safe" not in json.dumps(j).lower()


def test_days_are_parameterised_and_bounded(recorded):
    assert _get("/api/lcri/pa/violations?days=0").status_code == 422
    assert _get("/api/lcri/pa/violations?days=1826").status_code == 422
    j = _get("/api/lcri/pa/violations?days=1825")
    assert j.status_code == 502  # a different window was not recorded, so it behaves as unreachable
    assert any("/2021-12-" in u for u in recorded)


def test_query_asks_for_pa_lead_and_copper_in_the_window():
    from datetime import date
    url = pa_violations.violation_url(date(2025, 12, 11), 0, 499)
    assert "PWSID/BEGINNING/PA" in url and "CONTAMINANT_CODE/5000" in url
    assert "COMPL_PER_BEGIN_DATE/%3E/2025-12-10" in url and url.endswith("rows/0:499/JSON")


def test_paging_collects_every_page(monkeypatch):
    from datetime import date
    start = date(2025, 12, 11)
    full = json.loads(REC[pa_violations.violation_url(start, 0, 499)])
    monkeypatch.setattr(pa_violations, "PAGE", 10)

    def paged(url, ttl=None):
        m = re.search(r"/rows/(\d+):(\d+)/JSON$", url)
        if "VIOLATION/PWSID" in url and m:
            return json.dumps(full[int(m[1]):int(m[2]) + 1]), 0.0, False
        return REC[url], 0.0, False

    monkeypatch.setattr(http, "fetch_text", paged)
    rows, _ = pa_violations.fetch_violations(start)
    assert len(rows) == len(full) == 73


def test_unreachable_source_is_502_with_nothing_substituted(monkeypatch):
    monkeypatch.setattr(http, "fetch_text", lambda url, ttl=None: (_ for _ in ()).throw(http.SourceUnreachable("down")))
    r = _get("/api/lcri/pa/violations")
    assert r.status_code == 502 and "Nothing was substituted" in r.json()["detail"]


def test_counties_geojson():
    j = _get("/api/lcri/pa/counties").json()
    assert j["type"] == "FeatureCollection" and len(j["features"]) == 67
    assert {f["geometry"]["type"] for f in j["features"]} <= {"Polygon", "MultiPolygon"}
    assert "Census" in j["source"] and j["source_url"].startswith("https://tigerweb.geo.census.gov/")
    names = {f["properties"]["county"] for f in j["features"]}
    v = _get("/api/lcri/pa/violations").json()
    assert {c["county"] for c in v["counties"]} - {pa_violations.NO_COUNTY} <= names


def test_counties_refuses_a_wrong_shape(monkeypatch):
    body = json.loads(REC[pa_counties.query_url()])
    body["features"] = body["features"][:10]
    monkeypatch.setattr(http, "fetch_text", lambda url, ttl=None: (json.dumps(body), 0.0, False))
    assert _get("/api/lcri/pa/counties").status_code == 502


def test_headline_figures_and_their_provenance():
    j = _get("/api/lcri/pa/headline").json()
    assert j["unavailable"] == []
    by = {f["id"]: f for f in j["figures"]}
    assert by["pa_lcr_population_served"]["value"] == 47124
    assert by["pa_lcr_systems"]["value"] == 68 and by["pa_lcr_health_based_systems"]["value"] == 2
    assert by["norfolk_unknown_share"]["value"] == 14.5
    assert (by["norfolk_unknown_share"]["unknown_lines"], by["norfolk_unknown_share"]["total_lines"]) == (10314, 71279)
    for f in j["figures"]:
        assert {"id", "value", "unit", "label", "source", "source_url", "as_of", "kind", "caveat"} <= set(f)
        assert f["kind"] in ("computed_live", "published") and f["source_url"].startswith("https://") and f["caveat"]
    assert {f["kind"] for f in j["figures"]} == {"computed_live", "published"}
    assert "safe" not in json.dumps(j).lower()


def test_headline_violation_figures_never_read_as_illness():
    for f in _get("/api/lcri/pa/headline").json()["figures"]:
        if f["id"].startswith("pa_lcr_"):
            assert "not a count of illness or deaths" in f["caveat"]


def test_published_figures_record_their_definition_and_location():
    pub = [f for f in _get("/api/lcri/pa/headline").json()["figures"] if f["kind"] == "published"]
    assert {f["id"] for f in pub} == {"epa_pa_projected_lead_service_lines", "epa_pa_reported_lead_service_lines",
                                      "epa_us_projected_lead_service_lines", "pa_doh_children_confirmed_ebll_under_6"}
    by = {f["id"]: f for f in pub}
    assert by["epa_pa_projected_lead_service_lines"]["value"] == 662717
    assert by["pa_doh_children_confirmed_ebll_under_6"]["value"] == 7840
    assert "3.5" in by["pa_doh_children_confirmed_ebll_under_6"]["caveat"]
    assert all(f["location"] and f["as_of"] == "2023" for f in pub)


def test_headline_omits_what_it_cannot_fetch_and_says_so(monkeypatch):
    def only_norfolk(url, ttl=None):
        if "data.epa.gov" in url:
            raise http.SourceUnreachable("down")
        return REC[url], 0.0, False

    monkeypatch.setattr(http, "fetch_text", only_norfolk)
    j = _get("/api/lcri/pa/headline").json()
    assert [u["id"] for u in j["unavailable"]] == ["pa_lcr_*"]
    ids = {f["id"] for f in j["figures"]}
    assert "pa_lcr_systems" not in ids and "norfolk_unknown_share" in ids and "epa_pa_projected_lead_service_lines" in ids


def test_headline_module_is_the_only_place_published_numbers_live():
    src = (Path(headline.__file__)).read_text(encoding="utf-8")
    assert "662717" not in src and "7840" not in src
