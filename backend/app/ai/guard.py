"""Provenance guard: every number in LLM-written text must trace back to something we know.

The guard pulls the quantities out of model prose (dates, dollar amounts, hours, day counts,
percentages and rule IDs) and checks each one against an allowed set built from:

- the current Facts, plus simple derived values (weekly <-> monthly, total hours, gap to 80 hours),
- extracted document fields,
- the rules engine's output (deadlines, thresholds, explanations, rule IDs),
- the person's own messages,
- our own template text.

Bare numbers with no unit ("question 1", "13 or younger", "7 credits") are not checked: they are
list markers, ordinals or descriptive counts, not the facts a person could be misled by.

`tamper()` is a demo switch: it corrupts one quantity so the video can show the guard catching it.
It is turned on only by the server setting GUARD_TAMPER, never by a request.
"""

import json
import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from app.schemas import ExtractedDocument, Facts, Lang, ProgramResult

log = logging.getLogger("app.ai.guard")

WEEKS_PER_MONTH = 4.33
WORK_HOURS = 80.0
INCOME_FLOOR = 580.0  # 80 hours x federal minimum wage $7.25

# ---------- extraction ----------

_MONTHS: dict[str, int] = {}
for _i, _names in enumerate(
    [
        ("january", "jan", "enero", "ene"),
        ("february", "feb", "febrero"),
        ("march", "mar", "marzo"),
        ("april", "apr", "abril", "abr"),
        ("may", "mayo"),
        ("june", "jun", "junio"),
        ("july", "jul", "julio"),
        ("august", "aug", "agosto", "ago"),
        ("september", "sept", "sep", "septiembre", "setiembre"),
        ("october", "oct", "octubre"),
        ("november", "nov", "noviembre"),
        ("december", "dec", "diciembre", "dic"),
    ],
    start=1,
):
    for _n in _names:
        _MONTHS[_n] = _i

_MON = "(" + "|".join(sorted(_MONTHS, key=len, reverse=True)) + r")\.?"
_ORD = r"(?:st|nd|rd|th)?"
_NUM = r"\d[\d,]*(?:\.\d+)?"

# Number words count only next to a unit ("thirty days"). "one", "first", "second" are skipped on
# purpose: they are usually phrasing ("one question", "first step"), not quantities.
_WORDS: dict[str, float] = {
    "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30,
    "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
    "dos": 2, "tres": 3, "cinco": 5, "diez": 10, "quince": 15, "veinte": 20, "treinta": 30,
    "cuarenta": 40, "sesenta": 60, "ochenta": 80, "noventa": 90,
}  # fmt: skip
_QTY = rf"({_NUM}|{'|'.join(_WORDS)})"

_RE_ISO = re.compile(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b")
_RE_US = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4}|\d{2})\b")
# "Feb 4, 2027", "February 4th 2027", "Dec 14-27, 2026", "Feb 4"
_RE_MDY = re.compile(
    rf"\b{_MON}\s+(\d{{1,2}}){_ORD}(?:\s*(?:-|–|to|al?)\s*(\d{{1,2}}){_ORD}\b)?(?:,?\s+(\d{{4}}))?",
    re.IGNORECASE,
)
# "4 de febrero de 2027", "4 February 2027"
_RE_DMY = re.compile(
    rf"\b(\d{{1,2}})(?:\s+de)?\s+{_MON}(?:,?\s+(?:de\s+)?(\d{{4}}))?", re.IGNORECASE
)
_RE_MONEY = re.compile(rf"\$\s?({_NUM})|\b({_NUM})\s*(?:dollars|d[oó]lares|USD)\b", re.IGNORECASE)
_RE_HOURS = re.compile(rf"\b{_QTY}\s*-?\s*(?:hours?|hrs?|horas?)\b", re.IGNORECASE)
_RE_DAYS = re.compile(rf"\b{_QTY}\s*-?\s*(?:days?|d[ií]as?)\b", re.IGNORECASE)
_RE_PCT = re.compile(rf"\b({_NUM})\s*(?:%|percent\b|por\s+ciento\b)", re.IGNORECASE)
_RE_RULE = re.compile(r"\b(?:MA|SNAP)(?:-[A-Z0-9]+)+\b")


@dataclass(frozen=True)
class Quantity:
    kind: str  # "date" | "monthday" | "money" | "hours" | "days" | "pct" | "rule"
    value: Any  # date, (month, day), float or str
    text: str  # as written
    decimals: int = 0  # for numbers: digits after the point, sets the rounding tolerance
    span: tuple[int, int] = (0, 0)


def _to_float(s: str) -> tuple[float, int] | None:
    s = s.strip().lower()
    if s in _WORDS:
        return _WORDS[s], 0
    s = s.replace(",", "")
    try:
        v = float(s)
    except ValueError:
        return None
    return v, len(s.split(".")[1]) if "." in s else 0


def _mkdate(y: int, m: int, d: int) -> date | None:
    try:
        return date(y if y >= 100 else 2000 + y, m, d)
    except ValueError:
        return None


def extract_quantities(text: str) -> list[Quantity]:
    """Every checkable quantity in `text`, in order of appearance."""
    out: list[Quantity] = []
    taken: list[tuple[int, int]] = []

    def free(a: int, b: int) -> bool:
        return all(b <= s or a >= e for s, e in taken)

    def add(q: Quantity) -> None:
        out.append(q)
        taken.append(q.span)

    for m in _RE_ISO.finditer(text):
        d = _mkdate(int(m[1]), int(m[2]), int(m[3]))
        if d:
            add(Quantity("date", d, m[0], span=m.span()))
    for m in _RE_US.finditer(text):
        d = _mkdate(int(m[3]), int(m[1]), int(m[2]))
        if d and free(*m.span()):
            add(Quantity("date", d, m[0], span=m.span()))
    for m in _RE_MDY.finditer(text):
        if not free(*m.span()):
            continue
        month, d1, d2, year = _MONTHS[m[1].lower()], int(m[2]), m[3], m[4]
        for day in [d1] + ([int(d2)] if d2 else []):
            if year:
                d = _mkdate(int(year), month, day)
                if d:
                    add(Quantity("date", d, m[0], span=m.span()))
            elif 1 <= day <= 31:
                add(Quantity("monthday", (month, day), m[0], span=m.span()))
    for m in _RE_DMY.finditer(text):
        if not free(*m.span()):
            continue
        day, month, year = int(m[1]), _MONTHS[m[2].lower()], m[3]
        if year:
            d = _mkdate(int(year), month, day)
            if d:
                add(Quantity("date", d, m[0], span=m.span()))
        elif 1 <= day <= 31:
            add(Quantity("monthday", (month, day), m[0], span=m.span()))

    for kind, rx in (("money", _RE_MONEY), ("hours", _RE_HOURS), ("days", _RE_DAYS),
                     ("pct", _RE_PCT)):  # fmt: skip
        for m in rx.finditer(text):
            raw = next(g for g in m.groups() if g)
            parsed = _to_float(raw)
            if parsed and free(*m.span()):
                add(Quantity(kind, parsed[0], m[0], parsed[1], m.span()))
    for m in _RE_RULE.finditer(text):
        add(Quantity("rule", m[0], m[0], span=m.span()))
    return sorted(out, key=lambda q: q.span)


def _bare_numbers(text: str) -> list[float]:
    vals = []
    for m in re.finditer(_NUM, text):
        p = _to_float(m[0])
        if p:
            vals.append(p[0])
    for w, v in _WORDS.items():
        if re.search(rf"\b{w}\b", text, re.IGNORECASE):
            vals.append(v)
    return vals


def spoken_numbers(text: str) -> list[Quantity]:
    """Every number in a person's own words: the unit quantities, plus bare numbers ("about 20")
    as kind "bare". A digit inside a date or a unit quantity is not counted twice."""
    out = [q for q in extract_quantities(text) if q.kind != "rule"]
    taken = [q.span for q in out]
    for m in re.finditer(rf"(?<![\w.]){_QTY}(?![\w])", text, re.IGNORECASE):
        p = _to_float(m[1])
        if p and all(m.end() <= s or m.start() >= e for s, e in taken):
            out.append(Quantity("bare", p[0], m[0], p[1], m.span()))
    return sorted(out, key=lambda q: q.span)


# ---------- the allowed set ----------


@dataclass
class Allowed:
    nums: dict[str, set[float]] = field(
        default_factory=lambda: {"money": set(), "hours": set(), "days": set(), "pct": set()}
    )
    any_nums: set[float] = field(default_factory=set)  # bare numbers: match any numeric kind
    dates: set[date] = field(default_factory=set)
    monthdays: set[tuple[int, int]] = field(default_factory=set)
    rules: set[str] = field(default_factory=set)

    def add_num(self, kind: str, v: float | None) -> None:
        if v is None:
            return
        self.nums[kind].add(round(float(v), 4))

    def add_text(self, text: str, *, bare: bool = False) -> None:
        """Trust every quantity in `text` (our templates, engine output, the user's words)."""
        for q in extract_quantities(text):
            self.add_quantity(q)
        if bare:
            for v in _bare_numbers(text):
                self.any_nums.add(v)
                # People give weekly numbers; the model may restate them per month and back.
                self.any_nums.add(round(v * WEEKS_PER_MONTH, 4))
                self.any_nums.add(round(v / WEEKS_PER_MONTH, 4))

    def add_quantity(self, q: Quantity) -> None:
        if q.kind == "date":
            self.dates.add(q.value)
        elif q.kind == "monthday":
            self.monthdays.add(q.value)
        elif q.kind == "rule":
            self.rules.add(q.value)
        else:
            self.add_num(q.kind, q.value)

    def add_value(self, v: Any) -> None:
        """A raw value from a document field or Facts."""
        if isinstance(v, bool) or v is None:
            return
        if isinstance(v, date):
            self.dates.add(v)
        elif isinstance(v, (int, float)):
            self.any_nums.add(round(float(v), 4))
        elif isinstance(v, str):
            self.add_text(v)
            p = _to_float(v.replace("$", ""))
            if p:
                self.any_nums.add(p[0])

    def allows(self, q: Quantity) -> bool:
        if q.kind == "date":
            return q.value in self.dates
        if q.kind == "monthday":
            return q.value in self.monthdays or any((d.month, d.day) == q.value for d in self.dates)
        if q.kind == "rule":
            return q.value in self.rules
        tol = 0.5 * 10 ** (-q.decimals) + 1e-6  # "62" matches 61.75; "61.8" matches 61.75
        return any(abs(q.value - v) <= tol for v in self.nums[q.kind] | self.any_nums)


def _add_facts(a: Allowed, facts: Facts) -> None:
    hours = [facts.monthly_work_hours, facts.monthly_volunteer_hours,
             facts.monthly_job_training_hours]  # fmt: skip
    for h in hours:
        if h is not None:
            a.add_num("hours", h)
            a.add_num("hours", h / WEEKS_PER_MONTH)
    total = sum(h for h in hours if h is not None)
    a.add_num("hours", total)
    if total < WORK_HOURS:
        a.add_num("hours", WORK_HOURS - total)
    inc = facts.monthly_earned_income
    if inc is not None:
        a.add_num("money", inc)
        a.add_num("money", inc / WEEKS_PER_MONTH)
        a.add_num("money", inc * 12)
        if inc < INCOME_FLOOR:
            a.add_num("money", INCOME_FLOOR - inc)
    for d in (facts.notice_date, facts.renewal_date):
        if d:
            a.dates.add(d)
    if facts.age is not None:
        a.any_nums.add(float(facts.age))


def build_allowed(
    facts: Iterable[Facts] | Facts,
    *,
    documents: Iterable[ExtractedDocument] = (),
    results: list[ProgramResult] | None = None,
    user_texts: Iterable[str] = (),
    trusted_texts: Iterable[str] = (),
) -> Allowed:
    """Everything a reply may cite. If `results` is None the rules engine is run on the facts."""
    from app.rules import engine  # local import: engine -> rules -> schemas only, but keep it lazy

    facts_list = [facts] if isinstance(facts, Facts) else list(facts)
    a = Allowed()
    a.add_num("hours", WORK_HOURS)
    a.add_num("money", INCOME_FLOOR)
    a.add_num("money", 7.25)
    for days in engine.NOTICE_RESPONSE_DAYS.values():
        a.add_num("days", days)
    a.add_text(engine.DISCLAIMER)
    for f in facts_list:
        _add_facts(a, f)
        runs = results if results is not None else engine.evaluate(f).results
        for r in runs:
            if r.deadline:
                a.dates.add(r.deadline)
            for h in r.hits:
                a.rules.add(h.rule_id)
                a.add_text(f"{h.title}. {h.explanation}")
    for doc in documents:
        for v in doc.fields.values():
            a.add_value(v)
        _add_facts(a, doc.facts_update)
    for t in user_texts:
        a.add_text(t, bare=True)
    for t in trusted_texts:
        a.add_text(t)
    return a


# ---------- checking ----------


@dataclass
class CheckResult:
    checked: int
    rejected: list[str]

    @property
    def ok(self) -> bool:
        return not self.rejected


def check(text: str, allowed: Allowed) -> CheckResult:
    qs = extract_quantities(text)
    rejected = list(dict.fromkeys(q.text for q in qs if not allowed.allows(q)))
    return CheckResult(checked=len(qs), rejected=rejected)


def log_rejection(where: str, rejected: list[str], **extra: Any) -> None:
    payload = {"event": "guard.rejected", "where": where, "rejected": rejected, **extra}
    log.warning(json.dumps(payload, default=str), extra={"guard": payload})


def log_facts(where: str, *, held: dict[str, str], rejected: list[str]) -> None:
    """Model-proposed facts that were not applied. Field names and reasons only, never values."""
    payload = {"event": "guard.facts_not_applied", "where": where, "held": held,
               "rejected": rejected}  # fmt: skip
    log.warning(json.dumps(payload), extra={"guard": payload})


# ---------- outcome claims ----------

# The model must never tell a person how their case comes out: the rules engine does that, on the
# results screen. This catches the common ways of saying it, in English and Spanish. A hit swaps
# the reply for a scripted line, so a false alarm costs a friendlier sentence and nothing else.
_GAP = r"(?:\s+[\w'’]+){0,4}?\s+"  # up to four words in between: "you are most likely not"
_OUTCOME_CLAIM = re.compile(
    r"\byou(?:['’]\w+)?" + _GAP
    + r"(?:eligible|ineligible|exempt|compliant|approved|denied|safe|at\s+risk|qualif\w*)\b"
    r"|\b(?:meets?|met|satisf\w+)\s+the\s+(?:work\s+)?(?:requirements?|rules?)\b"
    r"|\byou(?:['’]ll|\s+will|\s+won['’]t|\s+will\s+not|\s+would|\s+wouldn['’]t)\s+"
    r"(?:lose|keep)\b"
    r"|\b(?:est[aá]|es|ser[aá]|estar[aá]|queda|quedar[aá])" + _GAP
    + r"(?:elegible|inelegible|exent[oa]|aprobad[oa]|en\s+riesgo)\b"
    r"|\b(?:usted|ya|no|s[ií])\s+califica\b"
    r"|\bcumple\s+(?:con\s+)?(?:el|los)\s+requisitos?\b",
    re.IGNORECASE,
)


def states_outcome(text: str) -> bool:
    """True when `text` tells the person they are (or are not) eligible, exempt, safe, etc."""
    return bool(_OUTCOME_CLAIM.search(text))


# ---------- formatting ----------

_MONTH_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_MONTH_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
             "septiembre", "octubre", "noviembre", "diciembre"]  # fmt: skip


def fmt_date(d: date, lang: Lang = Lang.en) -> str:
    if lang == Lang.es:
        return f"{d.day} de {_MONTH_ES[d.month - 1]} de {d.year}"
    return f"{_MONTH_EN[d.month - 1]} {d.day}, {d.year}"


def _fmt_num(v: float) -> str:
    return f"{v:,.0f}" if v == int(v) else f"{v:,.2f}"


# ---------- demo tamper switch ----------


def tamper(text: str, allowed: Allowed, lang: Lang = Lang.en) -> str:
    """Corrupt one quantity in `text` so it no longer matches the allowed set (demo only).

    If the text has no quantity, append a sentence with a made-up deadline instead.
    """
    for q in extract_quantities(text):
        if q.kind in ("money", "hours", "days", "pct"):
            v = q.value + {"money": 800, "hours": 17, "days": 9, "pct": 7}[q.kind]
            while allowed.allows(Quantity(q.kind, v, "", q.decimals)):
                v += 13
            new = re.sub(rf"\b{_QTY}\b", _fmt_num(v), q.text, count=1, flags=re.IGNORECASE)
        elif q.kind == "date":
            d = q.value + timedelta(days=9)
            while d in allowed.dates:
                d += timedelta(days=5)
            new = fmt_date(d, lang)
        else:
            continue
        a, b = q.span
        return text[:a] + new + text[b:]
    base = max(allowed.dates, default=date.today()) + timedelta(days=47)
    while base in allowed.dates:
        base += timedelta(days=3)
    extra = (
        f" Su fecha límite es el {fmt_date(base, lang)}."
        if lang == Lang.es
        else f" Your deadline is {fmt_date(base, lang)}."
    )
    return text.rstrip() + extra
