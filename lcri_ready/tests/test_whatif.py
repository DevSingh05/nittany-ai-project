"""POST /api/lcri/whatif: the real model scores one hypothetical line and sweeps each model input."""
import json

from fastapi.testclient import TestClient

from lcri_ready.api.main import app
from lcri_ready.model import score
from lcri_ready.schemas import Inventory, Provenance, ServiceLine, WaterSystem

client = TestClient(app)
LINE = {"install_year": 1930, "year_built": 1925, "address": "12 Maple St"}


def _post(body):
    return client.post("/api/lcri/whatif", json=body)


def _pts(j, name):
    return [p["p_lead"] for p in j["sweep"][name]]


def test_shape_and_ranges():
    r = _post({"line": LINE})
    assert r.status_code == 200
    j = r.json()
    s = j["score"]
    assert 0 <= s["p_low"] <= s["p_lead"] <= s["p_high"] <= 1
    assert s["tier"] in {"tier_1_inspect_first", "tier_2_inspect_soon", "tier_3_standard_monitoring"}
    assert s["top_factors"] and {"feature", "contribution", "note"} <= set(s["top_factors"][0])
    assert set(j["sweep"]) == {"install_year", "year_built", "street_rate", "street_n"}
    for pts in j["sweep"].values():
        assert len(pts) >= 5
        for p in pts:
            assert set(p) == {"value", "p_lead", "p_low", "p_high"}
            assert 0 <= p["p_low"] <= p["p_lead"] <= p["p_high"] <= 1
        assert [p["value"] for p in pts] == sorted(p["value"] for p in pts)
    assert "synthetic" in j["basis"].lower() and "not a finding" in j["basis"].lower()


def test_deterministic():
    a = _post({"line": LINE, "context": {"street_rate": 0.4}}).json()
    b = _post({"line": LINE, "context": {"street_rate": 0.4}}).json()
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_uses_the_real_model_not_a_formula():
    inv = Inventory(system=WaterSystem(pws_id="X", name="n", population_served=1, provenance=Provenance.SYNTHETIC),
                    lines=[ServiceLine(line_id="whatif", **LINE)])
    real = score(inv)[0]
    got = _post({"line": LINE}).json()["score"]
    assert got["p_lead"] == real.p_lead and got["p_low"] == real.p_low and got["p_high"] == real.p_high
    assert got["tier"] == real.tier.value


def test_install_year_sweep_falls_with_newer_pipes():
    # Lead service lines were banned in 1986, so the model learns a falling curve. A boosted ensemble with no
    # monotone constraint can wobble by a point or two between neighbouring years, so allow that much.
    p = _pts(_post({"line": LINE}).json(), "install_year")
    assert p[0] > 0.7 and p[-1] < 0.1 and p[0] - p[-1] > 0.6
    assert all(b <= a + 0.02 for a, b in zip(p, p[1:]))


def test_street_rate_sweep_does_not_fall():
    p = _pts(_post({"line": LINE}).json(), "street_rate")
    assert p[-1] >= p[0]


def test_year_built_is_a_weak_signal_and_not_monotone():
    # Documented behaviour: install year carries the signal, year built adds little and the curve is not smooth.
    j = _post({"line": LINE}).json()
    yb = _pts(j, "year_built")
    iy = _pts(j, "install_year")
    assert max(iy) - min(iy) > max(yb) - min(yb)


def test_partial_line_is_allowed_and_widens_the_interval():
    full = _post({"line": LINE}).json()["score"]
    empty = _post({"line": {}}).json()
    s = empty["score"]
    assert (s["p_high"] - s["p_low"]) > (full["p_high"] - full["p_low"])
    assert any("blank" in f["note"] for f in s["top_factors"])
    assert empty["inputs_used"]["install_year"] is None


def test_context_changes_the_street_inputs():
    a = _post({"line": LINE, "context": {"street_rate": 0.0, "street_n": 40}}).json()
    assert a["inputs_used"]["street_rate"] == 0.0 and a["inputs_used"]["street_n"] == 40.0
    c = _post({"line": {"install_year": 1950}, "context": {"street": "Nowhere Rd"}}).json()
    assert c["street_known_to_model"] is False


def test_entered_materials_are_ignored_and_say_so():
    j = _post({"line": {**LINE, "utility_side": "lead", "verified": True}}).json()
    assert j["score"]["p_lead"] == _post({"line": LINE}).json()["score"]["p_lead"]
    assert "unknown" in j["note"]


def test_bad_input_is_422():
    for body in ({"line": {"install_year": 3000}}, {"line": {"year_built": 1000}},
                 {"line": {"lat": 40}}, {"line": LINE, "context": {"street_rate": 5}},
                 {"line": {"install_year": "soon"}}, []):
        assert _post(body).status_code == 422, body
    assert client.post("/api/lcri/whatif", content="nope").status_code == 400


def test_no_response_labels_anything_safe():
    for body in ({"line": LINE}, {"line": {}}, {"line": {"install_year": 2015}}):
        assert "safe" not in json.dumps(_post(body).json()).lower()
