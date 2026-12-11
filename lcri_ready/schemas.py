"""The contract for LCRI-Ready. If you change it, say so on the Message Board and issue #39.

Rules of this project:
  * The deterministic engine decides compliance. The model only RANKS unknown lines for
    inspection. A model score is never a classification and never a compliance finding.
  * Never output a "safe" label for a line. Tiers are inspection priorities.
  * Prototype data is synthetic with a known answer. `Provenance` must say so wherever it shows.
"""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class Material(str, Enum):
    LEAD = "lead"
    GRR = "galvanized_requiring_replacement"
    NON_LEAD = "non_lead"
    UNKNOWN = "unknown"


class Provenance(str, Enum):
    SYNTHETIC = "synthetic"  # generated, with a known answer. Demo only.
    SYSTEM_SUPPLIED = "system_supplied"  # uploaded by the water system
    PUBLIC_RECORD = "public_record"  # from a public dataset (cite it in `source`)


class WaterSystem(BaseModel):
    pws_id: str
    name: str
    county: str | None = None
    population_served: int = Field(ge=0)
    provenance: Provenance = Provenance.SYNTHETIC


class ServiceLine(BaseModel):
    line_id: str
    address: str
    utility_side: Material = Material.UNKNOWN
    customer_side: Material = Material.UNKNOWN
    year_built: int | None = None  # year the building was built, if known
    install_year: int | None = None  # year the service line was installed, if known
    verified: bool = False  # visually or physically verified, not just inferred from records
    is_school_or_childcare: bool = False
    source: str | None = None
    # Optional map position. lat and lon are real WGS84 degrees and only come from a published source.
    # x and y are a schematic local grid for synthetic data. They are NOT geographic coordinates.
    lat: float | None = Field(default=None, ge=-90, le=90)
    lon: float | None = Field(default=None, ge=-180, le=180)
    x: float | None = None
    y: float | None = None

    @model_validator(mode="after")
    def _lat_lon_together(self) -> "ServiceLine":
        if (self.lat is None) != (self.lon is None):
            raise ValueError("lat and lon must be given together")
        return self


class Inventory(BaseModel):
    system: WaterSystem
    lines: list[ServiceLine]


class RiskTier(str, Enum):
    TIER_1 = "tier_1_inspect_first"
    TIER_2 = "tier_2_inspect_soon"
    TIER_3 = "tier_3_standard_monitoring"  # never "safe"


class Factor(BaseModel):
    feature: str
    contribution: float  # signed, in probability points
    note: str = ""


class RiskScore(BaseModel):
    line_id: str
    p_lead: float = Field(ge=0, le=1)
    p_low: float = Field(ge=0, le=1)  # lower bound of the uncertainty interval
    p_high: float = Field(ge=0, le=1)
    tier: RiskTier
    top_factors: list[Factor] = []
    caveat: str = "A ranking for inspection, not a finding. Verify by physical inspection."


class FindingStatus(str, Enum):
    MET = "met"
    DUE = "due"
    OVERDUE = "overdue"
    NOT_APPLICABLE = "not_applicable"
    NEEDS_INFO = "needs_info"
    UNVERIFIED_RULE = "unverified_rule"  # we could not confirm the rule text; no decision made


class Finding(BaseModel):
    rule_id: str
    title: str
    status: FindingStatus
    due_date: date | None = None
    detail: str
    citation: str  # e.g. "40 CFR 141.84(a)"
    source_url: str | None = None
    verified: bool  # True only if the rule text was read from a primary source
    action: str | None = None
    # What the engine used to reach `status`: counts, as_of, due date, days remaining, verified flag and
    # rule specific numbers. Optional so older JSON still validates. Lets a UI show "why this status".
    inputs: dict[str, Any] | None = None


class ComplianceReport(BaseModel):
    pws_id: str
    as_of: date
    provenance: Provenance
    counts: dict[str, int]  # lead, grr, non_lead, unknown, total
    percent_unknown: float
    findings: list[Finding]
    disclaimer: str = (
        "Planning aid built on a prototype. Not legal advice and not a regulatory determination. "
        "Confirm requirements with PA DEP and the current rule text."
    )
