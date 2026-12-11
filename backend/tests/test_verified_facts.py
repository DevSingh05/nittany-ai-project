import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "app" / "data" / "verified_expansion_facts.json"
KEYS = {
    "id", "claim", "status", "finding", "figure", "unit",
    "as_of", "source_title", "source_url", "quote", "notes",
}
STATUSES = {"verified", "partly", "unverified", "contradicted"}


def load():
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_json_is_valid_array_with_unique_ids():
    facts = load()
    assert isinstance(facts, list) and facts
    ids = [f["id"] for f in facts]
    assert len(ids) == len(set(ids))
    for f in facts:
        assert set(f) == KEYS
        assert f["status"] in STATUSES


def test_verified_items_have_source_and_quote():
    for f in load():
        if f["status"] == "verified":
            assert f["source_url"].startswith("https://"), f["id"]
            assert f["quote"].strip(), f["id"]
