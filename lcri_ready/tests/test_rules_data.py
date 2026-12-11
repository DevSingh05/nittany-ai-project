"""rules.json is the single source of regulatory data. Prove nothing is secretly baked into code."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

from lcri_ready.engine import rules as R

JSON_PATH = R.DEFAULT_PATH
REPO = Path(__file__).resolve().parents[2]


def _raw() -> dict:
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def _write(tmp_path, raw) -> Path:
    p = tmp_path / "rules.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    return p


def test_every_verified_rule_has_citation_and_source_url():
    for r in R.load_rules().rules:
        if r.verified:
            assert r.citation.strip() and r.source_url.startswith("https://"), r.rule_id


def test_loader_rejects_a_verified_rule_without_citation(tmp_path):
    raw = _raw()
    raw["rules"][0]["citation"] = ""
    with pytest.raises(R.RulesFileError):
        R.load_rules(_write(tmp_path, raw))


@pytest.mark.parametrize("mutate,needle", [
    (lambda d: d["rules"][0].update(due="no_such_date"), "unknown due date"),
    (lambda d: d["rules"][0].update(source="nope"), "unknown source"),
    (lambda d: d["rules"][0].pop("source"), "exactly one of"),
    (lambda d: d["rules"].append(dict(d["rules"][0])), "duplicate rule_id"),
    (lambda d: d["dates"]["replacement_deadline"].update(date="2036-12-31"), "program year definition"),
    (lambda d: d["dates"].pop("compliance_date"), "compliance_date"),
    (lambda d: d["validation_sample"]["table"].reverse(), "increasing"),
    (lambda d: d.update(surprise=1), "surprise"),
])
def test_malformed_files_fail_loudly(tmp_path, mutate, needle):
    raw = _raw()
    mutate(raw)
    with pytest.raises(R.RulesFileError, match=needle):
        R.load_rules(_write(tmp_path, raw))


def test_unreadable_or_non_json_file_fails(tmp_path):
    bad = tmp_path / "x.json"
    bad.write_text("{not json", encoding="utf-8")
    with pytest.raises(R.RulesFileError):
        R.load_rules(bad)
    with pytest.raises(R.RulesFileError):
        R.load_rules(tmp_path / "missing.json")


_PROBE = """
import json, sys
from datetime import date
from lcri_ready.engine import evaluate, validation_sample_size
from lcri_ready.schemas import Inventory, Material, Provenance, ServiceLine, WaterSystem
lines = [ServiceLine(line_id=f"A{i}", address="1 X St", utility_side=Material.LEAD, customer_side=Material.UNKNOWN,
                     install_year=1920) for i in range(5)]
inv = Inventory(system=WaterSystem(pws_id="PA1", name="T", population_served=100, provenance=Provenance.SYNTHETIC), lines=lines)
rep = evaluate(inv, date(2027, 11, 15))
print(json.dumps({"f": {f.rule_id: [f.status.value, str(f.due_date)] for f in rep.findings},
                  "sizes": [validation_sample_size(n) for n in (100, 1000, 1800, 5000, 60000)]}))
"""


def _run_probe(rules_path: Path | None) -> dict:
    import os
    env = dict(os.environ)
    env.pop("LCRI_RULES_PATH", None)
    if rules_path:
        env["LCRI_RULES_PATH"] = str(rules_path)
    out = subprocess.run([sys.executable, "-c", _PROBE], cwd=REPO, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_editing_the_json_changes_engine_output(tmp_path):
    base = _run_probe(None)
    assert base["f"]["LCRI-PLAN"][0] == "overdue" and base["f"]["LCRI-PLAN"][1] == "2027-11-01"
    raw = _raw()
    raw["dates"]["compliance_date"]["date"] = "2028-06-01"  # edit one date in the data file only
    raw["validation_sample"]["table"][0]["count"] = 300
    raw["validation_sample"]["small_pool_fraction"] = 0.5
    changed = _run_probe(_write(tmp_path, raw))
    assert changed["f"]["LCRI-PLAN"][1] == "2028-06-01"
    assert changed["f"]["LCRI-PLAN"][0] != base["f"]["LCRI-PLAN"][0]
    assert base["sizes"][0] == 20 and changed["sizes"][0] == 50  # small pool fraction
    assert base["sizes"][2] == 322 and changed["sizes"][2] == 300  # table row


def test_flipping_verified_in_json_stops_decisions(tmp_path):
    raw = _raw()
    for r in raw["rules"]:
        if r["rule_id"] == "LCRI-PLAN":
            r["verified"] = False
    changed = _run_probe(_write(tmp_path, raw))
    assert changed["f"]["LCRI-PLAN"][0] == "unverified_rule"


def test_no_regulatory_dates_are_hardcoded_in_engine_code():
    import re
    for f in (Path(R.__file__), Path(R.__file__).with_name("__init__.py")):
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"date\(\s*20[2-4]\d", text.replace("date(2026, 12, 11)", "")), f.name
