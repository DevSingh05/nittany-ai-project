"""Real-data evaluation. Uses the recorded Norfolk fixture and the shipped model. No network."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.data import datasets, http
from lcri_ready.data.loaders.socrata import map_rows
from lcri_ready.model import realeval as R
from lcri_ready.schemas import Material

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(autouse=True)
def _isolated_cache(tmp_path, monkeypatch):
    """The evaluation result is also cached on disk. Keep every test off the real cache folder."""
    monkeypatch.setenv("LCRI_CACHE_DIR", str(tmp_path))


def _rows():
    return json.loads((FIX / "norfolk_rows_40.json").read_text(encoding="utf-8"))


def _lines():
    return map_rows(_rows(), datasets.get_dataset(R.DATASET_ID))[0]


def test_label_is_worst_of_two_sides_and_unknown_is_unlabelled():
    ln = _lines()[0]

    def mk(u, c):
        return ln.model_copy(update={"utility_side": u, "customer_side": c})

    assert R.label(mk(Material.NON_LEAD, Material.LEAD)) == 1
    assert R.label(mk(Material.NON_LEAD, Material.GRR)) == 1
    assert R.label(mk(Material.NON_LEAD, Material.NON_LEAD)) == 0
    assert R.label(mk(Material.UNKNOWN, Material.LEAD)) is None


def test_circular_bases_are_excluded_from_independent_scope():
    flags = {R._bases(ln): R.is_independent(ln) for ln in _lines()}
    assert flags[("Predictive Model", "Predictive Model")] is False
    assert flags[("Installation date after lead ban", "Installation date after lead ban")] is False
    assert flags[("Field Inspection", "Field Inspection")] is True


def test_hidden_line_has_no_material():
    h = R._hidden(_lines()[0])
    assert h.utility_side == Material.UNKNOWN and h.customer_side == Material.UNKNOWN


def test_evaluate_lines_shape_and_determinism(monkeypatch):
    monkeypatch.setattr(R, "N_BOOT", 20)
    a = R.evaluate_lines(_lines(), seed=3)
    b = R.evaluate_lines(_lines(), seed=3)
    assert a == b
    assert a["n_lines"] == 40 and a["n_known"] <= 40
    assert set(a["metrics"]) == {"model", "oldest_first", "random"}
    assert "synthetic_transfer" in a["metrics"]["model"]
    assert "note" in a["metrics"]["model"]["retrained_real"]  # 40 rows is below the retrain minimum


def test_metrics_perfect_and_reversed_ranking():
    y = np.array([1, 1, 0, 0, 0, 0, 0, 0, 0, 0])
    tie = np.zeros(10)
    s = np.array([9, 8, 1, 1, 1, 1, 1, 1, 1, 1.0])
    good, bad = R._metrics(y, s, tie), R._metrics(y, -s, tie)
    assert good["auc"] == 1.0 and good["precision_top_20"] == 1.0
    assert bad["auc"] == 0.0 and bad["precision_top_20"] == 0.0


def test_street_holdout_never_shares_a_street():
    streets = [f"s{i % 7}" for i in range(50)]
    held = R._street_holdout(streets, np.random.default_rng(1))
    assert {s for s, h in zip(streets, held) if h}.isdisjoint({s for s, h in zip(streets, held) if not h})


def test_fit_real_handles_blank_year_built_and_is_seeded():
    base = _lines()
    lines = [ln.model_copy(update={"line_id": f"{ln.line_id}-{k}", "address": f"{k % 9} Elm St"})
             for k in range(8) for ln in base]
    y = np.array([i % 5 == 0 for i in range(len(lines))], dtype=int)
    s1 = R._model_scores(R.fit_real(lines, y, 5), lines)
    s2 = R._model_scores(R.fit_real(lines, y, 5), lines)
    assert np.allclose(s1, s2) and s1.shape == (len(lines),)


def test_endpoint_returns_contract_and_caches(monkeypatch):
    monkeypatch.setattr(R, "N_BOOT", 10)
    monkeypatch.setattr(R, "_CACHE", {})
    calls = []

    def fake_compute():
        calls.append(1)
        return {"basis": R.BASIS, "dataset": R.DATASET_ID, **R.evaluate_lines(_lines(), seed=3),
                "caveats": R.CAVEATS, "as_of": date(2026, 12, 11).isoformat()}

    monkeypatch.setattr(R, "compute", fake_compute)
    c = TestClient(app)
    j = c.get("/api/lcri/evaluation").json()
    for k in ("basis", "n_lines", "n_known", "splits", "metrics", "ci", "caveats", "as_of"):
        assert k in j
    assert any("not a verified test" in x for x in j["caveats"])
    c.get("/api/lcri/evaluation")
    assert len(calls) == 1  # cached after the first call


def test_endpoint_is_502_when_source_unreachable(monkeypatch):
    monkeypatch.setattr(R, "_CACHE", {})

    def boom():
        raise http.SourceUnreachable("no cache")

    monkeypatch.setattr(R, "compute", boom)
    assert TestClient(app).get("/api/lcri/evaluation").status_code == 502


def test_compute_uses_passed_rows_not_network(monkeypatch):
    monkeypatch.setattr(R, "N_BOOT", 10)

    def no_net(*a, **k):
        raise AssertionError("network")

    monkeypatch.setattr(http, "fetch_text", no_net)
    out = R.compute(rows=_rows())
    assert out["n_lines"] == 40 and out["dataset"] == R.DATASET_ID
