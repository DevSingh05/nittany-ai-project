"""GET /api/lcri/rules and the `inputs` object on compliance findings."""
import json
from datetime import date

from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.engine import evaluate, validation_sample_size
from lcri_ready.engine import rules as R
from lcri_ready.model import make_synthetic_inventory
from lcri_ready.schemas import Finding

client = TestClient(app)
OLD_FINDING_FIELDS = {"rule_id", "title", "status", "due_date", "detail", "citation", "source_url", "verified", "action"}


def test_rules_endpoint_matches_the_loaded_table():
    j = client.get("/api/lcri/rules").json()
    assert [r["rule_id"] for r in j["rules"]] == [r.rule_id for r in R.RULES]
    for got, rule in zip(j["rules"], R.RULES):
        assert got["title"] == rule.title and got["citation"] == rule.citation
        assert got["source_url"] == rule.source_url and got["source_url"].startswith("https://")
        assert got["verified"] is rule.verified and got["note"] == rule.note
        assert got["date_checked"] == rule.date_checked.isoformat()
        assert got["due_date"] == (rule.due_date.isoformat() if rule.due_date else None)
    assert j["dates"]["compliance_date"]["date"] == R.COMPLIANCE_DATE.isoformat()
    assert j["constants"]["lead_ban_year"]["value"] == R.LEAD_BAN_YEAR
    assert j["date_checked"] == R.CHECKED.isoformat()


def test_rules_endpoint_follows_the_rules_file_not_hardcoded_text(tmp_path, monkeypatch):
    raw = json.loads(R.DEFAULT_PATH.read_text(encoding="utf-8"))
    raw["rules"][0]["title"] = "A title that exists only in this test"
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    monkeypatch.setenv("LCRI_RULES_PATH", str(p))
    assert client.get("/api/lcri/rules").json()["rules"][0]["title"] == "A title that exists only in this test"


def _report(n=300, seed=5, as_of=date(2027, 6, 1)):
    inv, _ = make_synthetic_inventory(n, seed)
    return inv, evaluate(inv, as_of)


def test_every_finding_has_inputs_and_keeps_its_old_fields():
    inv, rep = _report()
    for f in rep.findings:
        assert OLD_FINDING_FIELDS <= set(f.model_dump())
        i = f.inputs
        assert i is not None
        assert i["as_of"] == "2027-06-01" and i["rule_verified"] is f.verified
        assert i["counts"] == rep.counts
        assert i["replacement_pool"] == rep.counts["lead"] + rep.counts["grr"] + rep.counts["unknown"]
        assert i["due_date"] == (f.due_date.isoformat() if f.due_date else None)
        if f.due_date:
            assert i["days_remaining"] == (f.due_date - date(2027, 6, 1)).days
        else:
            assert i["days_remaining"] is None


def test_overdue_has_negative_days_remaining():
    _, rep = _report(as_of=date(2040, 1, 1))
    overdue = [f for f in rep.findings if f.status.value == "overdue"]
    assert overdue and all(f.inputs["days_remaining"] < 0 for f in overdue)


def test_rule_specific_inputs_match_the_engine():
    inv, rep = _report()
    by = {f.rule_id: f for f in rep.findings}
    v = by["LCRI-INV-VALIDATION"].inputs
    assert v["minimum_validations"] == validation_sample_size(v["validation_pool"])
    u = by["LCRI-INV-UNKNOWN"].inputs
    assert u["unknown_lines"] == rep.counts["unknown"] and u["percent_unknown"] == rep.percent_unknown
    schools = R.RULES_BY_ID["LCRI-SCHOOLS"]
    verified = R.Rule(**{**schools.__dict__, "verified": True})
    f = evaluate(inv, date(2027, 6, 1), rules=[verified]).findings[0]
    assert f.inputs["flagged_lines"] == sum(ln.is_school_or_childcare for ln in inv.lines)
    assert by["LCRI-SCHOOLS"].inputs["rule_verified"] is False


def test_unverified_rule_inputs_say_why():
    inv, _ = _report()
    rule = R.Rule(rule_id="LCRI-X", title="t", citation="c", source_url="https://example.org", verified=False)
    f = evaluate(inv, date(2027, 6, 1), rules=[rule]).findings[0]
    assert f.status.value == "unverified_rule" and f.inputs["rule_verified"] is False
    assert "primary source" in f.inputs["reason"]


def test_inputs_reach_the_api_and_old_findings_still_validate():
    inv, _ = _report(60)
    j = client.post("/api/lcri/compliance", json={"inventory": inv.model_dump(mode="json"), "as_of": "2027-06-01"}).json()
    assert all("inputs" in f and f["inputs"]["as_of"] == "2027-06-01" for f in j["report"]["findings"])
    old = {k: v for k, v in j["report"]["findings"][0].items() if k != "inputs"}
    assert Finding.model_validate(old).inputs is None
