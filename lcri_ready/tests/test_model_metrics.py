"""Evaluation claims on the SYNTHETIC set: beats the baseline, reports selection bias."""

import pytest

from lcri_ready.model import train_and_save


@pytest.fixture(scope="module")
def metrics(tmp_path_factory):
    path = tmp_path_factory.mktemp("m") / "risk_model.joblib"
    out = train_and_save(path, n=4000, seed=0)
    assert path.exists() and path.stat().st_size < 2_000_000  # small file only
    return out


def test_metrics_say_synthetic(metrics):
    assert "SYNTHETIC" in metrics["data"]


def test_training_is_deterministic(tmp_path):
    a = train_and_save(tmp_path / "a.joblib", n=1500, seed=2)
    b = train_and_save(tmp_path / "b.joblib", n=1500, seed=2)
    a.pop("model_path"), b.pop("model_path"), a.pop("model_bytes"), b.pop("model_bytes")
    assert a == b


def test_beats_oldest_first_baseline_on_held_out(metrics):
    m = metrics["held_out_verified"]
    assert m["auc"] > m["auc_baseline_oldest_first"]
    assert m["precision_at_k"] > m["precision_at_k_baseline"]
    assert m["precision_at_k"] > m["precision_at_k_random"] + 0.2
    assert m["baseline_rule_pre1950_precision"] < m["precision_at_k"]


def test_calibration_error_is_reported_and_reasonable(metrics):
    assert 0 <= metrics["held_out_verified"]["ece"] < 0.10


def test_selection_bias_gap_is_reported(metrics):
    sb = metrics["selection_bias"]
    for key in ("auc_gap_verified_minus_unverified", "precision_at_k_gap",
                "ece_gap_unverified_minus_verified", "auc_cost_of_bias_random_minus_biased_on_unverified",
                "biased_model_on_unverified", "random_sample_model_on_unverified"):
        assert key in sb
    # The verified subset really is a biased sample of the population.
    assert sb["verified_lead_rate"] - sb["unverified_lead_rate"] > 0.2
    assert "Real utilities cannot" in sb["note"]


def test_model_still_beats_baseline_on_unverified_remainder(metrics):
    m = metrics["selection_bias"]["biased_model_on_unverified"]
    assert m["auc"] > 0.8
    assert m["precision_at_k"] > m["precision_at_k_random"] + 0.3
