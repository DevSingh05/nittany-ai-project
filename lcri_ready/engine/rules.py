"""Loader for the LCRI rule table. All regulatory data lives in `rules.json`, not in code.

The file is validated with pydantic on load. A malformed file raises `RulesFileError` at import time, so the
app refuses to start instead of running on wrong rules. Set `LCRI_RULES_PATH` to load a different file.

Each rule is plain data. The decision logic lives in `engine/__init__.py`, keyed by `rule_id`.
`verified=True` means the rule text was READ in a primary source (eCFR or an EPA fact sheet)
during the session recorded in `date_checked`. A rule with `verified=False` can never produce
MET / DUE / OVERDUE. The engine returns `unverified_rule` for it.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

DEFAULT_PATH = Path(__file__).resolve().parent / "rules.json"


class RulesFileError(RuntimeError):
    """rules.json is missing, not JSON, or does not match the schema."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class _NamedDate(_Strict):
    date: date
    citation: str = Field(min_length=1)
    note: str


class _ProgramYears(_Strict):
    replacement_program_years: int = Field(ge=1)
    program_year_3: int = Field(ge=1)
    note: str


class _Number(_Strict):
    value: float
    citation: str = Field(min_length=1)
    note: str


class _Constants(_Strict):
    lead_ban_year: _Number
    annual_replacement_fraction: _Number


class _TableRow(_Strict):
    max_pool: int = Field(gt=0)
    count: int = Field(gt=0)


class _ValidationSample(_Strict):
    citation: str = Field(min_length=1)
    source_url: str
    small_pool_limit: int = Field(gt=0)
    small_pool_fraction: float = Field(gt=0, le=1)
    table: list[_TableRow] = Field(min_length=1)
    max_count: int = Field(gt=0)
    note: str

    @model_validator(mode="after")
    def _ordered(self) -> "_ValidationSample":
        bounds = [r.max_pool for r in self.table]
        counts = [r.count for r in self.table]
        if bounds != sorted(set(bounds)):
            raise ValueError("validation_sample.table max_pool values must be strictly increasing")
        if counts != sorted(counts) or self.max_count < counts[-1]:
            raise ValueError("validation_sample counts must not decrease and max_count must be the largest")
        return self


class _RuleRow(_Strict):
    rule_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    citation: str = Field(min_length=1)
    source: str | None = None  # key into `sources`
    source_url: str | None = None  # or a literal URL
    verified: bool
    due: str | None  # key into `dates`
    note: str = ""


class _RulesFile(_Strict):
    date_checked: date
    sources: dict[str, str]
    dates: dict[str, _NamedDate]
    program_years: _ProgramYears
    constants: _Constants
    validation_sample: _ValidationSample
    rules: list[_RuleRow] = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> "_RulesFile":
        for key in ("compliance_date", "first_program_year_end", "program_year_3_end", "replacement_deadline",
                    "validation_deadline", "first_annual_update", "school_sampling_deadline"):
            if key not in self.dates:
                raise ValueError(f"dates.{key} is required")
        for url in self.sources.values():
            if not url.startswith("https://"):
                raise ValueError(f"source url must be https: {url}")
        first_end = self.dates["first_program_year_end"].date

        def end_of(n: int) -> date:
            return date(first_end.year + n - 1, 12, 31)

        if self.dates["program_year_3_end"].date != end_of(self.program_years.program_year_3):
            raise ValueError("dates.program_year_3_end does not match the program year definition")
        if self.dates["replacement_deadline"].date != end_of(self.program_years.replacement_program_years):
            raise ValueError("dates.replacement_deadline does not match the program year definition")
        ids = [r.rule_id for r in self.rules]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate rule_id")
        for r in self.rules:
            if bool(r.source) == bool(r.source_url):
                raise ValueError(f"{r.rule_id}: give exactly one of source or source_url")
            if r.source and r.source not in self.sources:
                raise ValueError(f"{r.rule_id}: unknown source {r.source!r}")
            if r.source_url and not r.source_url.startswith("https://"):
                raise ValueError(f"{r.rule_id}: source_url must be https")
            if r.due is not None and r.due not in self.dates:
                raise ValueError(f"{r.rule_id}: unknown due date {r.due!r}")
            if r.verified and not (r.citation.strip() and (r.source or r.source_url)):
                raise ValueError(f"{r.rule_id}: a verified rule needs a citation and a source url")
        return self


@dataclass(frozen=True)
class Rule:
    rule_id: str
    title: str
    citation: str
    source_url: str
    verified: bool
    due_date: date | None = None
    date_checked: date = date(2026, 12, 11)
    note: str = ""


@dataclass(frozen=True)
class RuleSet:
    rules: tuple[Rule, ...]
    date_checked: date
    dates: dict[str, date]
    validation_table: tuple[tuple[int, int], ...]
    validation_max: int
    validation_small_pool_limit: int
    validation_small_pool_fraction: float
    lead_ban_year: int
    annual_replacement_fraction: float
    replacement_years: int


def load_rules(path: str | Path | None = None) -> RuleSet:
    """Read and validate a rules file. Raises RulesFileError with a readable message if it is bad."""
    p = Path(path or os.environ.get("LCRI_RULES_PATH") or DEFAULT_PATH)
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        f = _RulesFile.model_validate(raw)
    except (OSError, json.JSONDecodeError) as e:
        raise RulesFileError(f"Cannot read rules file {p}: {e}") from e
    except ValidationError as e:
        msgs = "; ".join(f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()[:6])
        raise RulesFileError(f"Rules file {p} is malformed: {msgs}") from e
    dates = {k: v.date for k, v in f.dates.items()}
    rules = tuple(
        Rule(rule_id=r.rule_id, title=r.title, citation=r.citation,
             source_url=r.source_url or f.sources[r.source or ""], verified=r.verified,
             due_date=dates[r.due] if r.due else None, date_checked=f.date_checked, note=r.note)
        for r in f.rules)
    vs = f.validation_sample
    return RuleSet(
        rules=rules, date_checked=f.date_checked, dates=dates,
        validation_table=tuple((r.max_pool, r.count) for r in vs.table), validation_max=vs.max_count,
        validation_small_pool_limit=vs.small_pool_limit, validation_small_pool_fraction=vs.small_pool_fraction,
        lead_ban_year=int(f.constants.lead_ban_year.value),
        annual_replacement_fraction=f.constants.annual_replacement_fraction.value,
        replacement_years=f.program_years.replacement_program_years)


def rule_table(path: str | Path | None = None) -> dict:
    """The loaded rule table as plain JSON data for a UI: rules, named dates, sources and constants.

    Read from the same file and validated the same way as `load_rules`, so a UI never hardcodes rule text.
    """
    p = Path(path or os.environ.get("LCRI_RULES_PATH") or DEFAULT_PATH)
    rs = load_rules(p)
    f = _RulesFile.model_validate(json.loads(p.read_text(encoding="utf-8")))
    rules = [{"rule_id": r.rule_id, "title": r.title, "citation": r.citation, "source_url": r.source_url,
              "verified": r.verified, "date_checked": r.date_checked.isoformat(),
              "due_date": r.due_date.isoformat() if r.due_date else None,
              "due_key": raw.due, "note": r.note}
             for r, raw in zip(rs.rules, f.rules)]
    return {
        "date_checked": f.date_checked.isoformat(),
        "rules": rules,
        "dates": {k: {"date": v.date.isoformat(), "citation": v.citation, "note": v.note} for k, v in f.dates.items()},
        "constants": f.constants.model_dump(),
        "sources": dict(f.sources),
    }


_LOADED = load_rules()

# Names the engine and tests read. All values come from rules.json.
CHECKED = _LOADED.date_checked
COMPLIANCE_DATE = _LOADED.dates["compliance_date"]
PROGRAM_YEAR_3_END = _LOADED.dates["program_year_3_end"]
REPLACEMENT_DEADLINE = _LOADED.dates["replacement_deadline"]
VALIDATION_DEADLINE = _LOADED.dates["validation_deadline"]
FIRST_ANNUAL_UPDATE = _LOADED.dates["first_annual_update"]
SCHOOL_SAMPLING_DEADLINE = _LOADED.dates["school_sampling_deadline"]
LEAD_BAN_YEAR = _LOADED.lead_ban_year
VALIDATION_TABLE = _LOADED.validation_table
VALIDATION_MAX = _LOADED.validation_max
VALIDATION_SMALL_POOL_LIMIT = _LOADED.validation_small_pool_limit
VALIDATION_SMALL_POOL_FRACTION = _LOADED.validation_small_pool_fraction
REPLACEMENT_YEARS = _LOADED.replacement_years
ANNUAL_REPLACEMENT_FRACTION = _LOADED.annual_replacement_fraction
RULES: tuple[Rule, ...] = _LOADED.rules
RULES_BY_ID: dict[str, Rule] = {r.rule_id: r for r in RULES}
