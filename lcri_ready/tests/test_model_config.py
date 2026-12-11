"""model/config.json holds every generator assumption, tier threshold, widening amount and hyperparameter."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from lcri_ready import model
from lcri_ready.model import config as C

REPO = Path(__file__).resolve().parents[2]


def _raw() -> dict:
    return json.loads(C.DEFAULT_PATH.read_text(encoding="utf-8"))


def test_every_value_has_basis_and_note():
    for section in _raw().values():
        for name, p in section.items():
            assert p["basis"] in ("assumed", "sourced") and len(p["note"]) >= 10, name


def test_only_the_ban_year_is_sourced():
    sourced = [n for sec in _raw().values() for n, p in sec.items() if p["basis"] == "sourced"]
    assert sourced == ["lead_ban_year"]


def test_code_reads_the_config():
    c = C.cfg()
    assert model.TIER1_P == c.scoring.tier1_p.value and model.TIER2_P == c.scoring.tier2_p.value
    assert model.WIDEN["install_year"] == c.scoring.widen_install_year.value


@pytest.mark.parametrize("mutate,needle", [
    (lambda d: d["scoring"]["tier1_p"].update(value=0.1), "tier2_p"),
    (lambda d: d["generator"]["n_streets"].update(value=999), "n_streets"),
    (lambda d: d["generator"]["lead_ban_year"].pop("note"), "note"),
    (lambda d: d["training"]["n_members"].update(value="many"), "n_members"),
    (lambda d: d["training"].update(extra_knob={"value": 1, "basis": "assumed", "note": "unexpected extra"}), "extra_knob"),
])
def test_malformed_config_fails_loudly(tmp_path, mutate, needle):
    raw = _raw()
    mutate(raw)
    p = tmp_path / "config.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(C.ConfigFileError, match=needle):
        C.load_config(p)


def test_editing_config_changes_generated_data(tmp_path):
    probe = ("import json;from lcri_ready.model.synthetic import make_synthetic_inventory as m;"
             "inv,t=m(500,1);print(json.dumps({'lead':sum(t.values()),'verified':sum(l.verified for l in inv.lines)}))")
    import os
    def run(path):
        env = dict(os.environ)
        env.pop("LCRI_MODEL_CONFIG", None)
        if path:
            env["LCRI_MODEL_CONFIG"] = str(path)
        out = subprocess.run([sys.executable, "-c", probe], cwd=REPO, env=env, capture_output=True, text=True)
        assert out.returncode == 0, out.stderr
        return json.loads(out.stdout)

    raw = _raw()
    raw["generator"]["verify_base_logit"]["value"] = 3.0
    p = tmp_path / "c.json"
    p.write_text(json.dumps(raw), encoding="utf-8")
    assert run(p)["verified"] > run(None)["verified"]


def test_no_generator_or_tier_numbers_left_in_code():
    for name in ("synthetic.py", "train.py", "__init__.py"):
        text = (Path(model.__file__).parent / name).read_text(encoding="utf-8")
        assert not re.search(r"^[A-Z_]+ *= *[0-9.]+ *(#.*)?$", text, re.M), name
