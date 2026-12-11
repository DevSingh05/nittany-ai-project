"""Calendar reminders for renewal and notice deadlines: POST /api/reminders/ics.

Privacy: nothing is stored, logged or kept. The request is turned into an iCalendar file (RFC 5545)
and sent straight back. The person saves the file and keeps it on their own device.

Dates come only from the rules code (engine.py, medicaid.py, snap.py) and from the dates the person
gives us. A date we cannot work out is left out. We never guess one.
"""

from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel

from app.rules.engine import NOTICE_RESPONSE_DAYS, fair_hearing_deadline
from app.schemas import Facts, Lang, Program
from app.services.packet import COMPASS_URL, SCSC_PHILLY, SCSC_PHONE

router = APIRouter(prefix="/api", tags=["reminders"])

# Alarms fire this many days before each date. A product choice, not a legal date.
ALARM_DAYS_BEFORE = (30, 14, 7, 1)

PRODID = "-//CoverageKeeper//Reminders//EN"
UID_DOMAIN = "coveragekeeper.invalid"


class ReminderRequest(BaseModel):
    """Send `facts` (from the app) or explicit dates. Explicit dates win over facts."""

    facts: Facts | None = None
    renewal_date: date | None = None
    notice_date: date | None = None
    snap_denial_date: date | None = None
    programs: list[Program] | None = None
    lang: Lang = Lang.en


class Event:
    def __init__(self, kind: str, day: date, summary: str, description: str):
        self.kind = kind
        self.day = day
        self.summary = summary
        self.description = description


# ---------- text ----------

PROGRAM_NAME = {Program.medicaid: "Medicaid", Program.snap: "SNAP"}

TEXT = {
    "renewal_summary": {
        Lang.en: "Renewal due: {programs}",
        Lang.es: "Renovación vence: {programs}",
    },
    "renewal_body": {
        Lang.en: "Your {programs} renewal is due on {d}.",
        Lang.es: "Su renovación de {programs} vence el {d}.",
    },
    "notice_summary": {
        Lang.en: "Answer your {program} notice",
        Lang.es: "Responda a su aviso de {program}",
    },
    "notice_body": {
        Lang.en: "The last day to answer your {program} notice is {d}. That is {n} days from the "
        "date printed on the notice.",
        Lang.es: "El último día para responder a su aviso de {program} es el {d}. Son {n} días "
        "desde la fecha impresa en el aviso.",
    },
    "hearing_summary": {
        Lang.en: "Last day to ask for a SNAP fair hearing",
        Lang.es: "Último día para pedir una audiencia imparcial de SNAP",
    },
    "hearing_body": {
        Lang.en: "The last day to ask for a SNAP fair hearing is {d}. That is {n} days from the "
        "date of the action on your SNAP notice.",
        Lang.es: "El último día para pedir una audiencia imparcial de SNAP es el {d}. Son {n} "
        "días desde la fecha de la acción en su aviso de SNAP.",
    },
    "gather": {
        Lang.en: "What to gather: your latest pay stubs, and an enrollment letter from your "
        "school if you are a student. Add any other proof of work, volunteering or job training "
        "hours.",
        Lang.es: "Qué reunir: sus talones de pago más recientes y, si es estudiante, una carta "
        "de inscripción de su escuela. Agregue cualquier otra prueba de horas de trabajo, "
        "voluntariado o capacitación laboral.",
    },
    "send": {
        Lang.en: "Where to send it: your County Assistance Office, or upload it on COMPASS "
        "({compass}). Statewide Customer Service Center {phone} ({philly} in Philadelphia).",
        Lang.es: "Dónde enviarlo: su Oficina de Asistencia del Condado, o súbalo en COMPASS "
        "({compass}). Centro de Servicio al Cliente estatal {phone} ({philly} en Filadelfia).",
    },
    "keep_copy": {
        Lang.en: "Keep a copy of everything you send.",
        Lang.es: "Guarde una copia de todo lo que envíe.",
    },
    "alarm": {
        Lang.en: "{summary}: {n} days to go",
        Lang.es: "{summary}: faltan {n} días",
    },
    "alarm_one": {
        Lang.en: "{summary}: 1 day to go",
        Lang.es: "{summary}: falta 1 día",
    },
    "cal_name": {
        Lang.en: "CoverageKeeper reminders",
        Lang.es: "Recordatorios de CoverageKeeper",
    },
    "info_only": {
        Lang.en: "This is information, not a legal decision. Confirm dates with your County "
        "Assistance Office.",
        Lang.es: "Esto es información, no una decisión legal. Confirme las fechas con su "
        "Oficina de Asistencia del Condado.",
    },
}

_MONTHS_ES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]


def _fmt_date(d: date, lang: Lang) -> str:
    if lang == Lang.es:
        return f"{d.day} de {_MONTHS_ES[d.month - 1]} de {d.year}"
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def _programs_label(programs: list[Program], lang: Lang) -> str:
    sep = " y " if lang == Lang.es else " and "
    return sep.join(PROGRAM_NAME[p] for p in programs)


def _tail(lang: Lang) -> str:
    return "\n\n".join(
        [
            TEXT["gather"][lang],
            TEXT["send"][lang].format(compass=COMPASS_URL, phone=SCSC_PHONE, philly=SCSC_PHILLY),
            TEXT["keep_copy"][lang],
            TEXT["info_only"][lang],
        ]
    )


# ---------- which dates ----------


def build_events(req: ReminderRequest) -> list[Event]:
    """One event per date we can name. Unknown dates are left out."""
    facts = req.facts or Facts()
    renewal = req.renewal_date or facts.renewal_date
    notice = req.notice_date or facts.notice_date
    denial = req.snap_denial_date or facts.snap_denial_date
    programs = req.programs or facts.programs
    lang = req.lang
    tail = _tail(lang)
    events: list[Event] = []

    if renewal is not None and programs:
        label = _programs_label(programs, lang)
        summary = TEXT["renewal_summary"][lang].format(programs=label)
        body = TEXT["renewal_body"][lang].format(programs=label, d=_fmt_date(renewal, lang))
        events.append(Event("renewal", renewal, summary, f"{body}\n\n{tail}"))

    if notice is not None:
        for program in programs:
            days = NOTICE_RESPONSE_DAYS[program]
            due = notice + timedelta(days=days)
            name = PROGRAM_NAME[program]
            summary = TEXT["notice_summary"][lang].format(program=name)
            body = TEXT["notice_body"][lang].format(program=name, d=_fmt_date(due, lang), n=days)
            events.append(Event(f"notice-{program.value}", due, summary, f"{body}\n\n{tail}"))

    if denial is not None:
        by = fair_hearing_deadline(denial)
        summary = TEXT["hearing_summary"][lang]
        body = TEXT["hearing_body"][lang].format(d=_fmt_date(by, lang), n=(by - denial).days)
        events.append(Event("hearing", by, summary, f"{body}\n\n{tail}"))

    return sorted(events, key=lambda e: e.day)


# ---------- RFC 5545 writer ----------


def escape_text(s: str) -> str:
    """Escape a TEXT value (RFC 5545 section 3.3.11)."""
    s = s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return s.replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n")


def fold(line: str) -> str:
    """Fold a content line at 75 octets, never splitting a UTF-8 character (section 3.1)."""
    out: list[str] = []
    cur = ""
    cur_len = 0
    limit = 75
    for ch in line:
        n = len(ch.encode("utf-8"))
        if cur_len + n > limit:
            out.append(cur)
            cur, cur_len, limit = ch, n, 74  # continuation lines start with one space
        else:
            cur += ch
            cur_len += n
    out.append(cur)
    return "\r\n ".join(out)


def _uid(event: Event) -> str:
    # Stable for the same kind and date, so importing twice updates instead of duplicating.
    # Same FNV-1a recipe as frontend/lib/ring1-ics.ts, so the file matches the one the browser makes.
    text = f"{event.kind}|{event.day.isoformat()}"
    out = ""
    for seed in (0x811C9DC5, 0x01000193):
        h = seed
        for ch in text:
            h = ((h ^ ord(ch)) * 0x01000193) & 0xFFFFFFFF
        out += f"{h:08x}"
    return f"{out}@{UID_DOMAIN}"


def render_ics(events: list[Event], lang: Lang, now: datetime | None = None) -> str:
    stamp = (now or datetime.now(UTC)).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{PRODID}",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escape_text(TEXT['cal_name'][lang])}",
    ]
    for e in events:
        lines += [
            "BEGIN:VEVENT",
            f"UID:{_uid(e)}",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{e.day.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{(e.day + timedelta(days=1)).strftime('%Y%m%d')}",
            f"SUMMARY:{escape_text(e.summary)}",
            f"DESCRIPTION:{escape_text(e.description)}",
            "TRANSP:TRANSPARENT",
        ]
        for n in ALARM_DAYS_BEFORE:
            key = "alarm_one" if n == 1 else "alarm"
            lines += [
                "BEGIN:VALARM",
                "ACTION:DISPLAY",
                f"DESCRIPTION:{escape_text(TEXT[key][lang].format(summary=e.summary, n=n))}",
                f"TRIGGER;RELATED=START:-P{n}D",
                "END:VALARM",
            ]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    return "".join(fold(line) + "\r\n" for line in lines)


@router.post("/reminders/ics")
def reminders_ics(req: ReminderRequest) -> Response:
    """Return a .ics file. Nothing is stored or logged."""
    events = build_events(req)
    if not events:
        raise HTTPException(
            status_code=422,
            detail="No dates to remind about. Send renewal_date, notice_date or snap_denial_date.",
        )
    return Response(
        content=render_ics(events, req.lang),
        media_type="text/calendar; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="coveragekeeper-reminders.ics"',
            "Cache-Control": "no-store",
        },
    )
