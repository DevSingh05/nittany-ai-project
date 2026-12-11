"""Area fairness check. Lines are built from the recorded Norfolk fixture rows with shifted coordinates. No network."""
from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.data import datasets
from lcri_ready.data.loaders.socrata import map_rows
from lcri_ready.model import fairness as F
from lcri_ready.schemas import Material

FIX = Path(__file__).parent / "fixtures"


def _rows():
    return json.loads((FIX / "norfolk_rows_geo_40.json").read_text(encoding="utf-8"))


def _base():
    return map_rows(_rows(), datasets.get_dataset(F.DATASET_ID))[0]


def _grid(unknown_in_east: bool):
    """900 lines in three west to east columns. West and middle hold unknown lines. East does so only if asked."""
    base = _base()
    out = []
    for i in range(900):
        col = i // 300
        use_unknown = (i % 4 == 0) and (col < 2 or unknown_in_east)
        side = Material.UNKNOWN if use_unknown else Material.NON_LEAD
        out.append(base[i % len(base)].model_copy(update={
            "utility_side": side, "customer_side": side, "line_id": f"L{i}",
            "lat": 36.8 + (i % 30) * 0.001, "lon": -76.4 + col * 0.05 + (i % 7) * 0.001}))
    return out


def test_wilson_interval_is_sane():
    lo, hi = F.wilson(50, 100)
    assert lo < 0.5 < hi and 0.39 < lo < 0.41 and 0.59 < hi < 0.61
    assert F.wilson(0, 0) is None and F.wilson(0, 50)[0] == 0.0


def test_a_band_with_no_unknown_lines_is_flagged_as_differing():
    res = F.evaluate_lines(_grid(unknown_in_east=False), {})
    we = next(a for a in res["axes"] if a["axis"] == "west to east")
    east = next(b for b in we["bands"] if b["band"] == "east")
    assert east["n_unknown"] == 0 and east["unknown_share"] == 0.0
    assert we["gaps"]["unknown_share"]["differs"] is True
    assert "west to east: unknown_share" in res["flagged"]


def test_equal_bands_are_not_flagged():
    res = F.evaluate_lines(_grid(unknown_in_east=True), {})
    we = next(a for a in res["axes"] if a["axis"] == "west to east")
    assert we["gaps"]["unknown_share"]["differs"] is False


def test_top_tier_share_counts_only_scored_unknown_lines():
    lines = _grid(unknown_in_east=True)
    unknown_ids = [ln.line_id for ln in lines if ln.utility_side == Material.UNKNOWN]
    tiers = {i: F.TOP_TIER for i in unknown_ids[: len(unknown_ids) // 2]}
    res = F.evaluate_lines(lines, tiers)
    assert sum(b["n_top_tier"] for b in res["axes"][0]["bands"]) == len(tiers)


def test_too_few_lines_gives_a_note_not_numbers():
    res = F.evaluate_lines(_base(), {})
    assert res["axes"] == [] and "Too few" in res["note"]


def test_route_says_demographic_fairness_was_not_tested(monkeypatch):
    rows = _rows()
    real = F.compute
    monkeypatch.setattr(F, "_score_unknown", lambda lines: {})
    monkeypatch.setattr(F, "_CACHE", {})
    monkeypatch.setattr(F, "compute", lambda: real(rows))
    r = TestClient(app).get("/api/lcri/fairness").json()
    assert r["demographic_fairness"]["tested"] is False and "no fields about residents" in r["demographic_fairness"]["reason"]
    assert any("never be used to skip" in m for m in r["misuse_plan"])
    text = json.dumps(r).lower()
    assert "shap" not in text and "—" not in text and ";" not in text
