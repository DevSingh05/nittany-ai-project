// OFFLINE DEMO ONLY (see lib/mock.ts). Reached only through lib/offline-demo.ts when NEXT_PUBLIC_USE_MOCKS=true.
// The offline interview. It does what the demo backend does (backend/app/ai/interview.py):
// one plain question at a time, picked from the facts the rules engine still lists as missing,
// quick replies, an "I do not know" answer that leaves the fact unknown, and a progress hint.
// The wording comes from lib/interview-copy.ts, which is generated from the backend.

import { COPY, DEMO_ORDER, MAX_QUESTIONS, QUESTION_KIND, QUESTION_POOL } from "./interview-copy";
import { engineMissing } from "./interview-engine";
import type { ChatMessage, Facts, InterviewRequest, InterviewResponse, Lang } from "./types";

type Field = keyof typeof QUESTION_POOL;
const FIELDS = Object.keys(QUESTION_POOL) as Field[];
const WEEKS_PER_MONTH = 4.33;
const MONTHLY_FIELDS = ["monthly_work_hours", "monthly_earned_income", "monthly_volunteer_hours"];

// ---------- wording ----------

const CRC_TABLE = (() => {
  const t: number[] = [];
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t.push(c >>> 0);
  }
  return t;
})();

/** Same checksum as Python's zlib.crc32, so both sides pick the same phrasing. */
function crc32(text: string): number {
  let c = 0xffffffff;
  for (const byte of new TextEncoder().encode(text)) c = CRC_TABLE[(c ^ byte) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

const pool = (field: Field, lang: Lang): readonly string[] => QUESTION_POOL[field][lang];
export const phrase = (field: Field, lang: Lang): string => {
  const options = pool(field, lang);
  return options[crc32(`${field}:${lang}`) % options.length];
};

// ---------- reading an answer ----------

// JavaScript's \b only knows ASCII letters, so "sí" needs explicit letter lookarounds.
const word = (alts: string, flags = "iu") =>
  new RegExp(`(?<![\\p{L}\\p{N}_])(?:${alts})(?![\\p{L}\\p{N}_])`, flags);
const YES = word("yes|yeah|yep|yup|sure|i do|i am|correct|s[ií]|claro|as[ií] es");
const NO = word("no|nope|nah|not|never|none|nunca|ninguno|ninguna");
const LEADING_YES = /^[^\p{L}\p{N}_]*(yes|yeah|yep|yup|s[ií])(?![\p{L}\p{N}_])/iu;
const UNSURE = /not sure|don'?t know|do not know|no s[eé](?![\p{L}])|no lo s[eé]|no estoy segur|skip|saltar|prefer not/iu;
const PER_WEEK = /\b(a|per|each|every) week|weekly|por semana|a la semana|semanal/i;
const WORK_STUDY = /work[- ]?study|estudio y trabajo|trabajo[- ]estudio/i;
const NUM = /\d[\d,]*(?:\.\d+)?/;
const WORDNUM: Record<string, number> = { zero: 0, cero: 0, none: 0, nada: 0, ninguna: 0, ninguno: 0 };

type Value = boolean | number | string | null;

export function parseAnswer(kind: string, text: string, field?: string): Value {
  const t = text.trim().toLowerCase();
  if (UNSURE.test(t)) return null;
  if (kind === "bool") {
    if (NO.test(t)) return false;
    if (YES.test(t)) return true;
    return null;
  }
  if (kind === "work_study") {
    if (LEADING_YES.test(t)) return true;
    if (NO.test(t)) return false;
    if (YES.test(t) || WORK_STUDY.test(t)) return true;
    return null;
  }
  if (kind === "level") {
    if (/less|menos/.test(t)) return "less_than_half_time";
    if (/half|medio|part/.test(t)) return "half_time";
    if (/full|completo/.test(t)) return "full_time";
    return null;
  }
  if (kind === "number") {
    const m = t.match(NUM);
    if (m) {
      let value = Number(m[0].replace(/,/g, ""));
      if (field && MONTHLY_FIELDS.includes(field) && PER_WEEK.test(t)) value = Number((value * WEEKS_PER_MONTH).toFixed(1));
      return value;
    }
    for (const [w, v] of Object.entries(WORDNUM)) if (new RegExp(`\\b${w}\\b`).test(t)) return v;
    if (NO.test(t)) return 0;
    return null;
  }
  return null;
}

const CARE_WORDS = /take care|taking care|care for|caring for|caregiver|look after|cuido|cuidar|cuidando/i;
const ILLNESS_WORDS = /dementia|alzheimer|disab|demencia|discapacidad|wheelchair|silla de ruedas|stroke/i;
const NEGATED_CARE = /\b(don'?t|do not|not|no|nunca)\b[^.]{0,12}(care|cuid)/i;

function volunteered(text: string): Facts {
  const t = text.toLowerCase();
  if (CARE_WORDS.test(t) && ILLNESS_WORDS.test(t) && !NEGATED_CARE.test(t)) return { caregiver_of_disabled_person: true };
  return {};
}

// ---------- what to ask ----------

const get = (f: Facts, k: string): unknown => (f as Record<string, unknown>)[k] ?? null;

function relevant(field: string, f: Facts): boolean {
  const snap = (f.programs ?? ["medicaid"]).includes("snap");
  if (field === "parent_of_child_under_18") return snap && f.parent_of_child_under_14 !== true;
  if (field === "pregnant") return snap && f.pregnant_or_postpartum === true;
  if (field === "va_total_disability") return f.veteran === true;
  if (field === "higher_education_student") return snap && f.enrolled_in_school === true;
  if (field === "work_study") return snap && f.higher_education_student === true;
  const student = snap && f.higher_education_student === true;
  if (["child_under_6", "child_6_to_11_without_care", "single_parent_child_under_12"].includes(field))
    return student && f.parent_of_child_under_14 === true;
  if (field === "in_approved_ce_program" || field === "receiving_tanf") return student && f.work_study !== true;
  if (field === "meal_plan_meals_per_week") return student;
  if (field === "school_enrollment_level") return f.enrolled_in_school === true;
  if (field === "monthly_volunteer_hours") return (f.monthly_work_hours ?? 0) < 80 && (f.monthly_earned_income ?? 0) < 580;
  if (field === "monthly_earned_income") return (f.monthly_work_hours ?? 0) < 80;
  return true;
}

function fieldForQuestion(text: string): Field | null {
  for (const field of FIELDS) {
    for (const lang of ["en", "es"] as const) if (pool(field, lang).some((q) => text.includes(q))) return field;
  }
  return null;
}

const askedFields = (messages: ChatMessage[]): Set<Field> =>
  new Set(messages.filter((m) => m.role === "assistant").flatMap((m) => fieldForQuestion(m.content) ?? []));

function demoPlan(f: Facts, skip: Set<string>, priority: string[] = []): Field[] {
  const first = [...new Set(priority)].filter((n): n is Field => n in QUESTION_POOL && !skip.has(n) && get(f, n) == null);
  const missing = new Set(engineMissing(f));
  const rest = (DEMO_ORDER as readonly string[]).filter(
    (n): n is Field => missing.has(n) && !skip.has(n) && !first.includes(n as Field) && get(f, n) == null && relevant(n, f),
  );
  return [...first, ...rest].slice(0, Math.max(0, MAX_QUESTIONS - skip.size));
}

function choicesFor(field: Field, lang: Lang): string[] {
  const kind = QUESTION_KIND[field];
  const unknown = COPY.unknown[lang];
  if (kind === "bool" || kind === "work_study") return [COPY.yes[lang], COPY.no[lang], unknown];
  if (kind === "level") return [...COPY.levels[lang], unknown];
  if (["monthly_work_hours", "monthly_earned_income", "monthly_volunteer_hours"].includes(field)) return ["0", unknown];
  return [unknown];
}

const numText = (v: number) =>
  Number.isInteger(v)
    ? v.toLocaleString("en-US", { maximumFractionDigits: 0 })
    : v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function ack(field: Field | null, value: Value, lang: Lang, turn: number): string {
  if ((field === "monthly_work_hours" || field === "monthly_volunteer_hours") && typeof value === "number")
    return COPY.notedHours[lang].replace("{v}", numText(value));
  if (field === "monthly_earned_income" && typeof value === "number")
    return COPY.notedMoney[lang].replace("{v}", numText(value));
  const options = COPY.acks[lang];
  return options[turn % options.length];
}

function nextAsk(req: InterviewRequest, facts: Facts): InterviewResponse | null {
  const asked = askedFields(req.messages);
  const plan = demoPlan(facts, asked, req.missing_facts);
  if (plan.length === 0) return null;
  const field = plan[0];
  const n = asked.size + 1;
  return {
    reply: phrase(field, req.lang),
    facts,
    done: false,
    field,
    choices: choicesFor(field, req.lang),
    progress: { asked: n, total: Math.max(n, Math.min(MAX_QUESTIONS, n - 1 + plan.length)) },
  };
}

export function scriptedTurn(req: InterviewRequest): InterviewResponse {
  const { lang, messages } = req;
  let facts: Facts = { ...req.facts };
  const assistant = messages.filter((m) => m.role === "assistant");
  const firstTurn = assistant.length === 0;
  const lastQ = assistant.at(-1);
  const lastA = messages.at(-1)?.role === "user" ? messages.at(-1) : undefined;
  let lead = "";

  if (lastQ && lastA) {
    const field = fieldForQuestion(lastQ.content);
    const update: Record<string, unknown> = { ...volunteered(lastA.content) };
    let value: Value = null;
    if (field) {
      value = parseAnswer(QUESTION_KIND[field], lastA.content, field);
      if (value !== null) update[field] = field === "age" && typeof value === "number" ? Math.trunc(value) : value;
    }
    facts = { ...facts, ...update };
    lead = ack(field, value, lang, assistant.length);
  }

  const step = nextAsk(req, facts);
  if (!step) {
    const stuck = engineMissing(facts).length > 0;
    return { reply: (stuck ? COPY.doneUnknown : COPY.done)[lang], facts, done: true };
  }
  step.reply = [firstTurn ? COPY.intro[lang] : lead, step.reply].filter(Boolean).join(" ");
  return step;
}
