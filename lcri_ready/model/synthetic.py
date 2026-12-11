"""Synthetic service line inventory with a KNOWN answer. DEMO DATA ONLY.

Nothing here describes a real water system. Every constant below is an ASSUMPTION chosen to
make a plausible-looking toy world, not a measured statistic. The one fact with a source is
LEAD_BAN_YEAR (see its comment). The ground truth is returned separately and must never be put
into the Inventory or shown to the model.
"""

from __future__ import annotations

import numpy as np

from ..schemas import Inventory, Material, Provenance, ServiceLine, WaterSystem

# ---- Generator assumptions (all ASSUMED unless noted) -------------------------------------

# SOURCED: the 1986 Safe Drinking Water Act amendments prohibited lead pipe in new installations
# and repairs (EPA: https://www.epa.gov/lead/how-does-safe-drinking-water-act-limit-lead-pipes-plumbing-fittings-fixtures-faucets-solder).
# That lines installed after the ban are almost never lead is an assumption of this generator; we
# keep a tiny residual probability for mislabelled records.
LEAD_BAN_YEAR = 1986
POST_BAN_LEAD_PROB = 0.005

# ASSUMED: probability of lead falls with install year. Logistic curve, 50% at 1950, slope per year.
LEAD_MIDPOINT_YEAR = 1950
LEAD_SLOPE_PER_YEAR = 0.12

# ASSUMED: each street has a hidden lead-propensity offset (logit units). This is the
# "neighbourhood pattern" the model can learn only from verified neighbours.
N_STREETS = 40
STREET_OFFSET_SD = 1.6

# ASSUMED: building era differs by street. Year built ~ Normal(street era, sd).
STREET_ERA_RANGE = (1900, 1990)
YEAR_BUILT_SD = 15
# ASSUMED: line installed a few years after the building; some lines were replaced later.
INSTALL_LAG_MEAN = 3.0
REPLACED_SHARE = 0.12
REPLACED_YEAR_RANGE = (1990, 2024)

# ASSUMED: records are incomplete. Missing-install-year is more common for older lines.
MISSING_INSTALL_OLD, MISSING_INSTALL_NEW = 0.45, 0.25
MISSING_YEAR_BUILT = 0.12
SCHOOL_SHARE = 0.03  # ASSUMED; school flag does not change the truth in this world

# ASSUMED: how lines became "verified" (this creates SELECTION BIAS on purpose, mimicking
# utilities that dig the old or easy lines first): older recorded year => more likely verified,
# and a share of streets were never touched at all.
VERIFY_BASE_LOGIT = -0.6
VERIFY_AGE_SLOPE = 0.045  # per year older than VERIFY_REFERENCE_YEAR
VERIFY_REFERENCE_YEAR = 1990
UNTOUCHED_STREET_SHARE = 0.25
UNTOUCHED_VERIFY_MULT = 0.05
UNKNOWN_YEAR_FALLBACK = 1960  # crews guess an age when records are blank

STREET_NAMES = [
    "Maple", "Oak", "Pine", "Elm", "Cedar", "Walnut", "Chestnut", "Spruce", "Birch", "Willow",
    "Ash", "Poplar", "Hickory", "Sycamore", "Laurel", "Linden", "Locust", "Mulberry", "Hazel",
    "Beech", "Cherry", "Church", "Mill", "Park", "Union", "Market", "Water", "High", "Spring",
    "Center", "College", "Fair", "Garden", "Hill", "Jefferson", "Lincoln", "Penn", "Ridge",
    "Valley", "Washington",
][:N_STREETS]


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
    year_built = np.clip(year_built, 1880, 2024)
    install = year_built + np.round(rng.exponential(INSTALL_LAG_MEAN, n)).astype(int)
    replaced = rng.random(n) < REPLACED_SHARE
    install = np.where(replaced, rng.integers(*REPLACED_YEAR_RANGE, n), install)
    install = np.clip(install, 1880, 2024)

    logit = -LEAD_SLOPE_PER_YEAR * (install - LEAD_MIDPOINT_YEAR) + street_offset[street_of]
    p_true = np.where(install >= LEAD_BAN_YEAR, POST_BAN_LEAD_PROB, 1 / (1 + np.exp(-logit)))
    is_lead = rng.random(n) < p_true

    miss_install = rng.random(n) < np.where(install < 1950, MISSING_INSTALL_OLD, MISSING_INSTALL_NEW)
    miss_built = rng.random(n) < MISSING_YEAR_BUILT
    school = rng.random(n) < SCHOOL_SHARE

    recorded = np.where(~miss_install, install, np.where(~miss_built, year_built, UNKNOWN_YEAR_FALLBACK))
    v_logit = VERIFY_BASE_LOGIT + VERIFY_AGE_SLOPE * (VERIFY_REFERENCE_YEAR - recorded)
    p_verify = 1 / (1 + np.exp(-v_logit))
    p_verify = np.where(untouched[street_of], p_verify * UNTOUCHED_VERIFY_MULT, p_verify)
    verified = rng.random(n) < p_verify

    house_no = rng.integers(1, 400, n)
    lines: list[ServiceLine] = []
    truth: dict[str, bool] = {}
    for i in range(n):
        lid = f"L{i:05d}"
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
            )
        )
        truth[lid] = bool(is_lead[i])
    system = WaterSystem(
        pws_id="PA0000000", name="Synthetic Demo Borough (not a real system)",
        county="Synthetic", population_served=n * 3, provenance=Provenance.SYNTHETIC,
    )
    return Inventory(system=system, lines=lines), truth
