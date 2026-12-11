"""Synthetic service line inventory with a KNOWN answer. DEMO DATA ONLY.

Nothing here describes a real water system. Every constant below is an ASSUMPTION chosen to
make a plausible-looking toy world, not a measured statistic. The one fact with a source is
LEAD_BAN_YEAR (see its comment). The ground truth is returned separately and must never be put
into the Inventory or shown to the model.
"""

from __future__ import annotations

import numpy as np

from ..schemas import Inventory, Material, Provenance, ServiceLine, WaterSystem
from .config import cfg

# ---- Generator assumptions live in model/config.json (each with a basis and a note) ------
# Nothing here is a measured statistic about any real system. Only lead_ban_year is sourced.
_G = cfg().generator
LEAD_BAN_YEAR = _G.lead_ban_year.value
POST_BAN_LEAD_PROB = _G.post_ban_lead_prob.value
LEAD_MIDPOINT_YEAR = _G.lead_midpoint_year.value
LEAD_SLOPE_PER_YEAR = _G.lead_slope_per_year.value
N_STREETS = _G.n_streets.value
STREET_OFFSET_SD = _G.street_offset_sd.value
STREET_ERA_RANGE = tuple(_G.street_era_range.value)
YEAR_BUILT_SD = _G.year_built_sd.value
INSTALL_LAG_MEAN = _G.install_lag_mean.value
REPLACED_SHARE = _G.replaced_share.value
REPLACED_YEAR_RANGE = tuple(_G.replaced_year_range.value)
MISSING_INSTALL_OLD, MISSING_INSTALL_NEW = _G.missing_install_old.value, _G.missing_install_new.value
MISSING_INSTALL_CUTOFF = _G.missing_install_cutoff_year.value
MISSING_YEAR_BUILT = _G.missing_year_built.value
SCHOOL_SHARE = _G.school_share.value
VERIFY_BASE_LOGIT = _G.verify_base_logit.value
VERIFY_AGE_SLOPE = _G.verify_age_slope.value
VERIFY_REFERENCE_YEAR = _G.verify_reference_year.value
UNTOUCHED_STREET_SHARE = _G.untouched_street_share.value
UNTOUCHED_VERIFY_MULT = _G.untouched_verify_mult.value
UNKNOWN_YEAR_FALLBACK = _G.unknown_year_fallback.value
YEAR_CLIP = tuple(_G.year_clip.value)
HOUSE_NUMBER_RANGE = tuple(_G.house_number_range.value)
PEOPLE_PER_LINE = _G.people_per_line.value
STREET_NAMES = list(_G.street_names.value)[:N_STREETS]


def schematic_xy(street_index: int, house_no: int, spacing: float = 100.0, side_offset: float = 12.0) -> tuple[float, float]:
    """Local grid position from the street and house number. Pure arithmetic, no random draws and no geography.

    Streets run along y in order of their index, so x is the street column. House number sets y.
    Spacing and offset are diagram units, not metres or degrees. Odd numbers sit left of the street line.
    The result is a diagram layout and never a latitude or longitude.
    """
    side = -side_offset if house_no % 2 else side_offset
    return float(street_index) * spacing + side, float(house_no)


def make_synthetic_inventory(n: int = 4000, seed: int = 0) -> tuple[Inventory, dict[str, bool]]:
    """Return (Inventory, truth). `truth` maps line_id -> True if the line truly has lead.

    The inventory has provenance=synthetic. Verified lines carry their true material; all other
    lines are UNKNOWN on both sides. The truth for unknown lines is kept only in `truth`.
    """
    rng = np.random.default_rng(seed)
    street_offset = rng.normal(0, STREET_OFFSET_SD, N_STREETS)
    street_era = rng.uniform(*STREET_ERA_RANGE, N_STREETS)
    untouched = rng.random(N_STREETS) < UNTOUCHED_STREET_SHARE
    street_of = rng.integers(0, N_STREETS, n)

    year_built = np.round(rng.normal(street_era[street_of], YEAR_BUILT_SD)).astype(int)
    year_built = np.clip(year_built, *YEAR_CLIP)
    install = year_built + np.round(rng.exponential(INSTALL_LAG_MEAN, n)).astype(int)
    replaced = rng.random(n) < REPLACED_SHARE
    install = np.where(replaced, rng.integers(*REPLACED_YEAR_RANGE, n), install)
    install = np.clip(install, *YEAR_CLIP)

    logit = -LEAD_SLOPE_PER_YEAR * (install - LEAD_MIDPOINT_YEAR) + street_offset[street_of]
    p_true = np.where(install >= LEAD_BAN_YEAR, POST_BAN_LEAD_PROB, 1 / (1 + np.exp(-logit)))
    is_lead = rng.random(n) < p_true

    miss_install = rng.random(n) < np.where(install < MISSING_INSTALL_CUTOFF, MISSING_INSTALL_OLD, MISSING_INSTALL_NEW)
    miss_built = rng.random(n) < MISSING_YEAR_BUILT
    school = rng.random(n) < SCHOOL_SHARE

    recorded = np.where(~miss_install, install, np.where(~miss_built, year_built, UNKNOWN_YEAR_FALLBACK))
    v_logit = VERIFY_BASE_LOGIT + VERIFY_AGE_SLOPE * (VERIFY_REFERENCE_YEAR - recorded)
    p_verify = 1 / (1 + np.exp(-v_logit))
    p_verify = np.where(untouched[street_of], p_verify * UNTOUCHED_VERIFY_MULT, p_verify)
    verified = rng.random(n) < p_verify

    house_no = rng.integers(*HOUSE_NUMBER_RANGE, n)
    lines: list[ServiceLine] = []
    truth: dict[str, bool] = {}
    for i in range(n):
        lid = f"L{i:05d}"
        gx, gy = schematic_xy(int(street_of[i]), int(house_no[i]))
        mat = (Material.LEAD if is_lead[i] else Material.NON_LEAD) if verified[i] else Material.UNKNOWN
        lines.append(
            ServiceLine(
                line_id=lid,
                address=f"{int(house_no[i])} {STREET_NAMES[street_of[i]]} St",
                utility_side=mat,
                customer_side=mat,
                year_built=None if miss_built[i] else int(year_built[i]),
                install_year=None if miss_install[i] else int(install[i]),
                verified=bool(verified[i]),
                is_school_or_childcare=bool(school[i]),
                source="synthetic generator (demo data, not a real utility)",
                x=gx, y=gy,
            )
        )
        truth[lid] = bool(is_lead[i])
    system = WaterSystem(
        pws_id="PA0000000", name="Synthetic Demo Borough (not a real system)",
        county="Synthetic", population_served=n * PEOPLE_PER_LINE, provenance=Provenance.SYNTHETIC,
    )
    return Inventory(system=system, lines=lines), truth
