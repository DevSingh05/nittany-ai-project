"""Data-driven LCRI rule table.

Each rule is plain data. The decision logic lives in `engine/__init__.py`, keyed by `rule_id`.
`verified=True` means the rule text was READ in a primary source (eCFR or an EPA fact sheet)
during the session recorded in `date_checked`. A rule with `verified=False` can never produce
MET / DUE / OVERDUE; the engine returns `unverified_rule` for it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

ECFR = "https://www.ecfr.gov/current/title-40/part-141"
EPA_SLI = "https://www.epa.gov/system/files/documents/2024-10/final_lcri_fact-sheet_service-line-inventory.pdf"
EPA_VALIDATION = "https://www.epa.gov/system/files/documents/2024-10/final_lcri_fact-sheet_validation.pdf"
PA_BULLETIN = "https://www.pacodeandbulletin.gov/secure/pabulletin/data/vol56/56-39/56_39_prm.pdf"

CHECKED = date(2026, 12, 11)

# Compliance date, 40 CFR 141.80(a)(3).
COMPLIANCE_DATE = date(2027, 11, 1)
# Program year 1 runs Nov 1 2027 to Dec 31 2028; every later program year is a calendar year
# (EPA service line fact sheet). So program year N ends Dec 31 of (2027 + N).
PROGRAM_YEAR_3_END = date(2030, 12, 31)
REPLACEMENT_DEADLINE = date(2037, 12, 31)  # end of program year 10 (derived, see regulatory-facts.md)
VALIDATION_DEADLINE = date(2034, 12, 31)  # 141.84(b)(5)(iv)(A) and EPA validation fact sheet
FIRST_ANNUAL_UPDATE = date(2029, 1, 30)  # EPA service line fact sheet; every Jan 30 thereafter
SCHOOL_SAMPLING_DEADLINE = date(2032, 11, 1)  # "first five years following the compliance date", 141.92(d)(1)
LEAD_BAN_YEAR = 1988  # federal ban enforceable June 19, 1988 (EPA validation fact sheet)

# Table 1, minimum validations by validation pool size: (upper bound inclusive, count).
# Pool below 1,500: 20 percent of the pool. Pool over 50,000: 384.
VALIDATION_TABLE: tuple[tuple[int, int], ...] = (
    (2_000, 322),
    (3_000, 341),
    (4_000, 351),
    (6_000, 361),
    (10_000, 371),
    (50_000, 381),
)
VALIDATION_MAX = 384
VALIDATION_SMALL_POOL_LIMIT = 1_500
VALIDATION_SMALL_POOL_FRACTION = 0.20
REPLACEMENT_YEARS = 10
ANNUAL_REPLACEMENT_FRACTION = 0.10
SCHOOL_ANNUAL_FRACTION = 0.20


@dataclass(frozen=True)
class Rule:
    rule_id: str
    title: str
    citation: str
    source_url: str
    verified: bool
    due_date: date | None = None
    date_checked: date = CHECKED
    note: str = ""


RULES: tuple[Rule, ...] = (
    Rule(
        rule_id="LCRI-INV-BASELINE",
        title="Submit baseline service line inventory to the State",
        citation="40 CFR 141.84(a)(2); 141.80(a)(3)",
        source_url=EPA_SLI,
        verified=True,
        due_date=COMPLIANCE_DATE,
        note="Baseline inventory is due by the compliance date, November 1, 2027.",
    ),
    Rule(
        rule_id="LCRI-PLAN",
        title="Create a service line replacement plan",
        citation="40 CFR 141.84(c)",
        source_url=EPA_SLI,
        verified=True,
        due_date=COMPLIANCE_DATE,
        note="Required for any system with at least one lead, GRR or lead-status-unknown line.",
    ),
    Rule(
        rule_id="LCRI-INV-UPDATE",
        title="Submit annual inventory update",
        citation="40 CFR 141.84(b)(1); 141.90(e)(4)",
        source_url=EPA_SLI,
        verified=True,
        due_date=FIRST_ANNUAL_UPDATE,
        note="First update by Jan 30, 2029, then every Jan 30. Not required for systems with only non-lead lines.",
    ),
    Rule(
        rule_id="LCRI-INV-UNKNOWN",
        title="Identify the material of every lead-status-unknown line",
        citation="40 CFR 141.84(b)(1)(i)",
        source_url=EPA_SLI,
        verified=True,
        due_date=REPLACEMENT_DEADLINE,
        note="Due by the mandatory replacement deadline that applies to the system.",
    ),
    Rule(
        rule_id="LCRI-REPLACE",
        title="Fully replace lead and GRR service lines under system control",
        citation="40 CFR 141.84(d)(1), (d)(4)",
        source_url=EPA_SLI,
        verified=True,
        due_date=REPLACEMENT_DEADLINE,
        note="10 program years after Nov 1, 2027, unless a State sets a shorter deadline or a deferred deadline applies.",
    ),
    Rule(
        rule_id="LCRI-REPLACE-RATE",
        title="Meet 10 percent cumulative average annual replacement rate",
        citation="40 CFR 141.84(d)(5)(i), (d)(5)(iv), (d)(6)",
        source_url=EPA_SLI,
        verified=True,
        due_date=PROGRAM_YEAR_3_END,
        note="First assessed at the end of program year 3 (Dec 31, 2030), then annually.",
    ),
    Rule(
        rule_id="LCRI-INV-VALIDATION",
        title="Validate a sample of non-lead service lines by two-point visual inspection",
        citation="40 CFR 141.84(b)(5)",
        source_url=EPA_VALIDATION,
        verified=True,
        due_date=VALIDATION_DEADLINE,
        note="Table 1 sample sizes. Results to the State by Jan 30, 2035.",
    ),
    Rule(
        rule_id="LCRI-SCHOOLS",
        title="Tap-sample elementary schools and child care facilities",
        citation="40 CFR 141.92(d)(1)",
        source_url=ECFR + "/section-141.92",
        verified=True,
        due_date=SCHOOL_SAMPLING_DEADLINE,
        note="At least 20 percent of facilities per year within five years of the compliance date, or a State-approved schedule.",
    ),
    Rule(
        rule_id="PA-CH109-LCRI",
        title="Pennsylvania state-level LCRI requirements (25 Pa. Code Ch. 109)",
        citation="25 Pa. Code Ch. 109 (proposed rulemaking, 56 Pa.B. 39)",
        source_url=PA_BULLETIN,
        verified=False,
        note="Proposal reportedly stricter than the federal rule in places. Adoption status and final text not confirmed.",
    ),
)

RULES_BY_ID: dict[str, Rule] = {r.rule_id: r for r in RULES}
