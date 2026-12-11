// Fixture responses for all five CoverageKeeper endpoints.
// Used when NEXT_PUBLIC_USE_MOCKS=true, or when the API returns 501 / 404 or can't be reached.
// Shapes follow backend/app/schemas.py. The real rules engine (backend/app/rules) is the source of truth;
// the small evaluator below only exists so the demo makes sense without a backend.

import type {
  ChatMessage,
  DocType,
  EvaluateRequest,
  EvaluateResponse,
  ExtractedDocument,
  FactKey,
  Facts,
  InsightsResponse,
  InterviewRequest,
  InterviewResponse,
  Lang,
  PacketRequest,
  Persona,
  ProgramResult,
  RuleHit,
  Status,
} from "./types";
import { mergeFacts } from "./facts";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

// ---------- Citations ----------

const CITE = {
  medicaidLaw: "https://www.congress.gov/bill/119th-congress/house-bill/1/text",
  snapAbawd: "https://www.ecfr.gov/current/title-7/section-273.24",
  snapWorkRules: "https://www.ecfr.gov/current/title-7/section-273.7",
  snapStudents: "https://www.ecfr.gov/current/title-7/section-273.5",
};

const FEDERAL_MIN_WAGE = 7.25;
const INCOME_TEST = 80 * FEDERAL_MIN_WAGE; // $580 a month

// ---------- Personas ----------

const MARIA_DOCS: ExtractedDocument[] = [
  {
    doc_type: "dhs_notice",
    summary:
      "Your Medicaid and SNAP renewal is due by June 30, 2027. The letter says you may need to show 80 hours a month of work or other activities.",
    fields: {
      notice_type: "Renewal notice",
      programs: "Medicaid, SNAP",
      renewal_due: "2027-06-30",
      letter_date: "2026-11-18",
      county: "Blair",
    },
    facts_update: {
      programs: ["medicaid", "snap"],
      county: "Blair",
      renewal_date: "2027-06-30",
      notice_date: "2026-11-18",
    },
    confidence: 0.94,
    filename: "maria-dhs-notice.png",
    field_confidence: { notice_type: 0.97, programs: 0.95, renewal_due: 0.96, letter_date: 0.92, county: 0.99 },
    field_quotes: {
      notice_type: "NOTICE OF RENEWAL",
      renewal_due: "Your renewal must be completed by 06/30/2027",
      letter_date: "Date of notice: 11/18/2026",
      county: "Blair County Assistance Office",
    },
    needs_confirmation: [],
  },
  {
    doc_type: "paystub",
    summary: "DoorDash earnings for November 2026: about 38 hours of deliveries and $705 in pay.",
    fields: {
      employer: "DoorDash",
      pay_period: "Nov 1 – Nov 30, 2026",
      hours: 38,
      gross_pay: 705,
      self_employed: true,
    },
    facts_update: { monthly_work_hours: 38, monthly_earned_income: 705 },
    confidence: 0.88,
    filename: "maria-paystub-1.png",
    field_confidence: { employer: 0.98, pay_period: 0.95, hours: 0.9, gross_pay: 0.93, self_employed: 0.8 },
    field_quotes: {
      employer: "DoorDash Dasher earnings summary",
      pay_period: "Nov 1, 2026 – Nov 30, 2026",
      hours: "Active time: 38 hr 05 min",
      gross_pay: "Total earnings $705.12",
    },
    needs_confirmation: [],
  },
  {
    doc_type: "paystub",
    summary:
      "Cleaning payments for November 2026: 24 hours and $445. With DoorDash, that's about 62 hours and $1,150 this month.",
    fields: {
      employer: "Home cleaning clients",
      pay_period: "Nov 1 – Nov 30, 2026",
      hours: 24,
      gross_pay: 445,
      combined_monthly_hours: 62,
      combined_monthly_pay: 1150,
    },
    facts_update: { monthly_work_hours: 62, monthly_earned_income: 1150 },
    confidence: 0.81,
    filename: "maria-paystub-2.png",
    field_confidence: {
      employer: 0.9,
      pay_period: 0.93,
      hours: 0.68,
      gross_pay: 0.86,
      combined_monthly_hours: 0.71,
      combined_monthly_pay: 0.84,
    },
    field_quotes: {
      employer: "Payments from: home cleaning clients (Venmo)",
      pay_period: "Statement period 11/01/2026 to 11/30/2026",
      hours: "Hours logged: 24",
      gross_pay: "Total received $445.00",
    },
    needs_confirmation: ["hours", "combined_monthly_hours"],
  },
];

const JAMES_DOCS: ExtractedDocument[] = [
  {
    doc_type: "dhs_notice",
    summary:
      "Your Medicaid and SNAP renewal is due by May 31, 2027. DHS will check whether you meet the new work rules or qualify for an exemption.",
    fields: {
      notice_type: "Renewal notice",
      programs: "Medicaid, SNAP",
      renewal_due: "2027-05-31",
      letter_date: "2026-11-02",
      county: "Clinton",
    },
    facts_update: {
      programs: ["medicaid", "snap"],
      county: "Clinton",
      renewal_date: "2027-05-31",
      notice_date: "2026-11-02",
    },
    confidence: 0.95,
    filename: "james-dhs-notice.png",
    field_confidence: { notice_type: 0.97, programs: 0.94, renewal_due: 0.72, letter_date: 0.95, county: 0.99 },
    field_quotes: {
      notice_type: "NOTICE OF RENEWAL",
      renewal_due: "Return this form by 05/31/2027",
      letter_date: "Date of notice: 11/02/2026",
      county: "Clinton County Assistance Office",
    },
    needs_confirmation: ["renewal_due"],
  },
];

const PRIYA_DOCS: ExtractedDocument[] = [
  {
    doc_type: "school_enrollment",
    summary: "Penn State Altoona says you are enrolled half-time (7 credits) for Spring 2027.",
    fields: {
      school: "Penn State Altoona",
      term: "Spring 2027",
      credits: 7,
      enrollment_status: "Half-time",
    },
    facts_update: { enrolled_in_school: true, school_enrollment_level: "half_time" },
    confidence: 0.97,
    filename: "priya-enrollment-letter.png",
    field_confidence: { school: 0.98, term: 0.97, credits: 0.95, enrollment_status: 0.93 },
    field_quotes: {
      school: "Penn State Altoona, Office of the Registrar",
      term: "Spring Semester 2027",
      credits: "Credits scheduled: 7.0",
      enrollment_status: "Enrollment status: Half-time",
    },
    needs_confirmation: [],
  },
  {
    doc_type: "paystub",
    summary: "Campus dining pay stub: 10 hours this month and $145 before taxes.",
    fields: {
      employer: "Penn State Food Services",
      pay_period: "Nov 2026",
      hours: 10,
      gross_pay: 145,
      work_study: false,
    },
    facts_update: { monthly_work_hours: 10, monthly_earned_income: 145 },
    confidence: 0.92,
    filename: "priya-paystub.png",
    field_confidence: { employer: 0.96, pay_period: 0.9, hours: 0.88, gross_pay: 0.94, work_study: 0.62 },
    field_quotes: {
      employer: "Penn State Food Services – Port Sky Cafe",
      hours: "Regular hours 10.00",
      gross_pay: "Gross pay $145.00",
    },
    needs_confirmation: ["work_study"],
  },
];

// Mirrors the backend Jordan persona (GET /api/personas), so the demo works offline.
const JORDAN: Persona = {
  "id": "jordan",
  "name": "Jordan",
  "tagline": "20, Penn State Altoona sophomore (fictional). First-gen, Work-Study job 8 hr/week, denied SNAP for being a student.",
  "facts": {
    "age": 20,
    "programs": [
      "medicaid",
      "snap"
    ],
    "county": "Blair",
    "monthly_work_hours": 34.4,
    "monthly_earned_income": 412.8,
    "monthly_volunteer_hours": 0.0,
    "monthly_job_training_hours": 0.0,
    "enrolled_in_school": true,
    "school_enrollment_level": "half_time",
    "higher_education_student": true,
    "work_study": true,
    "receiving_tanf": false,
    "in_approved_ce_program": false,
    "child_under_6": null,
    "child_6_to_11_without_care": null,
    "single_parent_child_under_12": null,
    "meal_plan_meals_per_week": 0.0,
    "parent_of_child_under_14": false,
    "parent_of_child_under_18": false,
    "caregiver_of_disabled_person": false,
    "pregnant_or_postpartum": false,
    "pregnant": false,
    "medically_frail": false,
    "has_disability": false,
    "in_sud_treatment": false,
    "recent_hospital_or_inpatient": false,
    "veteran": false,
    "va_total_disability": null,
    "tribal_member": false,
    "recently_incarcerated": false,
    "receiving_unemployment": false,
    "homeless": false,
    "former_foster_youth_under_26": false,
    "renewal_date": "2027-06-30",
    "notice_date": null,
    "snap_denied": true,
    "snap_denial_date": "2026-12-01"
  },
  "documents": [
    {
      "doc_type": "financial_aid_offer",
      "summary": "Financial aid offer for the 2026-2027 award year. Jordan is enrolled half-time (9 credits) for Fall 2026 and has a Federal Work-Study award of $2,500.",
      "fields": {
        "school": "Mountain Laurel University, Altoona Campus (sample)",
        "student": "Jordan Ellis",
        "award_year": "2026-2027",
        "term": "Fall 2026",
        "enrollment_status": "half_time",
        "credits": 9,
        "work_study_award": 2500,
        "federal_pell_grant": 3100,
        "offer_date": "2026-07-15"
      },
      "facts_update": {
        "age": null,
        "programs": [
          "medicaid"
        ],
        "county": null,
        "monthly_work_hours": null,
        "monthly_earned_income": null,
        "monthly_volunteer_hours": null,
        "monthly_job_training_hours": null,
        "enrolled_in_school": true,
        "school_enrollment_level": "half_time",
        "higher_education_student": true,
        "work_study": true,
        "receiving_tanf": null,
        "in_approved_ce_program": null,
        "child_under_6": null,
        "child_6_to_11_without_care": null,
        "single_parent_child_under_12": null,
        "meal_plan_meals_per_week": null,
        "parent_of_child_under_14": null,
        "parent_of_child_under_18": null,
        "caregiver_of_disabled_person": null,
        "pregnant_or_postpartum": null,
        "pregnant": null,
        "medically_frail": null,
        "has_disability": null,
        "in_sud_treatment": null,
        "recent_hospital_or_inpatient": null,
        "veteran": null,
        "va_total_disability": null,
        "tribal_member": null,
        "recently_incarcerated": null,
        "receiving_unemployment": null,
        "homeless": null,
        "former_foster_youth_under_26": null,
        "renewal_date": null,
        "notice_date": null,
        "snap_denied": null,
        "snap_denial_date": null
      },
      "confidence": 0.94,
      "filename": "jordan-aid-offer.png",
      "field_confidence": {
        "school": 0.96,
        "student": 0.98,
        "award_year": 0.95,
        "term": 0.93,
        "enrollment_status": 0.92,
        "credits": 0.93,
        "work_study_award": 0.95,
        "federal_pell_grant": 0.94,
        "offer_date": 0.9
      },
      "field_quotes": {
        "student": "Jordan Ellis",
        "award_year": "2026-2027",
        "enrollment_status": "Half-time (9 credits)",
        "work_study_award": "Federal Work-Study  $2,500.00",
        "federal_pell_grant": "Federal Pell Grant  $3,100.00"
      },
      "needs_confirmation": []
    },
    {
      "doc_type": "snap_notice",
      "summary": "SNAP notice dated Dec 1, 2026 denying Jordan's SNAP application. The reason given is \"college students are not eligible for SNAP.\"",
      "fields": {
        "agency": "Pennsylvania Department of Human Services (sample)",
        "recipient": "Jordan Ellis",
        "case_number": "SAMPLE-0144-2087",
        "notice_type": "denial",
        "notice_date": "2026-12-01",
        "application_date": "2026-11-10",
        "reason_text": "College students are not eligible for SNAP.",
        "county": "Blair",
        "fair_hearing_deadline_computed": "2027-03-01"
      },
      "facts_update": {
        "age": null,
        "programs": [
          "medicaid",
          "snap"
        ],
        "county": "Blair",
        "monthly_work_hours": null,
        "monthly_earned_income": null,
        "monthly_volunteer_hours": null,
        "monthly_job_training_hours": null,
        "enrolled_in_school": null,
        "school_enrollment_level": null,
        "higher_education_student": null,
        "work_study": null,
        "receiving_tanf": null,
        "in_approved_ce_program": null,
        "child_under_6": null,
        "child_6_to_11_without_care": null,
        "single_parent_child_under_12": null,
        "meal_plan_meals_per_week": null,
        "parent_of_child_under_14": null,
        "parent_of_child_under_18": null,
        "caregiver_of_disabled_person": null,
        "pregnant_or_postpartum": null,
        "pregnant": null,
        "medically_frail": null,
        "has_disability": null,
        "in_sud_treatment": null,
        "recent_hospital_or_inpatient": null,
        "veteran": null,
        "va_total_disability": null,
        "tribal_member": null,
        "recently_incarcerated": null,
        "receiving_unemployment": null,
        "homeless": null,
        "former_foster_youth_under_26": null,
        "renewal_date": null,
        "notice_date": null,
        "snap_denied": true,
        "snap_denial_date": "2026-12-01"
      },
      "confidence": 0.93,
      "filename": "jordan-snap-denial.png",
      "field_confidence": {
        "agency": 0.97,
        "recipient": 0.98,
        "case_number": 0.9,
        "notice_type": 0.95,
        "notice_date": 0.96,
        "application_date": 0.92,
        "reason_text": 0.94,
        "county": 0.95,
        "fair_hearing_deadline_computed": 0.96
      },
      "field_quotes": {
        "recipient": "Jordan Ellis",
        "case_number": "Case number: SAMPLE-0144-2087",
        "notice_type": "Your application for SNAP is DENIED",
        "notice_date": "Notice date: December 1, 2026",
        "reason_text": "College students are not eligible for SNAP."
      },
      "needs_confirmation": []
    }
  ],
  "sample_files": [
    "/demo-docs/jordan-aid-offer.png",
    "/demo-docs/jordan-snap-denial.png"
  ]
} as Persona;

export const MOCK_PERSONAS: Persona[] = [
  JORDAN,
  {
    id: "maria",
    name: "Maria",
    tagline: "34, Altoona. Gig worker: DoorDash plus house cleaning.",
    facts: { age: 34, county: "Blair", programs: ["medicaid", "snap"] },
    documents: MARIA_DOCS,
    sample_files: MARIA_DOCS.map((d) => d.filename ?? ""),
  },
  {
    id: "james",
    name: "James",
    tagline: "51, Lock Haven. Full-time caregiver for his mother, who has dementia.",
    facts: { age: 51, county: "Clinton", programs: ["medicaid", "snap"] },
    documents: JAMES_DOCS,
    sample_files: JAMES_DOCS.map((d) => d.filename ?? ""),
  },
  {
    id: "priya",
    name: "Priya",
    tagline: "22, Penn State Altoona student with a part-time campus job.",
    facts: { age: 22, county: "Blair", programs: ["medicaid", "snap"] },
    documents: PRIYA_DOCS,
    sample_files: PRIYA_DOCS.map((d) => d.filename ?? ""),
  },
];

export async function mockPersonas(): Promise<Persona[]> {
  await wait(300);
  return MOCK_PERSONAS;
}

// ---------- Document extraction ----------

function guessDocType(name: string): DocType {
  const n = name.toLowerCase();
  if (/(pay|stub|earn|wage|doordash|uber)/.test(n)) return "paystub";
  if (/(school|enroll|college|universit|registrar)/.test(n)) return "school_enrollment";
  if (/(doctor|medical|physician|clinic|health)/.test(n)) return "medical_note";
  if (/(dhs|notice|letter|renew|compass)/.test(n)) return "dhs_notice";
  return "other";
}

let extractCount = 0;

export async function mockExtract(file: File): Promise<ExtractedDocument> {
  await wait(1200);
  // Match a demo file name exactly if we have one.
  const all = [...MARIA_DOCS, ...JAMES_DOCS, ...PRIYA_DOCS];
  const known = all.find((d) => d.filename && file.name.endsWith(d.filename));
  if (known) return known;

  let type = guessDocType(file.name);
  if (type === "other") type = extractCount++ % 2 === 0 ? "dhs_notice" : "paystub";
  const base = { filename: file.name };
  switch (type) {
    case "paystub":
      return {
        ...base,
        doc_type: "paystub",
        summary: "Pay stub for the last two weeks: 36 hours and $540 before taxes.",
        fields: { employer: "Sheetz", pay_period: "Nov 16 – Nov 29, 2026", hours: 36, gross_pay: 540 },
        facts_update: { monthly_work_hours: 78, monthly_earned_income: 1170 },
        confidence: 0.86,
        field_confidence: { employer: 0.97, pay_period: 0.92, hours: 0.7, gross_pay: 0.9 },
        field_quotes: { employer: "SHEETZ INC #0412", hours: "REG 36.00", gross_pay: "GROSS PAY 540.00" },
        needs_confirmation: ["hours"],
      };
    case "school_enrollment":
      return {
        ...base,
        doc_type: "school_enrollment",
        summary: "Your school says you are enrolled half-time for Spring 2027.",
        fields: { school: "Community college", term: "Spring 2027", credits: 6, enrollment_status: "Half-time" },
        facts_update: { enrolled_in_school: true, school_enrollment_level: "half_time" },
        confidence: 0.9,
      };
    case "medical_note":
      return {
        ...base,
        doc_type: "medical_note",
        summary: "A doctor's note says you have a health condition that limits how much you can work.",
        fields: { provider: "Family medicine clinic", note_date: "2026-11-20", limits_work: true },
        facts_update: { medically_frail: true },
        confidence: 0.78,
      };
    default:
      return {
        ...base,
        doc_type: "dhs_notice",
        summary: "Your Medicaid renewal is due by June 30, 2027. You may need to show work or an exemption.",
        fields: { notice_type: "Renewal notice", programs: "Medicaid", renewal_due: "2027-06-30" },
        facts_update: { programs: ["medicaid"], renewal_date: "2027-06-30", notice_date: "2026-12-01" },
        confidence: 0.91,
      };
  }
}

// ---------- Interview ----------

type QuestionKey = Extract<
  FactKey,
  | "monthly_work_hours"
  | "caregiver_of_disabled_person"
  | "medically_frail"
  | "parent_of_child_under_14"
  | "enrolled_in_school"
>;

const QUESTIONS: Record<Lang, Record<QuestionKey, string>> = {
  en: {
    monthly_work_hours: "Do you work right now? If yes, about how many hours a month?",
    caregiver_of_disabled_person: "Do you take care of someone who has a disability or a serious illness?",
    medically_frail: "Do you have a health problem that makes it hard to work?",
    parent_of_child_under_14: "Do you live with and care for a child who is 13 or younger?",
    enrolled_in_school: "Are you in school or a job training program right now?",
  },
  es: {
    monthly_work_hours: "¿Trabaja ahora? Si es así, ¿cuántas horas al mes, más o menos?",
    caregiver_of_disabled_person: "¿Cuida a alguien que tiene una discapacidad o una enfermedad grave?",
    medically_frail: "¿Tiene un problema de salud que le hace difícil trabajar?",
    parent_of_child_under_14: "¿Vive con un niño de 13 años o menos y lo cuida?",
    enrolled_in_school: "¿Está estudiando o en un programa de capacitación ahora?",
  },
};

const QUESTION_ORDER: QuestionKey[] = [
  "monthly_work_hours",
  "caregiver_of_disabled_person",
  "medically_frail",
  "parent_of_child_under_14",
  "enrolled_in_school",
];

const COPY = {
  en: {
    hello: "Hi! I'll ask a few short questions. You can skip any of them.",
    thanks: "Thanks, got it.",
    caregiver: "Thank you for telling me. Caring for someone with a disability may count as an exemption.",
    already: "Good news: your documents already show what we need.",
    done: "That's everything I need. Tap \"See my results\" when you're ready.",
  },
  es: {
    hello: "¡Hola! Le haré unas preguntas cortas. Puede saltar cualquiera.",
    thanks: "Gracias, entendido.",
    caregiver: "Gracias por decírmelo. Cuidar a alguien con discapacidad puede contar como una exención.",
    already: "Buenas noticias: sus documentos ya muestran lo que necesitamos.",
    done: "Es todo lo que necesito. Toque \"Ver mis resultados\" cuando esté listo/a.",
  },
};

const YES = /\b(yes|yeah|yep|sure|i do|si|sí|claro)\b/i;
const NO = /\b(no|nope|not|don'?t|nunca)\b/i;

function readAnswer(key: QuestionKey, text: string, facts: Facts): Facts {
  const t = text.toLowerCase();
  const out: Facts = {};
  const careWords = /(take care|taking care|care for|caring for|caregiver|cuido|cuidar|cuidando)/.test(t);
  const illnessWords = /(dementia|alzheimer|disab|demencia|discapacidad|wheelchair|silla de ruedas|stroke)/.test(t);
  if (careWords && illnessWords) out.caregiver_of_disabled_person = true;

  if (key === "monthly_work_hours") {
    const num = t.match(/(\d+(?:\.\d+)?)/);
    if (num) {
      let hours = Number(num[1]);
      if (/(week|semana)/.test(t)) hours = Math.round(hours * 4.3);
      out.monthly_work_hours = hours;
    } else if (/(don'?t work|not working|no work|no trabajo|unemployed|desemplead)/.test(t) || /^\s*no\b/.test(t)) {
      out.monthly_work_hours = 0;
      if (facts.monthly_earned_income == null) out.monthly_earned_income = 0;
    }
  } else if (out[key] === undefined) {
    if (/not sure|no s[eé]/.test(t)) return out;
    if (YES.test(t) && !/^\s*no\b/.test(t)) out[key] = true;
    else if (NO.test(t)) out[key] = false;
  }
  if (key === "enrolled_in_school" && out.enrolled_in_school && /(half|medio)/.test(t)) {
    out.school_enrollment_level = "half_time";
  }
  return out;
}

function hasExemptionOrCompliance(f: Facts): boolean {
  return Boolean(
    f.caregiver_of_disabled_person ||
      f.medically_frail ||
      f.has_disability ||
      f.parent_of_child_under_14 ||
      f.pregnant_or_postpartum ||
      (f.monthly_work_hours ?? 0) >= 80 ||
      (f.monthly_earned_income ?? 0) >= INCOME_TEST ||
      (f.enrolled_in_school && f.school_enrollment_level && f.school_enrollment_level !== "less_than_half_time"),
  );
}

function questionFor(content: string, lang: Lang): QuestionKey | undefined {
  return QUESTION_ORDER.find((k) => content.includes(QUESTIONS[lang][k]) || content.includes(QUESTIONS.en[k]));
}

export async function mockInterview(req: InterviewRequest): Promise<InterviewResponse> {
  await wait(900);
  const res = interviewTurn(req);
  // Mirror the backend's number guard (#26): count numbers in the reply; with ?tamper=1 pretend one was wrong.
  const numbers = res.reply.match(/\d[\d,.]*/g) ?? [];
  const guard = req.tamper
    ? {
        checked: numbers.length + 1,
        verified: numbers.length,
        rejected: ["$2,400"],
        repaired: false,
        fallback_used: true,
        tampered: true,
      }
    : {
        checked: numbers.length,
        verified: numbers.length,
        rejected: [],
        repaired: false,
        fallback_used: false,
        tampered: false,
      };
  return { ...res, guard };
}

function interviewTurn(req: InterviewRequest): InterviewResponse {
  const { messages, lang } = req;
  const copy = COPY[lang];
  let facts: Facts = { ...req.facts };
  const assistantMsgs = messages.filter((m: ChatMessage) => m.role === "assistant");
  const asked = new Set(assistantMsgs.map((m) => questionFor(m.content, lang)).filter(Boolean) as QuestionKey[]);

  // Read the latest answer against the latest question.
  const last = messages[messages.length - 1];
  const lastQ = [...assistantMsgs].reverse().map((m) => questionFor(m.content, lang)).find(Boolean);
  let ack = "";
  if (last?.role === "user" && lastQ) {
    const before = facts.caregiver_of_disabled_person;
    facts = mergeFacts(facts, readAnswer(lastQ, last.content, facts));
    ack = !before && facts.caregiver_of_disabled_person ? copy.caregiver : copy.thanks;
  }

  const firstTurn = messages.length === 0;
  const next = QUESTION_ORDER.find((k) => facts[k] == null && !asked.has(k));
  const done = (hasExemptionOrCompliance(facts) && !firstTurn) || !next || asked.size >= 4;

  if (firstTurn && hasExemptionOrCompliance(facts)) {
    return { reply: `${copy.already} ${copy.done}`, facts, done: true };
  }
  if (done) return { reply: [ack, copy.done].filter(Boolean).join(" "), facts, done: true };
  const opener = firstTurn ? copy.hello : ack;
  return { reply: [opener, QUESTIONS[lang][next!]].filter(Boolean).join(" "), facts, done: false };
}

// ---------- Rules (demo-only stand-in for backend/app/rules) ----------

function hit(
  rule_id: string,
  title: string,
  met: boolean | null,
  explanation: string,
  citation_url: string,
  evidence_needed: string[] = [],
): RuleHit {
  return { rule_id, title, met, explanation, citation_url, evidence_needed };
}

function activityHours(f: Facts): number | null {
  const parts = [f.monthly_work_hours, f.monthly_volunteer_hours, f.monthly_job_training_hours];
  if (parts.every((p) => p == null)) return null;
  return parts.reduce<number>((sum, p) => sum + (p ?? 0), 0);
}

export function evaluateMedicaid(f: Facts): ProgramResult {
  const hours = activityHours(f);
  const income = f.monthly_earned_income ?? null;
  const halfTime =
    f.enrolled_in_school == null
      ? null
      : Boolean(f.enrolled_in_school && f.school_enrollment_level && f.school_enrollment_level !== "less_than_half_time");
  const health = f.medically_frail || f.has_disability ? true : f.medically_frail === false ? false : null;
  const ageExempt = f.age != null && (f.age < 19 || f.age > 64);

  const hits: RuleHit[] = [
    hit(
      "MA-WORK-80",
      "Work, training or volunteering: 80 hours a month",
      hours == null ? null : hours >= 80,
      hours == null
        ? "We don't know your monthly hours yet."
        : `You have about ${Math.round(hours)} hours a month. The rule asks for 80.`,
      CITE.medicaidLaw,
      hours != null && hours >= 80 ? ["Pay stubs or a work hours log for the last 30 days"] : [],
    ),
    hit(
      "MA-INCOME-580",
      "Earn at least $580 a month (80 hours × $7.25)",
      income == null ? null : income >= INCOME_TEST,
      income == null
        ? "We don't know your monthly earnings yet."
        : `You earn about $${Math.round(income).toLocaleString("en-US")} a month. The rule asks for at least $580.`,
      CITE.medicaidLaw,
      income != null && income >= INCOME_TEST ? ["Pay stubs or earnings statements for the last 30 days"] : [],
    ),
    hit(
      "MA-SCHOOL-HALF",
      "In school at least half-time",
      halfTime,
      halfTime == null
        ? "We don't know if you're in school."
        : halfTime
          ? "Going to school at least half-time counts toward the rule."
          : "You're not in school at least half-time.",
      CITE.medicaidLaw,
      halfTime ? ["Enrollment letter from your school showing half-time or more"] : [],
    ),
    hit(
      "MA-EX-CAREGIVER",
      "Caregiver of a person with a disability",
      f.caregiver_of_disabled_person ?? null,
      f.caregiver_of_disabled_person
        ? "People who care for someone with a serious disability don't have to meet the work rule."
        : "If you care for someone with a disability, tell us. It may count as an exemption.",
      CITE.medicaidLaw,
      f.caregiver_of_disabled_person
        ? ["A doctor's statement that the person you care for has a disability", "Proof that you live with or care for them"]
        : [],
    ),
    hit(
      "MA-EX-HEALTH",
      "Serious health condition or disability",
      health,
      health
        ? "People who are medically frail or have a disability don't have to meet the work rule."
        : "If a health problem makes it hard to work, tell us. It may count as an exemption.",
      CITE.medicaidLaw,
      health ? ["A doctor's note about your condition"] : [],
    ),
    hit(
      "MA-EX-PARENT",
      "Parent or caretaker of a child 13 or younger",
      f.parent_of_child_under_14 ?? null,
      f.parent_of_child_under_14
        ? "Parents and caretakers of a child 13 or younger don't have to meet the work rule."
        : "Parents of a child 13 or younger don't have to meet the work rule.",
      CITE.medicaidLaw,
      f.parent_of_child_under_14 ? ["The child's birth certificate or school record"] : [],
    ),
  ];
  if (ageExempt) {
    hits.unshift(
      hit("MA-EX-AGE", "Age outside 19 to 64", true, "The work rule only applies to adults 19 to 64.", CITE.medicaidLaw),
    );
  }

  const exempt =
    ageExempt || f.caregiver_of_disabled_person || health || f.parent_of_child_under_14 || f.pregnant_or_postpartum;
  const compliant = (hours ?? 0) >= 80 || (income ?? 0) >= INCOME_TEST || halfTime === true;
  const workKnown = hours != null || income != null;

  let status: Status;
  const missing: string[] = [];
  if (exempt) status = "exempt";
  else if (compliant) status = "compliant";
  else if (workKnown && f.caregiver_of_disabled_person === false && f.medically_frail === false) status = "at_risk";
  else {
    status = workKnown ? "at_risk" : "needs_info";
    if (hours == null) missing.push("monthly_work_hours");
    if (income == null) missing.push("monthly_earned_income");
    if (f.caregiver_of_disabled_person == null) missing.push("caregiver_of_disabled_person");
    if (f.medically_frail == null) missing.push("medically_frail");
  }
  return {
    program: "medicaid",
    status,
    hits,
    missing_facts: missing,
    deadline: f.renewal_date ?? "2027-07-01",
  };
}

export function evaluateSnap(f: Facts): ProgramResult {
  const hours = activityHours(f);
  const income = f.monthly_earned_income ?? null;
  // Self-employed hours can be counted as earnings ÷ federal minimum wage.
  const countedHours =
    hours == null && income == null ? null : Math.max(hours ?? 0, income != null ? income / FEDERAL_MIN_WAGE : 0);
  const halfTimeStudent = Boolean(
    f.enrolled_in_school && f.school_enrollment_level && f.school_enrollment_level !== "less_than_half_time",
  );
  const health = f.medically_frail || f.has_disability ? true : f.medically_frail === false ? false : null;
  const parent = f.parent_of_child_under_14 || f.parent_of_child_under_18 ? true : (f.parent_of_child_under_14 ?? null);

  const hits: RuleHit[] = [
    hit(
      "SNAP-ABAWD-80",
      "Work 80 hours a month (adults without dependents)",
      countedHours == null ? null : countedHours >= 80,
      countedHours == null
        ? "We don't know your monthly hours yet."
        : income != null && income / FEDERAL_MIN_WAGE > (hours ?? 0)
          ? `For self-employed work, SNAP can count your pay divided by $7.25. That's about ${Math.round(countedHours)} hours a month.`
          : `You have about ${Math.round(countedHours)} hours a month. The rule asks for 80.`,
      CITE.snapAbawd,
      countedHours != null && countedHours >= 80 ? ["Pay stubs or earnings records for the last 30 days"] : [],
    ),
    hit(
      "SNAP-EX-CAREGIVER",
      "Caring for someone who can't care for themselves",
      f.caregiver_of_disabled_person ?? null,
      f.caregiver_of_disabled_person
        ? "People who care for someone who can't care for themselves don't have to meet the SNAP work rule."
        : "If you care for someone who can't care for themselves, it may count as an exemption.",
      CITE.snapWorkRules,
      f.caregiver_of_disabled_person ? ["A doctor's statement about the person you care for"] : [],
    ),
    hit(
      "SNAP-EX-HEALTH",
      "Physically or mentally unable to work",
      health,
      health
        ? "People who can't work because of a health condition don't have to meet the SNAP work rule."
        : "If a health problem keeps you from working, it may count as an exemption.",
      CITE.snapAbawd,
      health ? ["A doctor's note about your condition"] : [],
    ),
    hit(
      "SNAP-EX-PARENT",
      "Lives with a child under 14",
      parent,
      "Adults who live with a child under 14 in their SNAP household don't have to meet this rule.",
      CITE.snapAbawd,
    ),
  ];
  if (halfTimeStudent) {
    hits.push(
      hit(
        "SNAP-STUDENT",
        "College student rules",
        null,
        "College students in school at least half-time follow special SNAP rules. You may still qualify, for example with work-study or 20 hours of work a week. Ask your county assistance office.",
        CITE.snapStudents,
        ["Enrollment letter", "Proof of work-study or another student exception, if you have one"],
      ),
    );
  }

  const exempt = f.caregiver_of_disabled_person || health || parent || (f.age != null && (f.age < 18 || f.age > 64));
  const compliant = countedHours != null && countedHours >= 80;
  let status: Status;
  const missing: string[] = [];
  if (exempt) status = "exempt";
  else if (halfTimeStudent) status = "needs_info";
  else if (compliant) status = "compliant";
  else if (countedHours != null) status = "at_risk";
  else {
    status = "needs_info";
    missing.push("monthly_work_hours", "caregiver_of_disabled_person");
  }
  return {
    program: "snap",
    status,
    hits,
    missing_facts: missing,
    deadline: f.renewal_date ?? null,
  };
}

export async function mockEvaluate(req: EvaluateRequest): Promise<EvaluateResponse> {
  await wait(700);
  const f = req.facts;
  const programs = f.programs?.length ? f.programs : ["medicaid"];
  const results: ProgramResult[] = [];
  if (programs.includes("medicaid")) results.push(evaluateMedicaid(f));
  if (programs.includes("snap")) results.push(evaluateSnap(f));
  return {
    results,
    decided_by: "rules-engine",
    decision_note: "Decision made by CoverageKeeper rules engine vdemo-2026.12, not by AI.",
    rules_version: "demo-2026.12",
    disclaimer:
      "CoverageKeeper gives information, not legal advice. Only Pennsylvania DHS can decide your benefits. These are sample results.",
  };
}

// ---------- Packet (a tiny hand-built PDF) ----------

function toLatin1(s: string): string {
  return s
    .replace(/[‘’]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/[–—]/g, "-")
    .replace(/…/g, "...")
    .replace(/×/g, "x")
    .replace(/[^\x0a\x20-\x7e\xa0-\xff]/g, "?");
}

function wrap(line: string, width = 88): string[] {
  const words = line.split(" ");
  const out: string[] = [];
  let cur = "";
  for (const w of words) {
    if ((cur + " " + w).trim().length > width) {
      out.push(cur);
      cur = w;
    } else cur = (cur + " " + w).trim();
  }
  out.push(cur);
  return out;
}

export function buildPdf(lines: { text: string; bold?: boolean; size?: number }[]): Blob {
  const pageHeight = 792;
  const top = 750;
  const bottom = 50;
  const pages: string[] = [];
  let content = "";
  let y = top;
  const flush = () => {
    pages.push(content);
    content = "";
    y = top;
  };
  for (const l of lines) {
    const size = l.size ?? 10;
    const lead = size + 4;
    for (const part of wrap(toLatin1(l.text), size > 12 ? 60 : 92)) {
      if (y - lead < bottom) flush();
      const esc = part.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
      content += `BT /${l.bold ? "F2" : "F1"} ${size} Tf 50 ${y} Td (${esc}) Tj ET\n`;
      y -= lead;
    }
  }
  flush();

  const objects: string[] = [];
  objects[1] = "<< /Type /Catalog /Pages 2 0 R >>";
  objects[3] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>";
  objects[4] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>";
  const kids: string[] = [];
  pages.forEach((c, i) => {
    const pageId = 5 + i * 2;
    const contentId = pageId + 1;
    kids.push(`${pageId} 0 R`);
    objects[pageId] =
      `<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 ${pageHeight}] ` +
      `/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${contentId} 0 R >>`;
    objects[contentId] = `<< /Length ${c.length} >>\nstream\n${c}endstream`;
  });
  objects[2] = `<< /Type /Pages /Kids [${kids.join(" ")}] /Count ${pages.length} >>`;

  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [];
  for (let i = 1; i < objects.length; i++) {
    offsets[i] = pdf.length;
    pdf += `${i} 0 obj\n${objects[i]}\nendobj\n`;
  }
  const xref = pdf.length;
  pdf += `xref\n0 ${objects.length}\n0000000000 65535 f \n`;
  for (let i = 1; i < objects.length; i++) pdf += `${String(offsets[i]).padStart(10, "0")} 00000 n \n`;
  pdf += `trailer\n<< /Size ${objects.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;

  const bytes = new Uint8Array(pdf.length);
  for (let i = 0; i < pdf.length; i++) bytes[i] = pdf.charCodeAt(i) & 0xff;
  return new Blob([bytes], { type: "application/pdf" });
}

const PACKET_COPY = {
  en: {
    title: "CoverageKeeper proof packet",
    for: "Prepared for",
    sample: "SAMPLE PACKET (demo data)",
    status: { exempt: "EXEMPT", compliant: "MEETS THE RULE", at_risk: "AT RISK", needs_info: "NEEDS MORE INFO" },
    deadline: "Deadline",
    why: "Why",
    proof: "Proof to gather",
    docs: "Documents you gave us",
    met: { true: "[yes]", false: "[no]", null: "[not sure]" },
    disclaimer:
      "CoverageKeeper gives information, not legal advice. Only Pennsylvania DHS can decide your benefits. CoverageKeeper is not a government website.",
  },
  es: {
    title: "Paquete de pruebas de CoverageKeeper",
    for: "Preparado para",
    sample: "PAQUETE DE MUESTRA (datos de ejemplo)",
    status: { exempt: "EXENTO/A", compliant: "CUMPLE LA REGLA", at_risk: "EN RIESGO", needs_info: "FALTA INFORMACIÓN" },
    deadline: "Fecha límite",
    why: "Por qué",
    proof: "Pruebas que debe reunir",
    docs: "Documentos que nos dio",
    met: { true: "[sí]", false: "[no]", null: "[no se sabe]" },
    disclaimer:
      "CoverageKeeper da información, no asesoría legal. Solo el DHS de Pensilvania puede decidir sus beneficios. CoverageKeeper no es un sitio del gobierno.",
  },
};

export async function mockPacket(req: PacketRequest): Promise<Blob> {
  await wait(800);
  const c = PACKET_COPY[req.lang];
  const lines: { text: string; bold?: boolean; size?: number }[] = [
    { text: c.title, bold: true, size: 18 },
    { text: c.sample, size: 9 },
    { text: req.name ? `${c.for}: ${req.name}` : "" },
    { text: "" },
  ];
  for (const r of req.results) {
    lines.push({ text: `${r.program === "medicaid" ? "Medicaid" : "SNAP"}: ${c.status[r.status]}`, bold: true, size: 14 });
    if (r.deadline) lines.push({ text: `${c.deadline}: ${r.deadline}` });
    lines.push({ text: `${c.why}:`, bold: true });
    for (const h of r.hits) lines.push({ text: `${c.met[String(h.met) as "true"]} ${h.title}. ${h.explanation}` });
    const proof = r.hits.flatMap((h) => (h.met ? h.evidence_needed : []));
    if (proof.length) {
      lines.push({ text: `${c.proof}:`, bold: true });
      for (const p of proof) lines.push({ text: `[ ] ${p}` });
    }
    lines.push({ text: "" });
  }
  if (req.documents.length) {
    lines.push({ text: c.docs, bold: true, size: 12 });
    for (const d of req.documents) lines.push({ text: `- ${d.filename ?? d.doc_type}: ${d.summary}` });
    lines.push({ text: "" });
  }
  lines.push({ text: c.disclaimer, size: 9 });
  return buildPdf(lines);
}

// ---------- Insights ----------
// Real values from backend/app/data/student_snap_gap.json (ACS 2023 PUMS), minus the per-PUMA rows the UI never shows.

export const MOCK_INSIGHTS: InsightsResponse = {
  "title": "PA college student SNAP gap (ACS 2023 1-year PUMS)",
  "as_of": "2026-12-11",
  "issue": 32,
  "headline": "≈66,500 PA college students look SNAP-eligible under student rules (±6,700); ≈76% (±4 pts) live in households not receiving SNAP.",
  "estimate": {
    "n_unweighted": 490,
    "eligible": 66545,
    "eligible_moe90": 6747,
    "not_snap": 50904,
    "not_snap_moe90": 6030,
    "pct_not_snap": 0.765,
    "pct_not_snap_moe90": 0.042
  },
  "method": "Person weights (PWGTP) for every estimate; 90% MOE from 80 replicate weights (SE = sqrt(4/80 * sum (X_r - X)^2), MOE = 1.645 * SE).",
  "use": "Outreach targeting by region and group only. Never for scoring, ranking or screening individual people.",
  "model": {
    "type": "logistic regression (scikit-learn, L2, C=1.0), survey-weighted",
    "target": "household not receiving SNAP (FS=2), among likely-eligible students",
    "n_train": 367,
    "n_test": 123,
    "holdout_auc": 0.759,
    "baseline_auc": 0.5,
    "cv_auc_mean": 0.755,
    "cv_auc_min": 0.694,
    "cv_auc_max": 0.802,
    "holdout_accuracy": 0.737,
    "baseline_accuracy": 0.722,
    "baseline_rule": "always predict 'not receiving SNAP'",
    "holdout_brier": 0.1775,
    "baseline_brier": 0.2041,
    "calibration": [
      {
        "bin": 1,
        "n_unweighted": 25,
        "mean_predicted": 0.421,
        "observed": 0.419
      },
      {
        "bin": 2,
        "n_unweighted": 24,
        "mean_predicted": 0.732,
        "observed": 0.537
      },
      {
        "bin": 3,
        "n_unweighted": 21,
        "mean_predicted": 0.885,
        "observed": 0.812
      },
      {
        "bin": 4,
        "n_unweighted": 28,
        "mean_predicted": 0.925,
        "observed": 0.765
      },
      {
        "bin": 5,
        "n_unweighted": 25,
        "mean_predicted": 0.96,
        "observed": 0.954
      }
    ],
    "reference_levels": "age 18-21, Male, White non-Hispanic, Philadelphia, works 35+ hrs, not a parent, undergraduate, public school, no disability, not living in a parent's household",
    "coefficients": [
      {
        "feature": "race_eth=Black",
        "coef": -1.679,
        "odds_ratio": 0.19
      },
      {
        "feature": "lives_with_parent=Yes",
        "coef": -1.572,
        "odds_ratio": 0.21
      },
      {
        "feature": "work_hours=0",
        "coef": -1.047,
        "odds_ratio": 0.35
      },
      {
        "feature": "parent=Yes",
        "coef": -0.998,
        "odds_ratio": 0.37
      },
      {
        "feature": "race_eth=Hispanic",
        "coef": -0.932,
        "odds_ratio": 0.39
      },
      {
        "feature": "school_type=Private",
        "coef": 0.918,
        "odds_ratio": 2.5
      },
      {
        "feature": "sex=Female",
        "coef": -0.822,
        "odds_ratio": 0.44
      },
      {
        "feature": "age=25-29",
        "coef": -0.57,
        "odds_ratio": 0.57
      },
      {
        "feature": "age=30-49",
        "coef": -0.57,
        "odds_ratio": 0.57
      },
      {
        "feature": "region=Southwest",
        "coef": -0.563,
        "odds_ratio": 0.57
      },
      {
        "feature": "disability=Yes",
        "coef": -0.552,
        "odds_ratio": 0.58
      },
      {
        "feature": "race_eth=Other/multiracial",
        "coef": 0.486,
        "odds_ratio": 1.63
      },
      {
        "feature": "school=Graduate",
        "coef": 0.422,
        "odds_ratio": 1.53
      },
      {
        "feature": "race_eth=Asian",
        "coef": -0.287,
        "odds_ratio": 0.75
      },
      {
        "feature": "work_hours=20-34",
        "coef": 0.252,
        "odds_ratio": 1.29
      },
      {
        "feature": "region=Northwest",
        "coef": -0.228,
        "odds_ratio": 0.8
      },
      {
        "feature": "region=South Central",
        "coef": 0.204,
        "odds_ratio": 1.23
      },
      {
        "feature": "region=Allegheny County",
        "coef": 0.182,
        "odds_ratio": 1.2
      },
      {
        "feature": "region=Southeast suburbs",
        "coef": -0.165,
        "odds_ratio": 0.85
      },
      {
        "feature": "age=22-24",
        "coef": -0.16,
        "odds_ratio": 0.85
      },
      {
        "feature": "region=Central",
        "coef": -0.104,
        "odds_ratio": 0.9
      },
      {
        "feature": "work_hours=1-19",
        "coef": -0.102,
        "odds_ratio": 0.9
      },
      {
        "feature": "region=Northeast & Lehigh Valley",
        "coef": 0.097,
        "odds_ratio": 1.1
      }
    ]
  },
  "regions": {
    "Allegheny County": {
      "n_unweighted": 75,
      "eligible": 11554,
      "eligible_moe90": 3134,
      "not_snap": 9951,
      "not_snap_moe90": 2972,
      "pct_not_snap": 0.861,
      "pct_not_snap_moe90": 0.071
    },
    "Central": {
      "n_unweighted": 76,
      "eligible": 9375,
      "eligible_moe90": 2107,
      "not_snap": 7977,
      "not_snap_moe90": 2087,
      "pct_not_snap": 0.851,
      "pct_not_snap_moe90": 0.103
    },
    "Northeast & Lehigh Valley": {
      "n_unweighted": 86,
      "eligible": 9916,
      "eligible_moe90": 2473,
      "not_snap": 7324,
      "not_snap_moe90": 2096,
      "pct_not_snap": 0.739,
      "pct_not_snap_moe90": 0.081
    },
    "Northwest": {
      "n_unweighted": 24,
      "eligible": 1671,
      "eligible_moe90": 705,
      "not_snap": 1185,
      "not_snap_moe90": 610,
      "pct_not_snap": 0.709,
      "pct_not_snap_moe90": 0.177
    },
    "Philadelphia": {
      "n_unweighted": 74,
      "eligible": 15032,
      "eligible_moe90": 4304,
      "not_snap": 10266,
      "not_snap_moe90": 3409,
      "pct_not_snap": 0.683,
      "pct_not_snap_moe90": 0.134
    },
    "South Central": {
      "n_unweighted": 37,
      "eligible": 4671,
      "eligible_moe90": 1686,
      "not_snap": 3600,
      "not_snap_moe90": 1348,
      "pct_not_snap": 0.771,
      "pct_not_snap_moe90": 0.132
    },
    "Southeast suburbs": {
      "n_unweighted": 62,
      "eligible": 9719,
      "eligible_moe90": 2695,
      "not_snap": 7535,
      "not_snap_moe90": 2701,
      "pct_not_snap": 0.775,
      "pct_not_snap_moe90": 0.124
    },
    "Southwest": {
      "n_unweighted": 56,
      "eligible": 4607,
      "eligible_moe90": 1285,
      "not_snap": 3066,
      "not_snap_moe90": 929,
      "pct_not_snap": 0.666,
      "pct_not_snap_moe90": 0.152
    }
  },
  "suppression": {
    "suppress_below_n": 10,
    "unreliable_below_n": 30
  },
  "sources": {
    "pums_persons": "https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_ppa.zip",
    "pums_housing": "https://www2.census.gov/programs-surveys/acs/data/pums/2023/1-Year/csv_hpa.zip",
    "puma_shapes": "https://www2.census.gov/geo/tiger/TIGER2023/PUMA/tl_2023_42_puma20.zip"
  }
};

export async function mockInsights(): Promise<InsightsResponse> {
  await wait(150);
  return MOCK_INSIGHTS;
}
