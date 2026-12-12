"""State policy packs: the numbers, dates and sources behind a state's work-rule engine.

A pack is a JSON file (see app/policy_packs/PA.json) holding thresholds, key dates, notice
deadlines, an exemption list with citation ids, source URLs, an as_of date and a verified
flag on every field. The rules code reads its constants from the active pack. The rule logic
itself stays in app/rules/*.py. A new state needs sourced and tested rules, not just a file.

Nothing here reads or stores anything about a person.
"""

import json
import os
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, HttpUrl, model_validator

PACK_DIR = Path(__file__).parent / "policy_packs"
DEFAULT_STATE = "PA"
STATE_ENV = "CK_POLICY_STATE"


class PackError(ValueError):
    """The pack file is missing, malformed or points at a source it does not list."""


# How settled a source or rule is. "contested": in litigation or under a court order that can
# still change. "state-discretionary": Pennsylvania chose it and can change or run out of it.
SourceStatus = Literal["current", "contested", "state-discretionary"]


class Source(BaseModel):
    title: str
    url: HttpUrl
    # Filled for sources read line by line: the day someone last fetched and read it, a short
    # quote that the rules rely on, and how settled it is.
    checked_on: date | None = None
    source_quote: str | None = None
    status: SourceStatus | None = None


class PackField(BaseModel):
    """One sourced parameter. `verified` is False until someone checked it against `source`."""

    value: float | int | str
    verified: bool
    source: str
    citation: str | None = None


class Exemption(BaseModel):
    rule_id: str
    citation_id: str
    source: str
    verified: bool
    status: SourceStatus = "current"
    source_quote: str | None = None


MAX_QUOTE_WORDS = 25


class DateRule(PackField):
    """One sourced date rule for the time model (app/rules/time_model.py).

    `value` is a date ("YYYY-MM-DD"), a number of days or months, or a short description.
    Unlike a plain field it must say when it was last read, quote the source in under 25 words,
    and say how settled it is. `valid_from` / `valid_to` are the first and last day the rule
    applies (None = open-ended).
    """

    checked_on: date
    source_quote: str
    status: SourceStatus
    valid_from: date | None = None
    valid_to: date | None = None

    @model_validator(mode="after")
    def _short_quote_and_order(self) -> "DateRule":
        if not 0 < len(self.source_quote.split()) < MAX_QUOTE_WORDS:
            raise ValueError(f"source_quote must be 1 to {MAX_QUOTE_WORDS - 1} words")
        if self.valid_from and self.valid_to and self.valid_to < self.valid_from:
            raise ValueError("valid_to is before valid_from")
        return self

    def as_date(self) -> date:
        return date.fromisoformat(str(self.value))

    def in_force(self, on: date) -> bool:
        """True when `on` falls inside valid_from..valid_to (both inclusive)."""
        after = self.valid_from is None or on >= self.valid_from
        return after and (self.valid_to is None or on <= self.valid_to)


class ProgramPack(BaseModel):
    parameters: dict[str, PackField] = {}
    key_dates: dict[str, PackField] = {}
    notice_deadlines: dict[str, PackField] = {}
    date_rules: dict[str, DateRule] = {}
    exemptions: list[Exemption] = []


class PolicyPack(BaseModel):
    schema_version: int
    state: str
    state_name: str
    pack_version: str
    as_of: date
    sources: dict[str, Source]
    shared: dict[str, PackField] = {}
    programs: dict[str, ProgramPack]

    @model_validator(mode="after")
    def _sources_exist(self) -> "PolicyPack":
        if self.schema_version != 1:
            raise ValueError(f"unsupported schema_version {self.schema_version}")
        missing = sorted({src for _, src, _ in self.entries() if src not in self.sources})
        if missing:
            raise ValueError(f"fields cite sources that are not listed: {', '.join(missing)}")
        return self

    # ---------- reading values ----------

    def shared_value(self, name: str) -> Any:
        return self.shared[name].value

    def param(self, program: str, name: str) -> Any:
        return self.programs[program].parameters[name].value

    def notice_days(self, program: str, name: str = "notice_response_days") -> int:
        return int(self.programs[program].notice_deadlines[name].value)

    def date_rule(self, program: str, name: str) -> DateRule:
        return self.programs[program].date_rules[name]

    # ---------- verification status ----------

    def entries(self) -> list[tuple[str, str, bool]]:
        """(dotted path, source id, verified) for every field, in file order."""
        out = [(f"shared.{k}", f.source, f.verified) for k, f in self.shared.items()]
        for prog, pp in self.programs.items():
            for group in ("parameters", "key_dates", "notice_deadlines", "date_rules"):
                for k, f in getattr(pp, group).items():
                    out.append((f"{prog}.{group}.{k}", f.source, f.verified))
            out += [(f"{prog}.exemptions.{e.rule_id}", e.source, e.verified) for e in pp.exemptions]
        return out

    def rule_status(self, rule_id: str) -> SourceStatus:
        """How settled the source behind one rule is. A rule the pack does not list is current."""
        for pp in self.programs.values():
            for e in pp.exemptions:
                if e.rule_id == rule_id:
                    return e.status
        return "current"

    def unverified_fields(self, program: str | None = None) -> list[str]:
        """Dotted paths of fields not yet verified. With `program`, that program plus shared."""
        keep = ("shared.", f"{program}.") if program else ("",)
        return [p for p, _, ok in self.entries() if not ok and p.startswith(keep)]


class FieldStatus(BaseModel):
    path: str
    verified: bool
    source_url: str


class SourceLink(BaseModel):
    id: str
    title: str
    url: str
    checked_on: date | None = None
    source_quote: str | None = None
    status: str | None = None


class PackMetadata(BaseModel):
    """What GET /api/policy-pack returns. Describes the rules, never a person."""

    state: str
    state_name: str
    as_of: date
    pack_version: str
    programs: list[str]
    field_count: int
    verified_count: int
    all_verified: bool
    unverified_fields: list[str]
    fields: list[FieldStatus]
    sources: list[SourceLink]


def load_pack(state: str = DEFAULT_STATE, directory: Path | None = None) -> PolicyPack:
    """Load and validate `<directory>/<STATE>.json`."""
    code = state.strip().upper()
    if not code.isalpha() or len(code) > 12:
        raise PackError(f"invalid pack name {state!r}")
    path = (directory or PACK_DIR) / f"{code}.json"
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise PackError(f"no policy pack for {code}") from e
    except json.JSONDecodeError as e:
        raise PackError(f"{path.name} is not valid JSON: {e}") from e
    try:
        pack = PolicyPack.model_validate(raw)
    except ValueError as e:
        raise PackError(f"{path.name} is not a valid pack: {e}") from e
    if pack.state != code:
        raise PackError(f"{path.name} says state {pack.state!r}")
    return pack


@lru_cache
def active_pack() -> PolicyPack:
    """The pack the rules engine runs on: PA unless CK_POLICY_STATE names another file."""
    return load_pack(os.environ.get(STATE_ENV, DEFAULT_STATE))


def metadata(pack: PolicyPack) -> PackMetadata:
    entries = pack.entries()
    url = {p: str(pack.sources[src].url) for p, src, _ in entries}
    unverified = pack.unverified_fields()
    return PackMetadata(
        state=pack.state,
        state_name=pack.state_name,
        as_of=pack.as_of,
        pack_version=pack.pack_version,
        programs=list(pack.programs),
        field_count=len(entries),
        verified_count=len(entries) - len(unverified),
        all_verified=not unverified,
        unverified_fields=unverified,
        fields=[FieldStatus(path=p, verified=ok, source_url=url[p]) for p, _, ok in entries],
        sources=[
            SourceLink(
                id=k,
                title=s.title,
                url=str(s.url),
                checked_on=s.checked_on,
                source_quote=s.source_quote,
                status=s.status,
            )
            for k, s in pack.sources.items()
        ],
    )
