"""Reminders (.ics) and the hours and income roll-up."""

import re
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rules import medicaid, snap
from app.rules.base import WORK_HOURS_PER_MONTH
from app.rules.engine import NOTICE_RESPONSE_DAYS
from app.schemas import Facts, Lang, Program
from app.services.reminders import (
    ALARM_DAYS_BEFORE,
    ReminderRequest,
    build_events,
    fold,
    render_ics,
)
from app.services.rollup import SCHOOL_HOURS_PER_CREDIT, WEEKS_PER_MONTH, RollupRequest, rollup

client = TestClient(app)
FRONTEND_LIB = Path(__file__).resolve().parents[2] / "frontend" / "lib"


# ---------- reminders ----------


def ics(body: dict):
    res = client.post("/api/reminders/ics", json=body)
    return res


def unfold(text: str) -> list[str]:
    return text.replace("\r\n ", "").split("\r\n")


def test_ics_basic_shape_and_headers():
    res = ics({"renewal_date": "2027-06-30", "lang": "en"})
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("text/calendar")
    assert "attachment" in res.headers["content-disposition"]
    assert res.headers["cache-control"] == "no-store"
    body = res.text
    assert body.startswith("BEGIN:VCALENDAR\r\n")
    assert body.endswith("END:VCALENDAR\r\n")
    assert "\n" not in body.replace("\r\n", "")  # CRLF only
    lines = unfold(body)
    assert "DTSTART;VALUE=DATE:20270630" in lines
    assert "DTEND;VALUE=DATE:20270701" in lines
    assert any(re.fullmatch(r"DTSTAMP:\d{8}T\d{6}Z", ln) for ln in lines)
    assert any(ln.startswith("UID:") and ln.endswith("@coveragekeeper.invalid") for ln in lines)


def test_ics_alarms_at_30_14_7_1_days():
    lines = unfold(ics({"renewal_date": "2027-06-30"}).text)
    triggers = [ln for ln in lines if ln.startswith("TRIGGER")]
    assert triggers == [f"TRIGGER;RELATED=START:-P{n}D" for n in (30, 14, 7, 1)]
    assert ALARM_DAYS_BEFORE == (30, 14, 7, 1)


def test_ics_lines_folded_at_75_octets_without_splitting_characters():
    text = ics({"renewal_date": "2027-06-30", "lang": "es"}).text
    for raw in text.split("\r\n"):
        assert len(raw.encode("utf-8")) <= 75
    # Unfolded text is valid UTF-8 with the accents intact.
    assert "Renovación" in "\n".join(unfold(text))
    long = "é" * 100
    folded = fold("SUMMARY:" + long).split("\r\n ")
    assert "".join(folded) == "SUMMARY:" + long
    assert all(len(p.encode()) <= 75 for p in folded)


def test_ics_escapes_text():
    # Descriptions contain commas, semicolons never, newlines always.
    lines = unfold(ics({"renewal_date": "2027-06-30"}).text)
    desc = next(ln for ln in lines if ln.startswith("DESCRIPTION:") and "pay stubs" in ln)
    assert "\\n\\n" in desc
    assert "\\," in desc or "," not in desc


def test_ics_parses_with_icalendar_library():
    icalendar = pytest.importorskip("icalendar")
    res = ics(
        {
            "facts": {"programs": ["medicaid", "snap"], "renewal_date": "2027-06-30"},
            "notice_date": "2026-12-01",
            "snap_denial_date": "2026-12-05",
            "lang": "en",
        }
    )
    cal = icalendar.Calendar.from_ical(res.content)
    events = [c for c in cal.walk() if c.name == "VEVENT"]
    assert len(events) == 4  # renewal, 2 notices, 1 hearing
    for ev in events:
        alarms = [c for c in ev.walk() if c.name == "VALARM"]
        assert len(alarms) == 4
        assert ev["UID"] and ev["DTSTAMP"]
    uids = {str(e["UID"]) for e in events}
    assert len(uids) == 4
    text = " ".join(str(e["DESCRIPTION"]) for e in events)
    assert "pay stubs" in text and "enrollment letter" in text
    assert "1-877-395-8930" in text


def test_ics_deadlines_come_from_the_rules_code():
    events = build_events(
        ReminderRequest(
            notice_date=date(2026, 12, 1),
            snap_denial_date=date(2026, 12, 5),
            programs=[Program.medicaid, Program.snap],
        )
    )
    by_kind = {e.kind: e.day for e in events}
    assert (by_kind["notice-medicaid"] - date(2026, 12, 1)).days == medicaid.NOTICE_RESPONSE_DAYS
    assert (by_kind["notice-snap"] - date(2026, 12, 1)).days == snap.NOTICE_RESPONSE_DAYS
    assert (by_kind["hearing"] - date(2026, 12, 5)).days == snap.SNAP_FAIR_HEARING_DAYS
    assert NOTICE_RESPONSE_DAYS[Program.medicaid] == 30


def test_ics_leaves_out_unknown_dates_and_never_invents():
    assert ics({}).status_code == 422
    assert ics({"facts": {"programs": ["medicaid"]}}).status_code == 422
    events = build_events(ReminderRequest(renewal_date=date(2027, 6, 30)))
    assert [e.kind for e in events] == ["renewal"]


def test_ics_explicit_dates_win_over_facts():
    events = build_events(
        ReminderRequest(facts=Facts(renewal_date=date(2027, 1, 1)), renewal_date=date(2027, 6, 30))
    )
    assert events[0].day == date(2027, 6, 30)


def test_ics_spanish_text():
    text = "\n".join(unfold(ics({"renewal_date": "2027-06-30", "lang": "es"}).text))
    assert "talones de pago" in text
    assert "30 de junio de 2027" in text
    assert "carta de inscripción" in text


def test_ics_is_stable_and_stores_nothing():
    now = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
    events = build_events(ReminderRequest(renewal_date=date(2027, 6, 30)))
    assert render_ics(events, Lang.en, now) == render_ics(events, Lang.en, now)
    assert "DTSTAMP:20261211T120000Z" in render_ics(events, Lang.en, now)


def test_ics_copy_style():
    text = "\n".join(unfold(ics({"renewal_date": "2027-06-30"}).text))
    assert chr(0x2014) not in text


# ---------- roll-up ----------


def post(entries, as_of=None, other_income=0, **more):
    """`other_income=0`: nobody else in the household has income, so own pay is household
    income. Pass None for "not known" (see test_rollup_household_income_*)."""
    body = {"entries": entries, **more}
    if as_of:
        body["as_of"] = as_of
    if other_income is not None:
        body["other_household_income"] = other_income
    return client.post("/api/rollup", json=body)


def row(res, month):
    return next(m for m in res.json()["months"] if m["month"] == month)


def test_rollup_uses_engine_constants():
    r = post([{"kind": "shift", "date": "2027-01-05", "hours": 8, "pay": 80}]).json()
    assert r["hours_threshold"] == WORK_HOURS_PER_MONTH == 80
    assert r["income_threshold"] == medicaid.INCOME_THRESHOLD == 580


def test_rollup_aggregates_across_month_boundaries():
    shifts = [
        {"kind": "shift", "date": "2027-01-31", "hours": 40, "pay": 300},
        {"kind": "shift", "date": "2027-02-01", "hours": 40, "pay": 300},
        {"kind": "shift", "date": "2027-02-28", "hours": 40, "pay": 300},
        {"kind": "shift", "date": "2027-03-01", "hours": 10, "pay": 70},
    ]
    res = post(shifts)
    assert [m["month"] for m in res.json()["months"]] == ["2027-01", "2027-02", "2027-03"]
    jan, feb, mar = (row(res, m) for m in ("2027-01", "2027-02", "2027-03"))
    assert jan["total_hours"] == 40 and jan["status"] == "below"
    assert feb["total_hours"] == 80 and feb["income"] == 600
    assert feb["status"] == "met" and feb["counts_via"] == ["hours", "income"]
    assert mar["status"] == "below"
    assert res.json()["months_below"] == ["2027-01", "2027-03"]
    assert res.json()["months_met"] == ["2027-02"]


def test_rollup_hours_or_income_either_is_enough():
    # 20 hours at 30 dollars an hour: income reaches 600, hours do not.
    hi = post([{"kind": "shift", "date": "2027-04-10", "hours": 20, "pay": 600}])
    m = row(hi, "2027-04")
    assert m["status"] == "met" and m["counts_via"] == ["income"]
    # 90 hours at 5 dollars: hours reach 80, income does not.
    lo = post([{"kind": "shift", "date": "2027-04-10", "hours": 90, "pay": 450}])
    m = row(lo, "2027-04")
    assert m["status"] == "met" and m["counts_via"] == ["hours"]


def test_rollup_shortfall_and_citations():
    m = row(post([{"kind": "shift", "date": "2027-05-02", "hours": 50, "pay": 400}]), "2027-05")
    assert m["status"] == "below"
    assert m["shortfall_hours"] == 30
    assert m["shortfall_income"] == 180
    ids = {h["rule_id"] for h in m["hits"]}
    assert ids == {"MA-CE-HOURS", "MA-CE-INCOME"}
    assert all(h["citation_url"].startswith("https://www.ecfr.gov") for h in m["hits"])


def test_rollup_combines_work_school_volunteer_training():
    entries = [
        {"kind": "shift", "date": "2027-06-03", "hours": 20, "pay": 150},
        {"kind": "volunteer", "date": "2027-06-10", "hours": 20},
        {"kind": "training", "start_month": "2027-06", "hours": 20},
        {"kind": "school", "start_month": "2027-06", "credit_hours": 1},
    ]
    m = row(post(entries), "2027-06")
    school = round(1 * SCHOOL_HOURS_PER_CREDIT * WEEKS_PER_MONTH, 2)
    assert m["school_hours"] == school
    assert m["total_hours"] == round(60 + school, 2)
    assert m["status"] == "below"
    entries[3]["credit_hours"] = 2
    assert row(post(entries), "2027-06")["status"] == "met"


def test_rollup_seasonal_total_is_averaged_over_the_period():
    res = post(
        [
            {
                "kind": "seasonal",
                "start_month": "2027-06",
                "end_month": "2027-08",
                "hours": 300,
                "pay": 2400,
            }
        ]
    )
    for mo in ("2027-06", "2027-07", "2027-08"):
        m = row(res, mo)
        assert m["work_hours"] == 100 and m["income"] == 800 and m["status"] == "met"


def test_rollup_unknown_inputs_are_unknown_not_zero():
    # Hours left blank: cannot say short.
    m = row(post([{"kind": "shift", "date": "2027-07-01", "pay": 100}]), "2027-07")
    assert m["status"] == "unknown" and m["hours_complete"] is False
    assert m["shortfall_hours"] is None
    # Known part already reaches the line: still met.
    ok = row(
        post(
            [
                {"kind": "shift", "date": "2027-07-01", "hours": 85, "pay": 100},
                {"kind": "shift", "date": "2027-07-02", "pay": 100},
            ]
        ),
        "2027-07",
    )
    assert ok["status"] == "met" and ok["counts_via"] == ["hours"]
    # A month in the middle with nothing entered is unknown, not zero.
    res = post(
        [
            {"kind": "shift", "date": "2027-07-01", "hours": 90, "pay": 700},
            {"kind": "shift", "date": "2027-09-01", "hours": 90, "pay": 700},
        ]
    )
    gap = row(res, "2027-08")
    assert gap["no_entries"] is True and gap["status"] == "unknown"
    assert res.json()["months_unknown"] == ["2027-08"]


def test_rollup_missing_pay_blocks_a_short_verdict():
    m = row(post([{"kind": "shift", "date": "2027-07-01", "hours": 10}]), "2027-07")
    assert m["status"] == "unknown"  # income not known, hours alone are below 80
    m = row(
        post([{"kind": "volunteer", "date": "2027-07-01", "hours": 10}]),
        "2027-07",
    )
    assert m["status"] == "below"  # no work entry, so income is a known zero


def test_rollup_partial_month_is_not_called_short():
    res = post(
        [{"kind": "shift", "date": "2027-02-03", "hours": 20, "pay": 100}], as_of="2027-02-10"
    )
    m = row(res, "2027-02")
    assert m["partial"] is True and m["status"] == "in_progress"
    assert m["shortfall_hours"] == 60
    assert res.json()["months_below"] == [] and res.json()["months_in_progress"] == ["2027-02"]
    # Once the month is over it is below the line.
    done = post(
        [{"kind": "shift", "date": "2027-02-03", "hours": 20, "pay": 100}], as_of="2027-03-02"
    )
    assert row(done, "2027-02")["status"] == "below"
    # A partial month that already reaches the line is met.
    met = post([{"kind": "shift", "date": "2027-02-03", "hours": 80, "pay": 1}], as_of="2027-02-10")
    assert row(met, "2027-02")["status"] == "met"


def test_rollup_never_predicts_coverage():
    res = post([{"kind": "shift", "date": "2027-02-03", "hours": 20, "pay": 100}])
    blob = res.text.lower()
    for phrase in ("will keep", "will lose", "you will lose", "you will keep", "lose coverage"):
        assert phrase not in blob
    assert "does not decide your coverage" in res.json()["note"]
    assert res.json()["decided_by"] == "rules-engine"


def test_rollup_validation():
    assert post([]).json()["months"] == []
    assert post([{"kind": "seasonal", "hours": 5}]).status_code == 422
    assert post([{"kind": "shift", "hours": 5}]).status_code == 422
    assert post([{"kind": "shift", "date": "2027-01-01", "hours": -1}]).status_code == 422
    assert post([{"kind": "school", "start_month": "2027-13"}]).status_code == 422
    far = [
        {"kind": "shift", "date": "2020-01-01", "hours": 1, "pay": 1},
        {"kind": "shift", "date": "2027-01-01", "hours": 1, "pay": 1},
    ]
    assert post(far).status_code == 422


def test_rollup_function_matches_route():
    req = RollupRequest.model_validate(
        {"entries": [{"kind": "shift", "date": "2027-01-05", "hours": 8, "pay": 80}]}
    )
    assert (
        rollup(req).model_dump(mode="json") == post(req.model_dump(mode="json")["entries"], other_income=None).json()
    )


# ---------- browser and backend agree ----------


def ts_consts(name: str) -> dict[str, float]:
    src = (FRONTEND_LIB / name).read_text(encoding="utf-8")
    return {k: float(v) for k, v in re.findall(r"export const (\w+) = ([\d.]+);", src)}


def test_frontend_constants_match_backend():
    c = ts_consts("ring1-constants.ts")
    assert c["WORK_HOURS_PER_MONTH"] == WORK_HOURS_PER_MONTH
    assert c["INCOME_THRESHOLD"] == medicaid.INCOME_THRESHOLD
    assert c["MEDICAID_NOTICE_RESPONSE_DAYS"] == medicaid.NOTICE_RESPONSE_DAYS
    assert c["SNAP_NOTICE_RESPONSE_DAYS"] == snap.NOTICE_RESPONSE_DAYS
    assert c["SNAP_FAIR_HEARING_DAYS"] == snap.SNAP_FAIR_HEARING_DAYS
    assert c["SCHOOL_HOURS_PER_CREDIT"] == SCHOOL_HOURS_PER_CREDIT
    assert c["WEEKS_PER_MONTH"] == WEEKS_PER_MONTH
    assert [
        int(x)
        for x in re.findall(
            r"\d+",
            (FRONTEND_LIB / "ring1-constants.ts")
            .read_text()
            .split("ALARM_DAYS_BEFORE")[1]
            .split("]")[0],
        )
    ] == list(ALARM_DAYS_BEFORE)
