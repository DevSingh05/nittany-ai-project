"""Typed loader for model/config.json.

Every value in config.json is an object {"value", "basis", "note"}. `basis` is "sourced" (a cited fact) or
"assumed" (chosen by us, not measured). Only the street ban year is sourced. Everything else is an assumption of
the synthetic world or a modelling choice. The loader validates the file and fails loudly if it is malformed.

Set LCRI_MODEL_CONFIG to load a different file. Metrics in docs/model-card.md are reproducible only with the
shipped values. Changing any value changes the synthetic data and therefore the metrics.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

DEFAULT_PATH = Path(__file__).resolve().parent / "config.json"
T = TypeVar("T")


class ConfigFileError(RuntimeError):
    """config.json is missing, not JSON, or does not match the schema."""


class P(BaseModel, Generic[T]):
    model_config = ConfigDict(extra="forbid")
    value: T
    basis: Literal["assumed", "sourced"]
    note: str = Field(min_length=10)


class Generator(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lead_ban_year: P[int]
    post_ban_lead_prob: P[float]
    lead_midpoint_year: P[int]
    lead_slope_per_year: P[float]
    n_streets: P[int]
    street_offset_sd: P[float]
    street_era_range: P[tuple[int, int]]
    year_built_sd: P[int]
    install_lag_mean: P[float]
    replaced_share: P[float]
    replaced_year_range: P[tuple[int, int]]
    missing_install_old: P[float]
    missing_install_new: P[float]
    missing_install_cutoff_year: P[int]
    missing_year_built: P[float]
    school_share: P[float]
    verify_base_logit: P[float]
    verify_age_slope: P[float]
    verify_reference_year: P[int]
    untouched_street_share: P[float]
    untouched_verify_mult: P[float]
    unknown_year_fallback: P[int]
    year_clip: P[tuple[int, int]]
    house_number_range: P[tuple[int, int]]
    people_per_line: P[int]
    street_names: P[list[str]]


class Scoring(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tier1_p: P[float]
    tier2_p: P[float]
    p_floor: P[float]
    p_ceil: P[float]
    widen_install_year: P[float]
    widen_year_built: P[float]
    widen_both_years_blank_extra: P[float]
    widen_unseen_street: P[float]
    factor_min_contribution: P[float]
    factors_shown: P[int]


class Training(BaseModel):
    model_config = ConfigDict(extra="forbid")
    default_n_lines: P[int]
    default_seed: P[int]
    n_members: P[int]
    interval_quantiles: P[tuple[int, int]]
    calibration_fraction: P[float]
    held_out_fraction: P[float]
    background_size: P[int]
    max_iter: P[int]
    max_depth: P[int]
    learning_rate: P[float]
    top_fraction: P[float]
    baseline_rule_year: P[int]
    baseline_missing_year: P[int]
    street_smoothing: P[float]
    street_folds: P[int]
    ece_bins: P[int]


class ModelConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    generator: Generator
    scoring: Scoring
    training: Training

    @model_validator(mode="after")
    def _sane(self) -> "ModelConfig":
        g, s, t = self.generator, self.scoring, self.training
        if g.n_streets.value > len(g.street_names.value):
            raise ValueError("generator.n_streets exceeds the number of street_names")
        if not 0 < s.tier2_p.value < s.tier1_p.value < 1:
            raise ValueError("scoring tiers must satisfy 0 < tier2_p < tier1_p < 1")
        if not 0 < s.p_floor.value < s.p_ceil.value < 1:
            raise ValueError("scoring p_floor and p_ceil must satisfy 0 < floor < ceil < 1")
        lo, hi = t.interval_quantiles.value
        if not 0 <= lo < hi <= 100:
            raise ValueError("training.interval_quantiles must be increasing percentiles")
        for name, v in (("calibration_fraction", t.calibration_fraction.value),
                        ("held_out_fraction", t.held_out_fraction.value), ("top_fraction", t.top_fraction.value)):
            if not 0 < v < 1:
                raise ValueError(f"training.{name} must be between 0 and 1")
        return self


def load_config(path: str | Path | None = None) -> ModelConfig:
    p = Path(path or os.environ.get("LCRI_MODEL_CONFIG") or DEFAULT_PATH)
    try:
        return ModelConfig.model_validate(json.loads(p.read_text(encoding="utf-8")))
    except (OSError, json.JSONDecodeError) as e:
        raise ConfigFileError(f"Cannot read model config {p}: {e}") from e
    except ValidationError as e:
        msgs = "; ".join(f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()[:6])
        raise ConfigFileError(f"Model config {p} is malformed: {msgs}") from e


@lru_cache(maxsize=1)
def cfg() -> ModelConfig:
    """The active config, loaded once."""
    return load_config()
