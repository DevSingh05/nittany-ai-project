// OFFLINE DEMO ONLY (see lib/mock.ts). Reached only through lib/offline-demo.ts when NEXT_PUBLIC_USE_MOCKS=true.
// Offline stand-ins for the next-step endpoints. backend/app/ring2.py is the source of truth.
// These mirror its structure with shorter text so DEMO_MODE works without a server.
import { buildPdf } from "./mock";
import type { BundleRequest, DraftBlock, DraftKind, DraftPreview, DraftRequest, SectionKey } from "./ring2";
import type { DocType, ExtractedDocument, Facts, Lang, ProgramResult } from "./types";

// Source for the SNAP deadline: docs/facts.md F12 (55 Pa. Code 275.3(b)(4), 7 CFR 273.15(g)).
const SNAP_HEARING_DAYS = 90;
const BLANK = "______________________";
const SHORT = "____________";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));
const pick = (lang: Lang, en: string, es: string) => (lang === "es" ? es : en);

const MONTHS_ES = [
  "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
  "septiembre", "octubre", "noviembre", "diciembre",
]; // prettier-ignore
const MONTHS_EN = [
  "January", "February", "March", "April", "May", "June", "July", "August",
  "September", "October", "November", "December",
]; // prettier-ignore

export function fmtDate(iso: string, lang: Lang): string {
  const [y, m, d] = iso.split("-").map(Number);
  return lang === "es" ? `${d} de ${MONTHS_ES[m - 1]} de ${y}` : `${MONTHS_EN[m - 1]} ${d}, ${y}`;
}

function addDays(iso: string, days: number): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d + days)).toISOString().slice(0, 10);
}

const todayIso = () => new Date().toISOString().slice(0, 10);

function appealDeadline(f: Facts): { deadline: string | null; action: string | null } {
  const snapOnly = f.programs?.length === 1 && f.programs[0] === "snap";
  let action = f.snap_denial_date ?? null;
  if (!action && f.notice_date && (f.snap_denied || snapOnly)) action = f.notice_date;
  return action ? { deadline: addDays(action, SNAP_HEARING_DAYS), action } : { deadline: null, action: null };
}

function metHits(results: ProgramResult[], programs: Set<string>) {
  return results.filter((r) => programs.has(r.program)).flatMap((r) => r.hits.filter((h) => h.met === true));
}

export function statedFacts(f: Facts, lang: Lang): string[] {
  const out: string[] = [];
  const add = (en: string, es: string) => out.push(pick(lang, en, es));
  if (f.higher_education_student) add("I am a college or university student.", "Soy estudiante universitario.");
  if (f.enrolled_in_school) add("I am enrolled in school.", "Estoy inscrito en la escuela.");
  if (f.work_study) add("I have a work-study job.", "Tengo un trabajo de estudio y trabajo (work-study).");
  if (f.monthly_work_hours != null)
    add(`I work about ${f.monthly_work_hours} hours a month.`, `Trabajo unas ${f.monthly_work_hours} horas al mes.`);
  if (f.caregiver_of_disabled_person)
    add("I care for a person with a disability.", "Cuido a una persona con una discapacidad.");
  if (f.medically_frail || f.has_disability)
    add(
      "I have a health condition or disability that limits my work.",
      "Tengo una condición de salud o discapacidad que limita mi trabajo.",
    );
  return out;
}

export function appealBlocks(req: DraftRequest): { blocks: DraftBlock[]; deadline: string | null; suggested: boolean } {
  const { facts: f, results, lang } = req;
  const { deadline, action } = appealDeadline(f);
  const programs = new Set<string>(f.snap_denied || f.snap_denial_date ? ["snap"] : results.map((r) => r.program));
  const snapIn = programs.has("snap");
  const hits = metHits(results, programs);
  const county = f.county ?? "________";
  const noticeDate = f.snap_denial_date ?? f.notice_date;
  const b: DraftBlock[] = [
    ["title", pick(lang, "Request for a fair hearing", "Solicitud de audiencia imparcial")],
    ["box", pick(lang, "Draft, not an official DHS form", "Borrador, no es un formulario oficial del DHS")],
    [
      "h3",
      pick(
        lang,
        "For you, before you send (this box is not part of the letter)",
        "Para usted, antes de enviar (este cuadro no es parte de la carta)",
      ),
    ],
    [
      "small",
      pick(
        lang,
        "This is a plain draft you can change. Your notice may come with its own appeal form. You can use that form instead.",
        "Este es un borrador sencillo que puede cambiar. Su aviso puede traer su propio formulario de apelación. Puede usar ese formulario en su lugar.",
      ),
    ],
  ];
  if (deadline && action) {
    b.push([
      "bold",
      pick(
        lang,
        `Ask for your SNAP fair hearing by ${fmtDate(deadline, lang)}. That is ${SNAP_HEARING_DAYS} days from ${fmtDate(action, lang)}. If your notice shows an earlier date, use the earlier date.`,
        `Pida su audiencia imparcial de SNAP antes del ${fmtDate(deadline, lang)}. Son ${SNAP_HEARING_DAYS} días desde el ${fmtDate(action, lang)}. Si su aviso muestra una fecha anterior, use la fecha anterior.`,
      ),
    ]);
  } else if (snapIn) {
    b.push([
      "bold",
      pick(
        lang,
        `We could not work out your deadline because we do not know the date of the action on your notice. For SNAP, you have ${SNAP_HEARING_DAYS} days from that date.`,
        `No pudimos calcular su fecha límite porque no sabemos la fecha de la decisión en su aviso. Para SNAP, tiene ${SNAP_HEARING_DAYS} días desde esa fecha.`,
      ),
    ]);
  } else {
    b.push([
      "bold",
      pick(
        lang,
        "We did not work out a deadline for this notice. Look for the appeal deadline printed on it.",
        "No calculamos una fecha límite para este aviso. Busque la fecha límite de apelación impresa en el aviso.",
      ),
    ]);
  }
  b.push([
    "small",
    pick(
      lang,
      "Where to send it: bring or send it to your County Assistance Office (www.pa.gov/agencies/dhs/contact/cao-information.html), or call the Statewide Customer Service Center at 1-877-395-8930 and ask how to send it. Keep a copy and write down the date you sent it.",
      "Dónde enviarla: llévela o envíela a su Oficina de Asistencia del Condado (www.pa.gov/agencies/dhs/contact/cao-information.html) o llame al Centro Estatal de Servicio al Cliente al 1-877-395-8930 y pregunte cómo enviarla. Guarde una copia y anote la fecha en que la envió.",
    ),
  ]);
  b.push(["rule", ""]);
  b.push(["p", `${pick(lang, "Date", "Fecha")}: ${fmtDate(todayIso(), lang)}`]);
  b.push([
    "p",
    pick(
      lang,
      `To: ${county} County Assistance Office, Pennsylvania Department of Human Services`,
      `Para: Oficina de Asistencia del Condado de ${county}, Departamento de Servicios Humanos de Pennsylvania`,
    ),
  ]);
  b.push(["bold", pick(lang, "Re: Request for a fair hearing", "Re: Solicitud de audiencia imparcial")]);
  b.push(["p", `${pick(lang, "Name", "Nombre")}: ${BLANK}     ${pick(lang, "Case number", "Número de caso")}: ${BLANK}`]);
  b.push([
    "p",
    pick(
      lang,
      `I am asking for a fair hearing about the decision on my ${snapIn ? "SNAP" : "benefits"}.`,
      `Pido una audiencia imparcial sobre la decisión de mi ${snapIn ? "SNAP" : "beneficio"}.`,
    ),
  ]);
  b.push([
    "p",
    noticeDate
      ? pick(lang, `The date on my notice is ${fmtDate(noticeDate, lang)}.`, `La fecha de mi aviso es el ${fmtDate(noticeDate, lang)}.`)
      : pick(lang, `The date on my notice is ${SHORT}.`, `La fecha de mi aviso es el ${SHORT}.`),
  ]);
  b.push([
    "p",
    pick(
      lang,
      "I think this decision may be wrong. These are the facts I gave CoverageKeeper. I can send proof of each one:",
      "Creo que esta decisión puede estar equivocada. Estos son los datos que di a CoverageKeeper. Puedo enviar pruebas de cada uno:",
    ),
  ]);
  for (const line of statedFacts(f, lang)) b.push(["bullet", line]);
  if (hits.length) {
    b.push(["p", pick(lang, "I believe this rule applies to me:", "Creo que esta regla se aplica a mí:")]);
    const seen = new Set<string>();
    for (const h of hits) {
      if (seen.has(h.rule_id)) continue;
      seen.add(h.rule_id);
      b.push(["bullet", `${h.title} (${h.rule_id})`]);
      if (h.citation_url) b.push(["small", `${pick(lang, "Source", "Fuente")}: ${h.citation_url}`]);
    }
  }
  b.push([
    "p",
    pick(
      lang,
      "Please tell me the date, time and place of the hearing. Please look again at my case with the facts above.",
      "Por favor, dígame la fecha, la hora y el lugar de la audiencia. Por favor, revise mi caso otra vez con los datos de arriba.",
    ),
  ]);
  b.push([
    "p",
    pick(
      lang,
      `[ ] I need an interpreter or other language help. Language: ${SHORT}`,
      `[ ] Necesito un intérprete u otra ayuda de idioma. Idioma: ${SHORT}`,
    ),
  ]);
  b.push(["p", `${pick(lang, "Signature", "Firma")}: ${BLANK}     ${pick(lang, "Date", "Fecha")}: ${SHORT}`]);
  b.push(["p", `${pick(lang, "Printed name", "Nombre en letra de molde")}: ${BLANK}     ${pick(lang, "Phone", "Teléfono")}: ${SHORT}`]);
  const hasNotice = !!(f.notice_date || f.snap_denial_date || f.snap_denied);
  const fine = results.some((r) => r.status === "exempt" || r.status === "compliant");
  return { blocks: b, deadline, suggested: hasNotice && (fine || !!f.snap_denied) };
}

const CLIN_LIMITS = (lang: Lang) =>
  lang === "es"
    ? [
        "capacidad para trabajar en general",
        `capacidad para trabajar un número fijo de horas por semana. Horas: ${SHORT}`,
        "cargar peso, estar de pie, caminar o usar las manos",
        "pensar, memoria, concentración o trato con otras personas",
        "ver, oír o comunicarse",
        "cuidado personal o tareas diarias sin ayuda",
        "horario, por tratamientos o citas",
        `otra: ${BLANK}`,
      ]
    : [
        "ability to work at all",
        `ability to work a set number of hours a week. Hours: ${SHORT}`,
        "lifting, standing, walking or using hands",
        "thinking, memory, concentration or dealing with people",
        "seeing, hearing or communicating",
        "self-care or daily tasks without help",
        "schedule, because of treatment or appointments",
        `other: ${BLANK}`,
      ];

export function clinicianBlocks(req: DraftRequest): { blocks: DraftBlock[]; suggested: boolean } {
  const { facts: f, results, lang } = req;
  const b: DraftBlock[] = [
    ["box", pick(lang, "Draft letter for a clinician, not an official DHS form", "Borrador de carta para un profesional de salud, no es un formulario oficial del DHS")],
    ["title", pick(lang, "Request for a clinician statement", "Solicitud de una declaración de un profesional de salud")],
    ["p", `${pick(lang, "Date", "Fecha")}: ${fmtDate(todayIso(), lang)}`],
    ["p", `${pick(lang, "Clinician and clinic", "Profesional de salud y clínica")}: ${BLANK}`],
    ["p", `${pick(lang, "Patient name", "Nombre del paciente")}: ${BLANK}`],
    [
      "p",
      pick(
        lang,
        "Dear clinician: I am asking you for a short signed statement about my health. I will give it to my County Assistance Office so it can consider whether I qualify for an exemption from the Medicaid or SNAP work requirement because of my health. Please describe my condition and how it limits my ability to work or do daily activities, in your own words and as you judge appropriate. I am not asking you for any particular finding. Please write only what is true to your professional knowledge.",
        "Estimado profesional de salud: Le pido una declaración corta y firmada sobre mi salud. La entregaré a mi Oficina de Asistencia del Condado para que considere si califico para una exención del requisito de trabajo de Medicaid o SNAP por mi salud. Por favor, describa mi condición y cómo limita mi capacidad para trabajar o hacer actividades diarias, con sus propias palabras y como usted lo juzgue apropiado. No le pido ninguna conclusión en particular. Por favor, escriba solo lo que sea verdad según su conocimiento profesional.",
      ),
    ],
    ["h3", pick(lang, "Condition or conditions, in your words (share only what you judge appropriate):", "Condición o condiciones, con sus palabras (comparta solo lo que usted juzgue apropiado):")],
    ["p", BLANK + BLANK],
    ["h3", pick(lang, "For the clinician: mark all that apply", "Para el profesional de salud: marque todo lo que corresponda")],
    ["p", pick(lang, "This condition limits the patient's:", "Esta condición limita en el paciente:")],
    ...CLIN_LIMITS(lang).map((x): DraftBlock => ["check", x]),
    ["p", pick(lang, "Expected length of these limits:", "Duración esperada de estas limitaciones:")],
    ...(lang === "es"
      ? ["menos de 12 meses", "12 meses o más", "duradera o permanente", "no estoy seguro"]
      : ["less than 12 months", "12 months or more", "lasting or permanent", "not sure"]
    ).map((x): DraftBlock => ["check", x]),
    ["h3", pick(lang, "Clinician signature", "Firma del profesional de salud")],
    ["p", `${pick(lang, "Signature", "Firma")}: ${BLANK}     ${pick(lang, "Date", "Fecha")}: ${SHORT}`],
    ["p", `${pick(lang, "Printed name and title", "Nombre y cargo")}: ${BLANK}     ${pick(lang, "License or NPI", "Licencia o NPI")}: ${SHORT}`],
    [
      "small",
      pick(
        lang,
        "The patient made this draft with CoverageKeeper, a student prototype. The County Assistance Office decides what it accepts. The patient can ask the office what it needs before sending.",
        "El paciente hizo este borrador con CoverageKeeper, un prototipo de estudiantes. La Oficina de Asistencia del Condado decide qué acepta. El paciente puede preguntar a la oficina qué necesita antes de enviarlo.",
      ),
    ],
  ];
  const suggested =
    !!(f.medically_frail || f.has_disability) ||
    results.some((r) => r.hits.some((h) => h.met === true && /FRAIL|UNFIT/i.test(h.rule_id)));
  return { blocks: b, suggested };
}

export function toLines(blocks: DraftBlock[]) {
  return blocks
    .filter(([k]) => k !== "page")
    .map(([k, text]) => {
      const mark = k === "bullet" ? "- " : k === "check" ? "[ ] " : k === "check_done" ? "[x] " : "";
      if (k === "rule" || k === "gap") return { text: "" };
      return {
        text: mark + text,
        bold: ["title", "h2", "h3", "bold", "box"].includes(k),
        size: k === "title" ? 16 : k === "h2" ? 13 : k === "small" ? 9 : 10,
      };
    });
}

function finish(blocks: DraftBlock[], filename: string, extra: Partial<DraftPreview>): { preview: DraftPreview; pdf: Blob } {
  const pdf = buildPdf(toLines(blocks));
  const pages = Math.max(1, Math.ceil(blocks.length / 38));
  return {
    pdf,
    preview: {
      filename,
      size_bytes: pdf.size,
      pages,
      suggested: false,
      deadline: null,
      blocks: blocks.filter(([k]) => k !== "page"),
      included: [],
      left_out: [],
      ...extra,
    },
  };
}

export async function mockDraft(kind: DraftKind, req: DraftRequest) {
  await wait(250);
  const sfx = req.lang === "es" ? "-es" : "";
  if (kind === "appeal") {
    const a = appealBlocks(req);
    return finish(a.blocks, `coveragekeeper-appeal-request${sfx}.pdf`, { suggested: a.suggested, deadline: a.deadline });
  }
  const c = clinicianBlocks(req);
  return finish(c.blocks, `coveragekeeper-clinician-letter${sfx}.pdf`, { suggested: c.suggested });
}

// Fields the rules can use, per document type. With the privacy option on, every other field is left out.
const KEEP: Record<DocType, string[]> = {
  paystub: ["employer", "pay_frequency", "period_start", "period_end", "period_hours", "period_gross_pay", "monthly_hours_estimate", "monthly_income_estimate"],
  dhs_notice: ["program", "notice_type", "notice_date", "response_due", "renewal_date", "county"],
  snap_notice: ["program", "notice_type", "notice_date", "reason_text", "county", "fair_hearing_deadline_computed"],
  school_enrollment: ["school", "term", "credits", "enrollment_level", "term_start", "term_end"],
  financial_aid_offer: ["school", "award_year", "term", "credits", "enrollment_status", "work_study_award"],
  medical_note: ["clinician", "practice", "care_needed", "note_date"],
  other: [],
};

const SECTION_LABEL: Record<SectionKey, [string, string]> = {
  summary: ["Summary of the check", "Resumen de la revisión"],
  rules: ["Rule by rule", "Regla por regla"],
  checklist: ["Proof checklist", "Lista de pruebas"],
  documents: ["Your documents", "Sus documentos"],
  appeal: ["Request for a fair hearing", "Solicitud de audiencia"],
  clinician: ["Clinician letter", "Carta para el profesional de salud"],
};
const ORDER: SectionKey[] = ["summary", "rules", "checklist", "documents", "appeal", "clinician"];
const DOC_LABEL: Record<DocType, [string, string]> = {
  dhs_notice: ["DHS notice", "Aviso del DHS"],
  paystub: ["Pay stub", "Talón de pago"],
  school_enrollment: ["School enrollment letter", "Carta de inscripción escolar"],
  medical_note: ["Clinician's note", "Nota médica"],
  financial_aid_offer: ["Financial aid offer", "Oferta de ayuda financiera"],
  snap_notice: ["SNAP notice", "Aviso de SNAP"],
  other: ["Other document", "Otro documento"],
};

function docFields(d: ExtractedDocument, redact: boolean): { kept: [string, unknown][]; dropped: string[] } {
  const all = Object.entries(d.fields);
  if (!redact) return { kept: all, dropped: [] };
  const keep = new Set(KEEP[d.doc_type] ?? []);
  return { kept: all.filter(([k]) => keep.has(k)), dropped: all.map(([k]) => k).filter((k) => !keep.has(k)) };
}

export async function mockBundle(req: BundleRequest) {
  await wait(250);
  const { lang, redact } = req;
  const i = lang === "es" ? 1 : 0;
  const wanted = ORDER.filter((s) => req.include.includes(s));
  const included: string[] = [];
  const leftOut: string[] = [];
  const body: DraftBlock[] = [];
  for (const s of ORDER) if (!wanted.includes(s)) leftOut.push(`${SECTION_LABEL[s][i]} (${pick(lang, "not chosen", "no elegido")})`);

  if (wanted.includes("summary")) {
    included.push(SECTION_LABEL.summary[i]);
    body.push(["h2", SECTION_LABEL.summary[i]]);
    for (const r of req.results) {
      body.push(["bold", r.program === "snap" ? "SNAP" : "Medicaid"]);
      body.push(["p", r.status]);
      if (r.deadline) body.push(["p", `${pick(lang, "Deadline", "Fecha límite")}: ${fmtDate(r.deadline, lang)}`]);
    }
  }
  if (wanted.includes("rules")) {
    included.push(SECTION_LABEL.rules[i]);
    body.push(["h2", SECTION_LABEL.rules[i]]);
    for (const r of req.results) for (const h of r.hits) body.push(["small", `${h.title} (${h.rule_id}). ${h.explanation}`]);
  }
  if (wanted.includes("checklist")) {
    included.push(SECTION_LABEL.checklist[i]);
    body.push(["h2", SECTION_LABEL.checklist[i]]);
    const items = Array.from(new Set(req.results.flatMap((r) => r.hits.filter((h) => h.met !== false).flatMap((h) => h.evidence_needed))));
    for (const it of items) body.push(["check", it]);
  }
  const chosen = req.document_indexes;
  if (wanted.includes("documents")) {
    included.push(SECTION_LABEL.documents[i]);
    body.push(["h2", SECTION_LABEL.documents[i]]);
    req.documents.forEach((d, idx) => {
      const label = DOC_LABEL[d.doc_type][i];
      if (chosen && !chosen.includes(idx)) {
        leftOut.push(`${label} (${pick(lang, "document not chosen", "documento no elegido")})`);
        return;
      }
      body.push(["bold", `${label}${d.filename ? ` - ${d.filename}` : ""}`]);
      const { kept, dropped } = docFields(d, redact);
      if (redact) {
        leftOut.push(`${label}: ${pick(lang, "automatic summary text (privacy option)", "texto del resumen automático (opción de privacidad)")}`);
        if (dropped.length)
          leftOut.push(`${label}: ${dropped.map((k) => k.replace(/_/g, " ")).join(", ")} (${pick(lang, "privacy option", "opción de privacidad")})`);
      } else body.push(["p", d.summary]);
      for (const [k, v] of kept) body.push(["bullet", `${k.replace(/_/g, " ")}: ${String(v)}`]);
    });
  }
  const base: DraftRequest = req;
  if (wanted.includes("appeal")) {
    const a = appealBlocks(base);
    if (a.suggested) {
      included.push(SECTION_LABEL.appeal[i]);
      body.push(["page", ""], ...a.blocks);
    } else leftOut.push(pick(lang, "Request for a fair hearing (not needed for these answers)", "Solicitud de audiencia imparcial (no hace falta con estas respuestas)"));
  }
  if (wanted.includes("clinician")) {
    const c = clinicianBlocks(base);
    if (c.suggested) {
      included.push(SECTION_LABEL.clinician[i]);
      body.push(["page", ""], ...c.blocks);
    } else leftOut.push(pick(lang, "Clinician letter (not needed for these answers)", "Carta para un profesional de salud (no hace falta con estas respuestas)"));
  }
  const head: DraftBlock[] = [
    ["title", pick(lang, "Proof bundle", "Paquete de pruebas")],
    ["box", pick(lang, "Draft, not an official DHS form", "Borrador, no es un formulario oficial del DHS")],
    ["p", `${pick(lang, "Made on", "Fecha")}: ${fmtDate(todayIso(), lang)}`],
    ["p", `${pick(lang, "Case number", "Número de caso")}: ${BLANK}`],
  ];
  if (redact)
    head.push(["bold", pick(lang, "Privacy option on: fields the rules did not need were removed. Their names are listed below and their values are not in this file.", "Opción de privacidad activada: se quitaron los campos que las reglas no necesitaron. Sus nombres están en la lista y sus valores no están en este archivo.")]);
  head.push(["h3", pick(lang, "What is in this bundle", "Qué incluye este paquete")]);
  for (const x of included) head.push(["bullet", x]);
  head.push(["h3", pick(lang, "What was left out", "Qué se dejó fuera")]);
  if (leftOut.length) for (const x of leftOut) head.push(["bullet", x]);
  else head.push(["note", pick(lang, "Nothing was left out.", "No se dejó nada fuera.")]);
  head.push(["page", ""]);
  return finish([...head, ...body], `coveragekeeper-proof-bundle${lang === "es" ? "-es" : ""}.pdf`, {
    suggested: true,
    included,
    left_out: leftOut,
  });
}
