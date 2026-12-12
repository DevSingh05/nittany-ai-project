"""Fact grounding: a fact written by the model is a proposal, not a fact (issue #80).

The live interviewer returns `facts_update`. Until Dec 11 2026 those values were merged straight
into Facts, so a model that invented "120 hours" changed what the rules engine decided. Now every
proposed value lands in one of three places:

- accepted: it traces to the person. A number or date they wrote (a weekly figure is turned into a
  monthly one here, in Python), the answer parser's reading of their latest answer to a scripted
  question, or a value already in the confirmed facts or a document's facts for the same field.
  The value applied is always the one we derived, never the model's own digits.
- held: a valid value with no such trace. It is not applied. It goes back to the app as a pending
  fact, and the person confirms or drops it with one tap.
- rejected: not a usable value at all (unknown field, wrong type, out of range). Dropped.

Limit: grounding shows that a number is the person's own. It does not show that the model filed
it under the right fact ("$600" said about rent can still be proposed as income and accepted).
"""

import math
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from pydantic import ValidationError

from app.ai import guard
from app.schemas import ChatMessage, ExtractedDocument, Facts, PendingFact

PER_WEEK = re.compile(
    r"\b(a|per|each|every) week|weekly|por semana|a la semana|cada semana|semanal", re.IGNORECASE
)
_CLAUSE_END = re.compile(r"[.;!?\n,](?!\d)")  # not the comma or point inside "1,900" or "61.75"

HOURS_FIELDS = ("monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours")
MONEY_FIELDS = ("monthly_earned_income",)
# Highest value we take for a number. Anything above is a typo or a made-up figure.
LIMITS: dict[str, float] = {
    **dict.fromkeys(HOURS_FIELDS, 744.0),  # 24 hours x 31 days
    "monthly_earned_income": 1_000_000.0,
    "age": 120.0,
    "meal_plan_meals_per_week": 100.0,
}
ROUNDING = 0.5  # the model may round our figure ("86.6" -> "87"); we still apply ours

# Why a value was held. Short codes: the app shows the same confirm row for all of them.
NOT_IN_MESSAGES = "not_in_messages"  # a number, date or place the person did not write
ANSWER_UNCLEAR = "answer_unclear"  # a yes/no or choice the answer parser could not read
DIFFERS_FROM_ANSWER = "differs_from_answer"  # the answer parser read something else


@dataclass
class Grounded:
    accepted: dict[str, Any] = field(default_factory=dict)  # safe to merge into Facts
    held: list[PendingFact] = field(default_factory=list)
    rejected: list[str] = field(default_factory=list)  # field names


def _kind(name: str) -> str | None:
    """bool | number | date | text | choice, or None when the model may not write this field."""
    info = Facts.model_fields.get(name)
    if info is None or name == "programs":
        return None
    if name == "school_enrollment_level":
        return "choice"
    types = getattr(info.annotation, "__args__", (info.annotation,))
    if bool in types:
        return "bool"
    if date in types:
        return "date"
    if int in types or float in types:
        return "number"
    return "text"


def _coerce(name: str, value: Any) -> Any:
    """The value as Facts would store it, or None when it is not valid for this field."""
    kind = _kind(name)
    if kind == "number" and isinstance(value, bool):
        return None  # pydantic would read True as 1.0
    try:
        out = getattr(Facts.model_validate({name: value}), name)
    except ValidationError:
        return None
    if kind == "number" and not (math.isfinite(out) and 0 <= out <= LIMITS.get(name, math.inf)):
        return None
    if kind == "choice" and out not in ("full_time", "half_time", "less_than_half_time"):
        return None
    if kind == "text" and not str(out).strip():
        return None
    return out


def _clause(text: str, span: tuple[int, int]) -> str:
    start = max((m.end() for m in _CLAUSE_END.finditer(text, 0, span[0])), default=0)
    end = _CLAUSE_END.search(text, span[1])
    return text[start : end.start() if end else len(text)]


def said_numbers(name: str, user_texts: list[str], asked: str | None = None) -> list[float]:
    """Values the person's own words support for a numeric fact, as we would store them.

    A number with a unit ("62 hours", "$900") counts from any of their messages, for a fact of
    that unit. A bare number ("about 20") counts only from their latest message, and when that
    message answers a scripted question (`asked`), only for the fact that question is about. A
    number in a clause that says "a week" is turned into a monthly figure (x 4.33) for the
    monthly facts.
    """
    wanted = "hours" if name in HOURS_FIELDS else "money" if name in MONEY_FIELDS else None
    out: list[float] = []
    for i, text in enumerate(user_texts):
        latest = i == len(user_texts) - 1 and asked in (None, name)
        for q in guard.spoken_numbers(text):
            if q.kind != wanted and not (q.kind == "bare" and latest):
                continue
            weekly = wanted is not None and PER_WEEK.search(_clause(text, q.span))
            out.append(round(q.value * guard.WEEKS_PER_MONTH, 1) if weekly else q.value)
    return out


def _said_dates(user_texts: list[str]) -> set[date]:
    return {q.value for t in user_texts for q in guard.extract_quantities(t) if q.kind == "date"}


def _said_text(value: str, user_texts: list[str]) -> bool:
    words = re.sub(r"\s+county$", "", value.strip(), flags=re.IGNORECASE)
    rx = re.compile(rf"(?<!\w){re.escape(words)}(?!\w)", re.IGNORECASE)
    return bool(words) and any(rx.search(t) for t in user_texts)


def _same(a: Any, b: Any) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= ROUNDING
    if isinstance(a, str) and isinstance(b, str):
        return a.strip().lower() == b.strip().lower()
    return a == b


def _closest(value: Any, options: Iterable[Any]) -> Any:
    """The option the proposal matches (ours, not the model's), or None."""
    matches = [o for o in options if o is not None and _same(value, o)]
    if not matches:
        return None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return min(matches, key=lambda o: abs(o - value))
    return matches[0]


def ground(
    proposed: dict[str, Any],
    *,
    facts: Facts,
    messages: list[ChatMessage],
    documents: Iterable[ExtractedDocument] = (),
    answer: dict[str, Any] | None = None,
    asked: str | None = None,
) -> Grounded:
    """Sort the model's proposed facts into accepted, held and rejected.

    `answer` is the deterministic reading of the person's latest answer to a scripted question
    (interview.read_answer): the only way a yes/no or a choice is accepted without a confirm tap.
    `asked` is the fact that scripted question was about, if the last question was one of ours.
    """
    answer = answer or {}
    user_texts = [m.content for m in messages if m.role == "user"]
    docs = list(documents)
    out = Grounded()
    for name, raw in proposed.items():
        if raw is None:
            continue
        kind = _kind(name)
        value = _coerce(name, raw) if kind else None
        if value is None:
            out.rejected.append(name)
            continue

        # Already confirmed for this same fact, by the person or by a document.
        known = [getattr(facts, name), *(getattr(d.facts_update, name) for d in docs)]
        sources: list[Any] = [answer.get(name), *known]
        if kind == "number":
            sources += said_numbers(name, user_texts, asked)
        elif kind == "date":
            sources += [value] if value in _said_dates(user_texts) else []
        elif kind == "text":
            sources += [value] if _said_text(value, user_texts) else []
        ours = _closest(value, sources)
        if ours is not None:
            out.accepted[name] = ours
            continue

        if kind in ("bool", "choice"):
            reason = DIFFERS_FROM_ANSWER if name in answer else ANSWER_UNCLEAR
        else:
            reason = DIFFERS_FROM_ANSWER if name in answer else NOT_IN_MESSAGES
        shown = value.isoformat() if isinstance(value, date) else value
        out.held.append(PendingFact(field=name, value=shown, reason=reason))
    return out
