"""Real-data model. Uses a recorded Norfolk fixture (independent-basis rows only). No network."""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.data import datasets
from lcri_ready.data.loaders.socrata import map_rows
from lcri_ready.model import features as F
from lcri_ready.model import real_train as T
from lcri_ready.model import realeval as R
from lcri_ready.schemas import Inventory, Material, Provenance, WaterSystem

FIX = Path(__file__).parent / "fixtures" / "norfolk_rows_train_1400.json"


@pytest.fixture(scope="module")
def lines():
    rows = json.loads(FIX.read_text(encoding="utf-8"))
    return map_rows(rows, datasets.get_dataset(R.DATASET_ID))[0]


@pytest.fixture(scope="module")
def result(lines):
    return T.run(lines, n_boot=30)


def _labels(lines):
    return np.array([R.label(ln) for ln in lines])


def test_features_never_use_the_rows_own_street(lines):
    y = _labels(lines)
    ref = T.make_ref(lines, y)
    street = F.street_of(lines[0].address)
    same = [i for i, ln in enumerate(lines) if F.street_of(ln.address) == street]
    only_same = T.make_ref([lines[i] for i in same], y[same])
    X = T.build([lines[0]], only_same)
    j = T.FEATURES.index("rate_k25")
    assert X[0, j] == pytest.approx(only_same.prior)  # nothing but its own street in the reference, so only the prior
    assert np.isnan(X[0, T.FEATURES.index("nn_lead_km")])
    assert ref.y.shape[0] == len(lines)


def test_features_do_not_change_when_own_street_labels_change(lines):
    y = _labels(lines)
    street = F.street_of(lines[5].address)
    flip = np.array([F.street_of(ln.address) == street for ln in lines])
    y2 = y.copy()
    y2[flip] = 1 - y2[flip]
    a = T.build([lines[5]], T.make_ref([ln for ln, f in zip(lines, flip) if not f], y[~flip]))
    b = T.build([lines[5]], T.make_ref([ln for ln, f in zip(lines, flip) if not f], y2[~flip]))
    assert np.array_equal(a, b, equal_nan=True)
    # and inside one reference that holds the street, flipping its labels leaves this line's features unchanged
    r1, r2 = T.make_ref(lines, y), T.make_ref(lines, y2)
    assert T.build([lines[5]], r1)[0, T.FEATURES.index("dist_k25")] == pytest.approx(
        T.build([lines[5]], r2)[0, T.FEATURES.index("dist_k25")])


def test_split_is_by_street_and_deterministic(lines):
    a, b = T.split_streets(lines), T.split_streets(lines)
    assert np.array_equal(a, b) and 0 < a.sum() < len(lines)
    test_streets = {F.street_of(ln.address) for ln, m in zip(lines, a) if m}
    train_streets = {F.street_of(ln.address) for ln, m in zip(lines, a) if not m}
    assert not test_streets & train_streets


def test_tuning_ignores_test_street_labels(lines):
    """Flip every label on the test streets. Tuning on train streets must give the same answer."""
    mask = T.split_streets(lines)
    flipped = []
    for ln, m in zip(lines, mask):
        if m:
            side = Material.NON_LEAD if R.label(ln) == 1 else Material.LEAD
            ln = ln.model_copy(update={"utility_side": side, "customer_side": side})
        flipped.append(ln)
    assert T.tune_only(lines) == T.tune_only(flipped)


def test_run_is_deterministic_and_reports_both_scopes(lines, result):
    again = T.run(lines, n_boot=30)
    assert again == result
    assert set(result["scopes"]) == {"independent_basis", "all_known"}
    assert result["tuning"]["chosen"] in T.CANDIDATES and result["tuning"]["calibrator"] in ("isotonic", "platt")
    s = result["scopes"]["independent_basis"]
    assert {"tuned_real", "oldest_first", "random"} <= set(s["metrics"])
    assert {"auc", "precision_top_10", "precision_top_20", "brier"} <= set(s["metrics"]["tuned_real"])
    assert len(s["ci"]["tuned_real"]["auc"]) == 2 and s["reliability"]
    assert "beats_oldest_first" in s  # reported either way, never assumed


def test_too_few_lines_is_reported_not_faked(lines):
    r = T.run(lines[:50])
    assert "note" in r and "scopes" not in r


def test_bundle_scores_only_norfolk_and_names_the_model(lines, tmp_path, monkeypatch):
    path = tmp_path / "m.joblib"
    out = T.run(lines, n_boot=10, save_to=path)
    assert out["saved"]["bytes"] < 5_000_000
    monkeypatch.setattr(T, "model_path", lambda: path)
    T._LOADED.clear()
    hidden = [ln.model_copy(update={"utility_side": Material.UNKNOWN, "customer_side": Material.UNKNOWN}) for ln in lines[:60]]
    sysm = WaterSystem(pws_id="VA3710100", name="NORFOLK", county="Norfolk", population_served=1, provenance=Provenance.PUBLIC_RECORD)
    inv = Inventory(system=sysm, lines=hidden)
    assert T.applies(inv)
    scores = T.score(inv)
    assert len(scores) == 60 and all(0 < s.p_lead < 1 for s in scores)
    assert "Norfolk specific" in scores[0].caveat
    assert "safe" not in scores[0].caveat.lower().replace("not a finding", "")
    other = Inventory(system=sysm.model_copy(update={"pws_id": "PA1234567"}), lines=hidden)
    assert not T.applies(other)
    synth = Inventory(system=sysm.model_copy(update={"provenance": Provenance.SYNTHETIC}), lines=hidden)
    assert not T.applies(synth)

    client = TestClient(app)
    from lcri_ready.api import adapters
    assert adapters.run_score(inv)[0].caveat.startswith("A ranking for inspection")
    body = client.post("/api/lcri/risk", content=inv.model_dump_json(), headers={"content-type": "application/json"}).json()
    assert body["model"] == "norfolk_real_labels" and "Norfolk specific" in body["model_basis"]
    body2 = client.post("/api/lcri/risk", content=other.model_dump_json(), headers={"content-type": "application/json"}).json()
    assert body2["model"] == "synthetic"


def test_evaluation_uses_disk_cache_with_ttl(tmp_path, monkeypatch):
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(R, "_CACHE", {})
    monkeypatch.setattr(R, "_STATE", {"status": "idle", "started_at": None, "error": None})
    client = TestClient(app)
    assert R.peek() is None
    R._disk_write({"basis": "recorded", "marker": 1})
    got = client.get("/api/lcri/evaluation").json()
    assert got["marker"] == 1 and got["evaluation_status"] == "ready"
    # an expired file is not served
    monkeypatch.setattr(R, "_CACHE", {})
    p = R._disk_path()
    doc = json.loads(p.read_text(encoding="utf-8"))
    doc["computed_at"] = time.time() - 10 * 24 * 3600
    p.write_text(json.dumps(doc), encoding="utf-8")
    assert R.peek() is None


def test_evaluation_answers_202_while_computing(tmp_path, monkeypatch):
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(R, "_CACHE", {})
    monkeypatch.setattr(R, "_STATE", {"status": "computing", "started_at": 1.0, "error": None})
    r = TestClient(app).get("/api/lcri/evaluation")
    assert r.status_code == 202 and r.json()["evaluation_status"] == "computing"
