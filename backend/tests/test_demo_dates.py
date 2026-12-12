"""Demo people must not carry documents dated in the future (issue #87).

The reference date is the policy pack's `as_of` (2026-12-11), the same "today" the other tests
use. A date a document was written on, or a period it covers, must be on or before it. A date the
document points forward to (a renewal, a response deadline, a term) may be later, and every
response deadline the engine computes for a demo person must still be ahead.

Every date-valued field has to be in one of the two lists below, so a new field cannot slip past.
"""

import json
import re
from datetime import date
from pathlib import Path

import pytest

from app import policy_pack
from app.demo.personas import ALL_PERSONAS, JORDAN, SHORT_PATH_PERSONAS
from app.rules.engine import evaluate

REFERENCE = policy_pack.active_pack().as_of

# When a document was written, or the period it covers. Never after REFERENCE.
PAST = {
    "notice_date",
    "letter_date",
    "note_date",
    "offer_date",
    "application_date",
    "period_start",
    "period_end",
    "snap_denial_date",
}
# What a document points forward to. May be after REFERENCE.
FORWARD = {
    "renewal_date",
    "renewal_due",
    "response_due",
    "term_start",
    "term_end",
    "fair_hearing_deadline_computed",
}

MOCK_TS = Path(__file__).resolve().parents[2] / "frontend" / "lib" / "mock.ts"
ISO = re.compile(r"\d{4}-\d{2}-\d{2}")


def _dates(mapping: dict) -> list[tuple[str, date]]:
    """(field name, date) for every value that is a date or an ISO date string."""
    out = []
    for key, value in mapping.items():
        if isinstance(value, date):
            out.append((key, value))
        elif isinstance(value, str) and ISO.fullmatch(value):
            out.append((key, date.fromisoformat(value)))
    return out


def _backend_dates() -> list[tuple[str, str, date]]:
    found = []
    for p in ALL_PERSONAS:
        found += [(f"{p.id}.facts", k, d) for k, d in _dates(p.facts.model_dump())]
        for doc in p.documents:
            where = f"{p.id}.{doc.filename}"
            found += [(f"{where}.fields", k, d) for k, d in _dates(doc.fields)]
            found += [(f"{where}.facts_update", k, d) for k, d in _dates(doc.facts_update.model_dump())]
    return found


def test_reference_date_is_the_one_the_other_tests_use():
    assert REFERENCE == date(2026, 12, 11)


def test_every_demo_date_field_is_classified():
    names = {k for _, k, _ in _backend_dates()}
    assert names <= PAST | FORWARD, names - PAST - FORWARD
    assert len(_backend_dates()) >= 30  # the walk really found the dates


def _late(found: list[tuple[str, str, date]]) -> list[tuple[str, str, str]]:
    return [(w, k, d.isoformat()) for w, k, d in found if k in PAST and d > REFERENCE]


def test_no_demo_document_is_dated_after_the_reference_date():
    assert _late(_backend_dates()) == []


def test_a_future_date_is_caught():
    """The check is not vacuous: one of the dates this issue removed fails it."""
    old = ("james.james-dhs-notice.png.fields", "notice_date", date(2027, 1, 8))
    assert _late([*_backend_dates(), old]) == [(old[0], old[1], "2027-01-08")]


@pytest.mark.parametrize("persona", ALL_PERSONAS, ids=lambda p: p.id)
def test_demo_deadlines_are_still_ahead_and_follow_their_notice(persona):
    for result in evaluate(persona.facts).results:
        if result.deadline is not None:
            assert result.deadline >= REFERENCE, (persona.id, result.program, result.deadline)
    for doc in persona.documents:
        f = doc.fields
        if "notice_date" in f and "response_due" in f:
            assert f["notice_date"] < f["response_due"]
        if "period_start" in f:
            assert f["period_start"] < f["period_end"]


# ---------- the frontend copy (frontend/lib/mock.ts) ----------


def _mock_dates() -> list[tuple[str, date]]:
    """Every `name: "YYYY-MM-DD"` pair in mock.ts, quoted key or not."""
    text = MOCK_TS.read_text(encoding="utf-8")
    pairs = re.findall(r'"?(\w+)"?:\s*"(\d{4}-\d{2}-\d{2})"', text)
    return [(k, date.fromisoformat(v)) for k, v in pairs]


def test_frontend_mock_has_no_document_dated_after_the_reference_date():
    found = _mock_dates()
    assert len(found) >= 15
    names = {k for k, _ in found}
    assert names <= PAST | FORWARD | {"as_of"}, names - PAST - FORWARD
    late = [(k, d.isoformat()) for k, d in found if k in PAST | {"as_of"} and d > REFERENCE]
    assert late == []


def test_frontend_short_path_personas_match_the_backend():
    text = MOCK_TS.read_text(encoding="utf-8")
    for p in SHORT_PATH_PERSONAS:
        m = re.search(
            rf'id: "{p.id}",.*?notice_date: "([\d-]+)", renewal_date: "([\d-]+)"', text, re.DOTALL
        )
        assert m, p.id
        assert m.group(1) == p.facts.notice_date.isoformat(), p.id
        assert m.group(2) == p.facts.renewal_date.isoformat(), p.id


def test_frontend_jordan_matches_the_backend():
    """mock.ts carries a JSON copy of the backend Jordan persona. Only the display name differs."""
    text = MOCK_TS.read_text(encoding="utf-8")
    start = text.index("const JORDAN: Persona = ") + len("const JORDAN: Persona = ")
    end = text.index("} as Persona;", start) + 1
    front = json.loads(text[start:end])
    back = JORDAN.model_dump(mode="json")
    for doc in back["documents"]:
        doc.pop("demo")  # set by the server on each response; the frontend copy does not carry it
    assert {k for k in back if back[k] != front.get(k)} == {"name"}
