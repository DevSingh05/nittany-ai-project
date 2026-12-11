"""Static checks on the web UI. No browser needed."""
import json
import re
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
RAW = (WEB / "content.json").read_text(encoding="utf8")
CONTENT = json.loads(RAW)
HTML = (WEB / "index.html").read_text(encoding="utf8")
JS = (WEB / "app.js").read_text(encoding="utf8")
ART = ["hero", "drop", "pipe-section", "house-line", "school", "magnifier", "calendar", "checklist",
       "empty-state", "shield-check"]


def has(path: str) -> bool:
    node = CONTENT
    for part in path.split("."):
        if isinstance(node, list):
            if not part.isdigit() or int(part) >= len(node):
                return False
            node = node[int(part)]
        elif isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return False
    return True


def test_html_content_keys_exist():
    keys = re.findall(r'data-c="([^"]+)"', HTML)
    assert keys
    assert [k for k in keys if not has(k)] == []


def test_js_content_keys_exist():
    keys = set(re.findall(r'\bt\("([a-z_]+(?:\.[a-z_0-9]+)+)"\s*[,)]', JS))
    # dynamic keys are built as prefix + enum value, so check each enum value exists
    for tier in ("tier_1_inspect_first", "tier_2_inspect_soon", "tier_3_standard_monitoring"):
        assert has(f"tiers.{tier}.label")
    for st in ("met", "due", "overdue", "not_applicable", "needs_info", "unverified_rule"):
        assert has(f"status.{st}.label")
    for k in ("lead", "grr", "non_lead", "unknown"):
        assert has(f"map.mark_{k}") and has(f"inventory.cats.{k}")
    for k in ("synthetic", "public_record", "system_supplied"):
        assert has(f"provenance.{k}")
    assert keys
    assert sorted(k for k in keys if not has(k)) == []


def test_html_art_references_use_known_names():
    names = re.findall(r'data-art="([^"]+)"', HTML)
    assert names and set(names) <= set(ART)


def test_never_labels_a_line_safe():
    text = (RAW + HTML).lower()
    text = text.replace("never labelled safe", "").replace("ever labelled safe", "")
    assert not re.search(r"\bsafe\b", text)


def test_no_demo_stub_badge_and_no_innerhtml():
    assert "DEMO STUB" not in HTML and "stub-badge" not in HTML
    assert "innerHTML" not in JS


def test_copy_style_rules():
    for ch in (";", "—", "–"):
        assert ch not in RAW
    assert all(ord(c) < 128 for c in RAW)


def test_banner_texts_present():
    assert CONTENT["banner"]["synthetic"] == "Synthetic demo data. Not a real water system."
    assert "{source}" in CONTENT["banner"]["real"] and "{time}" in CONTENT["banner"]["real"]
    assert CONTENT["banner"]["real_caveat"]


def test_lookup_copy_and_wording_rules():
    assert not re.search(r"\bshap\b", RAW.lower())
    assert CONTENT["lookup"]["not_found"].startswith("This address is not in the inventory we loaded.")
    assert "not a water test" in CONTENT["lookup"]["not_a_test"]
    assert CONTENT["urgency"]["deadline_iso"] == "2027-11-01"
    assert "141.92(d)" in CONTENT["urgency"]["cite"] and "141.84" in CONTENT["urgency"]["cite"]
    assert CONTENT["lookup"]["epa_url"].startswith("https://www.epa.gov/")
    for k in ("lead", "grr", "non_lead", "unknown"):
        assert has(f"lookup.record.{k}") and has(f"lookup.record_help.{k}")
