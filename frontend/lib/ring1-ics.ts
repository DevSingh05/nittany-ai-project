// Builds the reminders calendar file (RFC 5545) in the browser. Same logic and text as
// backend/app/services/reminders.py, so the file is the same with or without the server.
// Nothing leaves the device and nothing is stored.

import {
  ALARM_DAYS_BEFORE,
  COMPASS_URL,
  MEDICAID_NOTICE_RESPONSE_DAYS,
  SCSC_PHILLY,
  SCSC_PHONE,
  SNAP_FAIR_HEARING_DAYS,
  SNAP_NOTICE_RESPONSE_DAYS,
} from "./ring1-constants";
import type { Facts, Lang, Program } from "./types";

export interface ReminderInput {
  facts?: Facts | null;
  renewal_date?: string | null;
  notice_date?: string | null;
  snap_denial_date?: string | null;
  programs?: Program[] | null;
  lang: Lang;
}

export interface ReminderEvent {
  kind: string;
  day: string; // YYYY-MM-DD
  summary: string;
  description: string;
}

const PROGRAM_NAME: Record<Program, string> = { medicaid: "Medicaid", snap: "SNAP" };
const NOTICE_DAYS: Record<Program, number> = {
  medicaid: MEDICAID_NOTICE_RESPONSE_DAYS,
  snap: SNAP_NOTICE_RESPONSE_DAYS,
};

const TEXT = {
  renewalSummary: { en: "Renewal due: {programs}", es: "Renovación vence: {programs}" },
  renewalBody: { en: "Your {programs} renewal is due on {d}.", es: "Su renovación de {programs} vence el {d}." },
  noticeSummary: { en: "Answer your {program} notice", es: "Responda a su aviso de {program}" },
  noticeBody: {
    en: "The last day to answer your {program} notice is {d}. That is {n} days from the date printed on the notice.",
    es: "El último día para responder a su aviso de {program} es el {d}. Son {n} días desde la fecha impresa en el aviso.",
  },
  hearingSummary: {
    en: "Last day to ask for a SNAP fair hearing",
    es: "Último día para pedir una audiencia imparcial de SNAP",
  },
  hearingBody: {
    en: "The last day to ask for a SNAP fair hearing is {d}. That is {n} days from the date of the action on your SNAP notice.",
    es: "El último día para pedir una audiencia imparcial de SNAP es el {d}. Son {n} días desde la fecha de la acción en su aviso de SNAP.",
  },
  gather: {
    en: "What to gather: your latest pay stubs, and an enrollment letter from your school if you are a student. Add any other proof of work, volunteering or job training hours.",
    es: "Qué reunir: sus talones de pago más recientes y, si es estudiante, una carta de inscripción de su escuela. Agregue cualquier otra prueba de horas de trabajo, voluntariado o capacitación laboral.",
  },
  send: {
    en: "Where to send it: your County Assistance Office, or upload it on COMPASS ({compass}). Statewide Customer Service Center {phone} ({philly} in Philadelphia).",
    es: "Dónde enviarlo: su Oficina de Asistencia del Condado, o súbalo en COMPASS ({compass}). Centro de Servicio al Cliente estatal {phone} ({philly} en Filadelfia).",
  },
  keepCopy: { en: "Keep a copy of everything you send.", es: "Guarde una copia de todo lo que envíe." },
  alarm: { en: "{summary}: {n} days to go", es: "{summary}: faltan {n} días" },
  alarmOne: { en: "{summary}: 1 day to go", es: "{summary}: falta 1 día" },
  calName: { en: "CoverageKeeper reminders", es: "Recordatorios de CoverageKeeper" },
  infoOnly: {
    en: "This is information, not a legal decision. Confirm dates with your County Assistance Office.",
    es: "Esto es información, no una decisión legal. Confirme las fechas con su Oficina de Asistencia del Condado.",
  },
} satisfies Record<string, Record<Lang, string>>;

const MONTHS_ES = [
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
];
const MONTHS_EN = [
  "January",
  "February",
  "March",
  "April",
  "May",
  "June",
  "July",
  "August",
  "September",
  "October",
  "November",
  "December",
];

function fill(s: string, vars: Record<string, string | number>): string {
  return s.replace(/\{(\w+)\}/g, (_, k: string) => String(vars[k]));
}

function parts(iso: string): [number, number, number] {
  const [y, m, d] = iso.split("-").map(Number);
  return [y, m, d];
}

export function addDays(iso: string, n: number): string {
  const [y, m, d] = parts(iso);
  return new Date(Date.UTC(y, m - 1, d + n)).toISOString().slice(0, 10);
}

function fmtDate(iso: string, lang: Lang): string {
  const [y, m, d] = parts(iso);
  return lang === "es" ? `${d} de ${MONTHS_ES[m - 1]} de ${y}` : `${MONTHS_EN[m - 1]} ${d}, ${y}`;
}

function tail(lang: Lang): string {
  return [
    TEXT.gather[lang],
    fill(TEXT.send[lang], { compass: COMPASS_URL, phone: SCSC_PHONE, philly: SCSC_PHILLY }),
    TEXT.keepCopy[lang],
    TEXT.infoOnly[lang],
  ].join("\n\n");
}

const isIso = (s: string | null | undefined): s is string => !!s && /^\d{4}-\d{2}-\d{2}$/.test(s);

/** One event per date we can name. Unknown dates are left out. */
export function buildEvents(req: ReminderInput): ReminderEvent[] {
  const facts = req.facts ?? {};
  const renewal = req.renewal_date ?? facts.renewal_date;
  const notice = req.notice_date ?? facts.notice_date;
  const denial = req.snap_denial_date ?? facts.snap_denial_date;
  const programs: Program[] = req.programs ?? (facts.programs && facts.programs.length ? facts.programs : ["medicaid"]);
  const lang = req.lang;
  const common = tail(lang);
  const events: ReminderEvent[] = [];

  if (isIso(renewal) && programs.length) {
    const label = programs.map((p) => PROGRAM_NAME[p]).join(lang === "es" ? " y " : " and ");
    events.push({
      kind: "renewal",
      day: renewal,
      summary: fill(TEXT.renewalSummary[lang], { programs: label }),
      description: `${fill(TEXT.renewalBody[lang], { programs: label, d: fmtDate(renewal, lang) })}\n\n${common}`,
    });
  }
  if (isIso(notice)) {
    for (const p of programs) {
      const days = NOTICE_DAYS[p];
      const due = addDays(notice, days);
      const name = PROGRAM_NAME[p];
      events.push({
        kind: `notice-${p}`,
        day: due,
        summary: fill(TEXT.noticeSummary[lang], { program: name }),
        description: `${fill(TEXT.noticeBody[lang], { program: name, d: fmtDate(due, lang), n: days })}\n\n${common}`,
      });
    }
  }
  if (isIso(denial)) {
    const by = addDays(denial, SNAP_FAIR_HEARING_DAYS);
    events.push({
      kind: "hearing",
      day: by,
      summary: TEXT.hearingSummary[lang],
      description: `${fill(TEXT.hearingBody[lang], { d: fmtDate(by, lang), n: SNAP_FAIR_HEARING_DAYS })}\n\n${common}`,
    });
  }
  return events.sort((a, b) => (a.day < b.day ? -1 : a.day > b.day ? 1 : 0));
}

export function escapeText(s: string): string {
  return s
    .replace(/\\/g, "\\\\")
    .replace(/;/g, "\\;")
    .replace(/,/g, "\\,")
    .replace(/\r\n|\r/g, "\n")
    .replace(/\n/g, "\\n");
}

const enc = new TextEncoder();

/** Fold at 75 octets without splitting a character (RFC 5545 section 3.1). */
export function fold(line: string): string {
  const out: string[] = [];
  let cur = "";
  let curLen = 0;
  let limit = 75;
  for (const ch of line) {
    const n = enc.encode(ch).length;
    if (curLen + n > limit) {
      out.push(cur);
      cur = ch;
      curLen = n;
      limit = 74;
    } else {
      cur += ch;
      curLen += n;
    }
  }
  out.push(cur);
  return out.join("\r\n ");
}

// Stable for the same kind and date, so importing twice updates instead of duplicating.
// FNV-1a over two seeds gives 64 bits of hex, enough for a calendar UID.
function uid(e: ReminderEvent): string {
  const text = `${e.kind}|${e.day}`;
  let out = "";
  for (const seed of [0x811c9dc5, 0x01000193]) {
    let h = seed;
    for (let i = 0; i < text.length; i++) {
      h ^= text.charCodeAt(i);
      h = Math.imul(h, 0x01000193) >>> 0;
    }
    out += h.toString(16).padStart(8, "0");
  }
  return `${out}@coveragekeeper.invalid`;
}

const compact = (iso: string) => iso.replaceAll("-", "");

export function renderIcs(events: ReminderEvent[], lang: Lang, now: Date = new Date()): string {
  const stamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d+Z$/, "Z");
  const lines = [
    "BEGIN:VCALENDAR",
    "VERSION:2.0",
    "PRODID:-//CoverageKeeper//Reminders//EN",
    "CALSCALE:GREGORIAN",
    "METHOD:PUBLISH",
    `X-WR-CALNAME:${escapeText(TEXT.calName[lang])}`,
  ];
  for (const e of events) {
    lines.push(
      "BEGIN:VEVENT",
      `UID:${uid(e)}`,
      `DTSTAMP:${stamp}`,
      `DTSTART;VALUE=DATE:${compact(e.day)}`,
      `DTEND;VALUE=DATE:${compact(addDays(e.day, 1))}`,
      `SUMMARY:${escapeText(e.summary)}`,
      `DESCRIPTION:${escapeText(e.description)}`,
      "TRANSP:TRANSPARENT",
    );
    for (const n of ALARM_DAYS_BEFORE) {
      const text = n === 1 ? TEXT.alarmOne[lang] : TEXT.alarm[lang];
      lines.push(
        "BEGIN:VALARM",
        "ACTION:DISPLAY",
        `DESCRIPTION:${escapeText(fill(text, { summary: e.summary, n }))}`,
        `TRIGGER;RELATED=START:-P${n}D`,
        "END:VALARM",
      );
    }
    lines.push("END:VEVENT");
  }
  lines.push("END:VCALENDAR");
  return lines.map((l) => `${fold(l)}\r\n`).join("");
}

/** The file as a Blob, or null when there is no date to remind about. */
export function makeIcsBlob(req: ReminderInput): Blob | null {
  const events = buildEvents(req);
  if (!events.length) return null;
  return new Blob([renderIcs(events, req.lang)], { type: "text/calendar;charset=utf-8" });
}
