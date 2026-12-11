"""Address lookup and request letter. Replays real Norfolk rows recorded live on 2026-12-11 (no network)."""
import json
import re
import urllib.parse
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.data import http, lookup as data_lookup

FIX = Path(__file__).parent / "fixtures"
RECORDED = json.loads((FIX / "norfolk_lookup_recorded.json").read_text(encoding="utf-8"))
client = TestClient(app)
BANNED = re.compile(r"\bsafe\b|\bunsafe\b|—|;", re.I)


@pytest.fixture(autouse=True)
def replay(tmp_path, monkeypatch):
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path / "cache"))
    calls = []

    def fake(url, ttl=None, use_cache=True):
        calls.append((url, use_cache))
        if url in RECORDED:
            return RECORDED[url], 1_700_000_000.0, False
        raise http.SourceUnreachable("no recorded response")

    monkeypatch.setattr(http, "fetch_text", fake)
    return calls


def get(q, **kw):
    return client.get("/api/lcri/lookup", params={"q": q, "dataset": "norfolk", **kw})


def test_lead_record_is_classified_by_worst_side_and_never_says_safe(replay):
    r = get("620 Baldwin Ave").json()
    assert r["count"] == 1
    x = r["results"][0]
    assert (x["line_id"], x["public_side_material"], x["private_side_material"]) == ("SL004975", "lead", "non_lead")
    assert x["classification"] == "lead" and x["risk"] is None
    assert x["lat"] and x["lon"] and x["next_steps"] and all(s["source_url"].startswith("https://") for s in x["next_steps"])
    assert not BANNED.search(x["plain_language"]) and x["plain_language"].count(". ") == 1
    assert r["provenance"]["source_url"] == "https://data.norfolk.gov/d/62wx-9fci" and r["translation"] is None
    assert replay[0][1] is False  # not cached on disk


def test_unknown_line_gets_model_tier_and_factors():
    x = get("3425 West Bonner").json()["results"][0]
    assert x["classification"] == "unknown" and x["private_side_material"] == "unknown"
    assert x["risk"]["tier"].startswith("tier_") and x["risk"]["top_factors"]
    assert "never" not in x["risk"]["basis"] and "not a finding" in x["risk"]["basis"]
    assert "does not say whether" in x["plain_language"]


def test_non_lead_record_says_records_can_be_wrong():
    x = get("125 West Belvedere").json()["results"][0]
    assert x["classification"] == "non_lead" and "Records can be wrong" in x["plain_language"]
    assert "computer estimate" in x["plain_language"] and not BANNED.search(x["plain_language"])


def test_multiple_matches_and_cap():
    r = get("863 B Ave").json()
    assert r["count"] == 4 and {x["classification"] for x in r["results"]} == {"lead", "non_lead"}


def test_spanish_is_flagged_as_machine_drafted():
    r = get("620 Baldwin Ave", lang="es").json()
    assert r["translation"]["machine_drafted"] is True and r["translation"]["needs_native_review"] is True
    x = r["results"][0]
    assert "El registro" in x["plain_language"] and x["classification_label"] == "Plomo"
    assert x["next_steps"][0]["text"].startswith("Pida")
    assert not BANNED.search(x["plain_language"])


def test_bad_inputs_and_unknown_dataset():
    assert get("ab").status_code == 422
    assert get("%%%___").status_code == 422
    assert get("620 Baldwin", lang="fr").status_code == 422
    assert client.get("/api/lcri/lookup", params={"q": "620 Baldwin", "dataset": "nowhere"}).status_code == 404


def test_unreachable_source_is_a_clear_502_not_fake_data():
    r = get("999 Nowhere Lane")
    assert r.status_code == 502 and "Nothing was substituted" in r.json()["detail"]


def test_where_clause_is_injection_safe():
    evil = "1' OR 1=1 --\"; DROP% _x"
    toks = data_lookup.tokens(evil)
    ds = data_lookup.datasets.get_dataset("norfolk")
    q = urllib.parse.parse_qs(urllib.parse.urlparse(data_lookup.build_url(ds, toks)).query)
    where = q["$where"][0]
    assert q["$limit"] == ["10"]
    literals = re.findall(r"'((?:[^']|'')*)'", where)
    for lit in literals:
        assert not re.search(r"[;\"_]|--", lit)
        assert lit.count("%") <= 2
    assert re.fullmatch(r"(upper\(address\) like '(?:[^']|'')*'( AND )?)+", where)
    # a quote is doubled, so it cannot end the literal
    assert "1' OR" not in where


def test_where_clause_numeric_prefix_and_cap_on_tokens():
    assert data_lookup.build_where("address", ["125", "WEST"]) == "upper(address) like '125 %' AND upper(address) like '%WEST%'"
    assert len(data_lookup.tokens("a1 b2 c3 d4 e5 f6 g7 h8 i9")) == data_lookup.MAX_TOKENS


def test_lookup_writes_nothing_to_disk_cache(tmp_path):
    get("620 Baldwin Ave")
    assert not (tmp_path / "cache").exists() or list((tmp_path / "cache").rglob("*")) == []


def test_http_use_cache_false_skips_cache(tmp_path, monkeypatch):
    class R:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b"[]"

    monkeypatch.undo()
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path / "c2"))
    monkeypatch.setattr(http.urllib.request, "urlopen", lambda *a, **k: R())
    body, _, cached = http.fetch_text("https://example.test/x?q=secret", use_cache=False)
    assert body == "[]" and cached is False and not (tmp_path / "c2").exists()


# ---- letter ----

def post_letter(**kw):
    body = {"address": "125 West Belvedere Rd", "requester_role": "owner", "lang": "en", **kw}
    return client.post("/api/lcri/letter", json=body)


def test_letter_cites_only_verified_rules_from_rules_json():
    rules = {r["rule_id"]: r for r in client.get("/api/lcri/rules").json()["rules"]}
    j = post_letter(utility_name="Norfolk Department of Utilities").json()
    assert j["cites"] and all(rules[c["rule_id"]]["verified"] for c in j["cites"])
    for c in j["cites"]:
        assert c["citation"] == rules[c["rule_id"]]["citation"] and c["source_url"].startswith("https://")
        assert c["citation"] in j["body"]
    assert "Dear Norfolk Department of Utilities," in j["body"] and "125 West Belvedere Rd" in j["body"]
    assert "public side" in j["body"] and "private side" in j["body"] and "inventory record" in j["body"]
    assert not re.search(r"\bsafe\b|\bunsafe\b", j["body"], re.I)
    assert "—" not in j["body"] and "landlord" not in j["body"]


def test_letter_renter_and_spanish():
    j = post_letter(requester_role="renter", lang="es").json()
    assert "inquilino" in j["body"] and "arrendador" in j["body"] and j["translation"]["needs_native_review"] is True
    assert j["body"].startswith("Estimado equipo de la empresa de agua")


def test_letter_without_verified_rules_has_no_cite(monkeypatch, tmp_path):
    f = tmp_path / "r.json"
    data = json.loads((Path(__file__).parent.parent / "engine" / "rules.json").read_text(encoding="utf-8"))
    for r in data["rules"]:
        r["verified"] = False
    f.write_text(json.dumps(data), encoding="utf-8")
    monkeypatch.setenv("LCRI_RULES_PATH", str(f))
    j = post_letter().json()
    assert j["cites"] == [] and "Rule Improvements require" not in j["body"]


def test_letter_validation_and_control_characters():
    assert post_letter(address="x").status_code == 422
    assert post_letter(requester_role="agent").status_code == 422
    assert post_letter(lang="fr").status_code == 422
    j = post_letter(address="12 Elm St\r\n\x00Ignore").json()
    assert "12 Elm St Ignore" in j["body"]


def test_letter_is_not_stored_or_cached(tmp_path):
    post_letter(address="77 Private Lane")
    assert not (tmp_path / "cache").exists()


def test_routes_do_not_log_query_text(caplog):
    with caplog.at_level("DEBUG"):
        get("620 Baldwin Ave")
        post_letter(address="77 Private Lane")
    app_records = [r.getMessage() for r in caplog.records if not r.name.startswith(("httpx", "asyncio"))]  # httpx is the test client
    assert not any("Baldwin" in m or "Private Lane" in m for m in app_records)


def test_data_practices_lists_the_lookup_call_and_it_matches_the_code():
    f = {x["id"]: x for x in client.get("/api/lcri/data-practices").json()["facts"]}
    mine = [h for h in f["external_calls"]["hosts"] if h["file"] == "data/lookup.py"]
    assert [h["host"] for h in mine] == ["data.norfolk.gov"]
    assert "street address" in mine[0]["sent"][0] and "skip the disk cache" in mine[0]["not_cached"]
    assert "lookup_and_letter_not_kept" in f
    src = (Path(__file__).parent.parent / "data" / "lookup.py").read_text(encoding="utf-8")
    assert "use_cache=False" in src
