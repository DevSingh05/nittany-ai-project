"""Next steps after the verdict: appeal request draft, clinician letter draft, proof bundle.

POST /api/appeal, /api/clinician-letter and /api/bundle return PDFs. The matching /preview
routes return the same content as plain blocks so the page can show it before download.

Nothing here is stored or sent anywhere, and no model is called. Every sentence comes from the
templates below or from the rules engine. These are drafts the person edits and sends
themselves. None of them is an official DHS form.

Deadlines come only from the rules code (`fair_hearing_deadline`, 90 days for SNAP, see
docs/facts.md F12). When the date is unknown the draft says so and computes nothing.
A Medicaid appeal deadline is not in the rules code or docs/facts.md, so it is left out
and the draft points to the notice.
"""

from dataclasses import dataclass
from datetime import date
from typing import Any, Literal

from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.rules import medicaid as medicaid_rules
from app.rules import snap as snap_rules
from app.rules.engine import decision_note, fair_hearing_deadline
from app.schemas import (
    MAX_DOCUMENTS,
    DocType,
    ExtractedDocument,
    Facts,
    Lang,
    PacketRequest,
    Program,
    ProgramResult,
    RuleHit,
    Status,
)
from app.services import packet as pk
from app.services import pdf_style as ps

# Source for the SNAP deadline: docs/facts.md F12 (55 Pa. Code 275.3(b)(4), 7 CFR 273.15(g)).
SNAP_HEARING_DAYS = snap_rules.SNAP_FAIR_HEARING_DAYS

BLANK = "______________________"
SHORT_BLANK = "____________"

Block = tuple[str, str]  # (kind, text)

Section = Literal["summary", "rules", "checklist", "documents", "appeal", "clinician"]
SECTION_ORDER: tuple[Section, ...] = (
    "summary",
    "rules",
    "checklist",
    "documents",
    "appeal",
    "clinician",
)
DEFAULT_SECTIONS: list[Section] = ["summary", "checklist", "documents"]


# ---------- request and response models ----------


class Ring2Request(BaseModel):
    facts: Facts
    results: list[ProgramResult] = Field(default_factory=list)
    documents: list[ExtractedDocument] = Field(default_factory=list, max_length=MAX_DOCUMENTS)
    lang: Lang = Lang.en
    name: str | None = None


class BundleRequest(Ring2Request):
    name: str | None = None
    include: list[Section] = Field(default_factory=lambda: list(DEFAULT_SECTIONS))
    # Indexes into `documents` to include. None means all of them.
    document_indexes: list[int] | None = None
    redact: bool = False


class DraftPreview(BaseModel):
    filename: str
    size_bytes: int
    pages: int
    suggested: bool  # the person's answers point to this draft
    deadline: date | None = None
    blocks: list[tuple[str, str]]
    included: list[str] = Field(default_factory=list)
    left_out: list[str] = Field(default_factory=list)


@dataclass
class Draft:
    blocks: list[Block]
    filename: str
    suggested: bool = False
    deadline: date | None = None
    included: list[str] | None = None
    left_out: list[str] | None = None
    today: date | None = None
    who: str = ""


# ---------- strings ----------

T: dict[str, dict[Lang, str]] = {
    # shared
    "not_official": {
        Lang.en: "Draft, not an official DHS form",
        Lang.es: "Borrador, no es un formulario oficial del DHS",
    },
    "date": {Lang.en: "Date", Lang.es: "Fecha"},
    "to": {Lang.en: "To", Lang.es: "Para"},
    "cao": {
        Lang.en: "{county} County Assistance Office, Pennsylvania Department of Human Services",
        Lang.es: "Oficina de Asistencia del Condado de {county}, Departamento de Servicios "
        "Humanos de Pennsylvania",
    },
    "county_blank": {Lang.en: "________", Lang.es: "________"},
    "signature": {Lang.en: "Signature", Lang.es: "Firma"},
    "printed_name": {Lang.en: "Printed name", Lang.es: "Nombre en letra de molde"},
    "case_number": {Lang.en: "Case number", Lang.es: "Número de caso"},
    "phone": {Lang.en: "Phone", Lang.es: "Teléfono"},
    "address": {Lang.en: "Address", Lang.es: "Dirección"},
    "closing": {Lang.en: "Sincerely,", Lang.es: "Atentamente,"},
    "f_name": {Lang.en: "Name", Lang.es: "Nombre"},
    "f_case": {Lang.en: "Case number", Lang.es: "Número de caso"},
    "f_address": {Lang.en: "Mailing address", Lang.es: "Dirección postal"},
    "f_phone": {Lang.en: "Phone", Lang.es: "Teléfono"},
    "f_notice_date": {Lang.en: "Date of the notice", Lang.es: "Fecha del aviso"},
    "f_program": {
        Lang.en: "Program and decision I am appealing",
        Lang.es: "Programa y decisión que apelo",
    },
    "f_sign": {Lang.en: "Signature", Lang.es: "Firma"},
    "f_date": {Lang.en: "Date", Lang.es: "Fecha"},
    "ap_reason": {
        Lang.en: "Why I think the decision is wrong, in my own words",
        Lang.es: "Por qué creo que la decisión está mal, con mis propias palabras",
    },
    "rep_h": {
        Lang.en: "Authorized representative (optional)",
        Lang.es: "Representante autorizado (opcional)",
    },
    "rep_name": {Lang.en: "Representative name", Lang.es: "Nombre del representante"},
    "rep_rel": {Lang.en: "Relationship to me", Lang.es: "Relación conmigo"},
    "rep_sign": {Lang.en: "Representative signature", Lang.es: "Firma del representante"},
    "cl_patient_name": {Lang.en: "Patient name", Lang.es: "Nombre del paciente"},
    "cl_dob": {
        Lang.en: "Date of birth (clinician fills in)",
        Lang.es: "Fecha de nacimiento (la llena el profesional)",
    },
    "cl_consent": {
        Lang.en: "I allow my clinician to share what is on this page with my County Assistance "
        "Office. The office can use it to look at my exemption.",
        Lang.es: "Autorizo a mi profesional de salud a compartir lo que dice esta página con mi "
        "Oficina de Asistencia del Condado. La oficina puede usarlo para revisar mi exención.",
    },
    "cl_patient_sign": {Lang.en: "Patient signature", Lang.es: "Firma del paciente"},
    "cl_block_h": {Lang.en: "Clinician", Lang.es: "Profesional de salud"},
    "cl_name": {Lang.en: "Clinician name", Lang.es: "Nombre del profesional"},
    "cl_cred": {
        Lang.en: "Credentials (MD, DO, NP, PA)",
        Lang.es: "Título (MD, DO, NP, PA)",
    },
    "cl_license": {
        Lang.en: "License number and issuing state",
        Lang.es: "Número de licencia y estado que la emitió",
    },
    "cl_npi": {Lang.en: "NPI number", Lang.es: "Número NPI"},
    "cl_practice": {Lang.en: "Practice name", Lang.es: "Nombre de la práctica"},
    "cl_practice_addr": {Lang.en: "Practice address", Lang.es: "Dirección de la práctica"},
    "cl_sign": {Lang.en: "Clinician signature", Lang.es: "Firma del profesional"},
    # appeal
    "ap_note_h": {
        Lang.en: "For you, before you send (this box is not part of the letter)",
        Lang.es: "Para usted, antes de enviar (este cuadro no es parte de la carta)",
    },
    "ap_note_form": {
        Lang.en: "This is a plain draft you can change. Your notice may come with its own appeal "
        "form. You can use that form instead.",
        Lang.es: "Este es un borrador sencillo que puede cambiar. Su aviso puede traer su propio "
        "formulario de apelación. Puede usar ese formulario en su lugar.",
    },
    "ap_deadline_known": {
        Lang.en: "Ask for your SNAP fair hearing by {d}. That is {n} days from {a}. If your "
        "notice shows an earlier date, use the earlier date.",
        Lang.es: "Pida su audiencia imparcial de SNAP antes del {d}. Son {n} días desde el {a}. "
        "Si su aviso muestra una fecha anterior, use la fecha anterior.",
    },
    "ap_deadline_unknown_snap": {
        Lang.en: "We could not work out your deadline because we do not know the date of the "
        "action on your notice. For SNAP, you have {n} days from that date. Look for the date on "
        "your notice and count from there.",
        Lang.es: "No pudimos calcular su fecha límite porque no sabemos la fecha de la decisión "
        "en su aviso. Para SNAP, tiene {n} días desde esa fecha. Busque la fecha en su aviso y "
        "cuente desde ahí.",
    },
    "ap_deadline_other": {
        Lang.en: "We did not work out a deadline for this notice. Look for the appeal deadline "
        "printed on it, and call the DHS HelpLine if it is not clear.",
        Lang.es: "No calculamos una fecha límite para este aviso. Busque la fecha límite de "
        "apelación impresa en el aviso y llame a la línea de ayuda del DHS si no está claro.",
    },
    "ap_where": {
        Lang.en: "Where to send it: bring or send it to your County Assistance Office (find it "
        "at {cao}), or call the Statewide Customer Service Center at {phone} (Philadelphia: "
        "{philly}) and ask how to send it. Keep a copy and write down the date you sent it.",
        Lang.es: "Dónde enviarla: llévela o envíela a su Oficina de Asistencia del Condado "
        "(encuéntrela en {cao}) o llame al Centro Estatal de Servicio al Cliente al {phone} "
        "(Filadelfia: {philly}) y pregunte cómo enviarla. Guarde una copia y anote la fecha en "
        "que la envió.",
    },
    "ap_help": {
        Lang.en: "Free legal help with Medicaid: PHLP Helpline {phone}.",
        Lang.es: "Ayuda legal gratis con Medicaid: línea de ayuda de PHLP {phone}.",
    },
    "ap_title": {
        Lang.en: "Request for a fair hearing",
        Lang.es: "Solicitud de audiencia imparcial",
    },
    "ap_name": {Lang.en: "Name", Lang.es: "Nombre"},
    "ap_open": {
        Lang.en: "I am asking for a fair hearing about the decision on my {programs}.",
        Lang.es: "Pido una audiencia imparcial sobre la decisión de mi {programs}.",
    },
    "ap_notice_date": {
        Lang.en: "The date on my notice is {d}.",
        Lang.es: "La fecha de mi aviso es el {d}.",
    },
    "ap_notice_date_blank": {
        Lang.en: "The date on my notice is {b}.",
        Lang.es: "La fecha de mi aviso es el {b}.",
    },
    "ap_notice_reason": {
        Lang.en: 'My notice says: "{r}"',
        Lang.es: 'Mi aviso dice: "{r}"',
    },
    "ap_think_wrong": {
        Lang.en: "I think this decision may be wrong. These are the facts I gave CoverageKeeper. "
        "I can send proof of each one:",
        Lang.es: "Creo que esta decisión puede estar equivocada. Estos son los datos que di a "
        "CoverageKeeper. Puedo enviar pruebas de cada uno:",
    },
    "ap_no_facts": {
        Lang.en: "(Write the facts you want the hearing officer to know.)",
        Lang.es: "(Escriba los datos que quiere que conozca la persona que dirige la audiencia.)",
    },
    "ap_rule_intro": {
        Lang.en: "I believe this rule applies to me:",
        Lang.es: "Creo que esta regla se aplica a mí:",
    },
    "ap_rule_none": {
        Lang.en: "I believe the decision does not match the rules that apply to me. My reason:",
        Lang.es: "Creo que la decisión no corresponde a las reglas que se me aplican. Mi razón:",
    },
    "ap_source": {Lang.en: "Source", Lang.es: "Fuente"},
    "ap_request": {
        Lang.en: "Please tell me the date, time and place of the hearing. Please look again at "
        "my case with the facts above.",
        Lang.es: "Por favor, dígame la fecha, la hora y el lugar de la audiencia. Por favor, "
        "revise mi caso otra vez con los datos de arriba.",
    },
    "ap_interp": {
        Lang.en: "I need an interpreter or other language help. Language: {b}",
        Lang.es: "Necesito un intérprete u otra ayuda de idioma. Idioma: {b}",
    },
    "ap_attach": {
        Lang.en: "I will send copies of my proof. I am keeping the originals.",
        Lang.es: "Enviaré copias de mis pruebas. Me quedo con los originales.",
    },
    "ap_sources": {
        Lang.en: "Sources for the SNAP time limit: 55 Pa. Code 275.3(b)(4) and 7 CFR 273.15(g).",
        Lang.es: "Fuentes del plazo de SNAP: 55 Pa. Code 275.3(b)(4) y 7 CFR 273.15(g).",
    },
    # clinician
    "cl_header": {
        Lang.en: "Draft letter for a clinician, not an official DHS form",
        Lang.es: "Borrador de carta para un profesional de salud, no es un formulario oficial "
        "del DHS",
    },
    "cl_title": {
        Lang.en: "Request for a clinician statement",
        Lang.es: "Solicitud de una declaración de un profesional de salud",
    },
    "cl_to": {
        Lang.en: "Clinician and clinic: {b}",
        Lang.es: "Profesional de salud y clínica: {b}",
    },
    "cl_from": {Lang.en: "Patient name: {b}", Lang.es: "Nombre del paciente: {b}"},
    "cl_body": {
        Lang.en: "Dear clinician: I am asking you for a short signed statement about my health. "
        "I will give it to my County Assistance Office. The office will use it to decide if my "
        "health exempts me from the Medicaid or SNAP work requirement. Please describe my "
        "condition and how it limits my work or daily activities. Use your own words, as you "
        "judge appropriate. I am not asking you for any particular finding. Please write only "
        "what is true to your professional knowledge.",
        Lang.es: "Estimado profesional de salud: Le pido una declaración corta y firmada sobre mi "
        "salud. La entregaré a mi Oficina de Asistencia del Condado para que considere si "
        "califico para una exención del requisito de trabajo de Medicaid o SNAP por mi salud. "
        "Por favor, describa mi condición y cómo limita mi capacidad para trabajar o hacer "
        "actividades diarias, con sus propias palabras y como usted lo juzgue apropiado. No le "
        "pido ninguna conclusión en particular. Por favor, escriba solo lo que sea verdad según "
        "su conocimiento profesional.",
    },
    "cl_cond": {
        Lang.en: "Condition or conditions, in your words (share only what you judge appropriate):",
        Lang.es: "Condición o condiciones, con sus palabras (comparta solo lo que usted juzgue "
        "apropiado):",
    },
    "cl_mark": {
        Lang.en: "For the clinician: mark all that apply",
        Lang.es: "Para el profesional de salud: marque todo lo que corresponda",
    },
    "cl_limits": {
        Lang.en: "This condition limits the patient's:",
        Lang.es: "Esta condición limita en el paciente:",
    },
    "cl_dur": {
        Lang.en: "Expected length of these limits:",
        Lang.es: "Duración esperada de estas limitaciones:",
    },
    "cl_sign_h": {
        Lang.en: "Clinician signature",
        Lang.es: "Firma del profesional de salud",
    },
    "cl_proof": {
        Lang.en: "Why we are asking: our rules check lists a doctor's statement about the "
        "condition and how it limits work as proof for this exemption.",
        Lang.es: "Por qué lo pedimos: nuestra revisión de reglas indica que una declaración del "
        "médico sobre la condición y cómo limita el trabajo sirve como prueba de esta exención.",
    },
    "cl_foot": {
        Lang.en: "The patient made this draft with CoverageKeeper, a student prototype. The "
        "County Assistance Office decides what it accepts. The patient can ask the office what it "
        "needs before sending. Rules: {a} and {b}.",
        Lang.es: "El paciente hizo este borrador con CoverageKeeper, un prototipo de "
        "estudiantes. La Oficina de Asistencia del Condado decide qué acepta. El paciente puede "
        "preguntar a la oficina qué necesita antes de enviarlo. Reglas: {a} y {b}.",
    },
    # bundle
    "bn_title": {Lang.en: "Proof bundle", Lang.es: "Paquete de pruebas"},
    "bn_intro": {
        Lang.en: "A draft bundle made with CoverageKeeper from the facts and documents the "
        "person gave. It is not an official DHS form. Check the size and file type "
        "limits where you upload, or ask your County Assistance Office.",
        Lang.es: "Un paquete borrador hecho con CoverageKeeper con los datos y documentos que la "
        "persona dio. No es un formulario oficial del DHS. Revise los límites de tamaño y tipo de "
        "archivo donde lo suba, o pregunte a su Oficina de Asistencia del Condado.",
    },
    "bn_included": {Lang.en: "What is in this bundle", Lang.es: "Qué incluye este paquete"},
    "bn_left_out": {Lang.en: "What was left out", Lang.es: "Qué se dejó fuera"},
    "bn_nothing_left": {
        Lang.en: "Nothing was left out.",
        Lang.es: "No se dejó nada fuera.",
    },
    "bn_redacted": {
        Lang.en: "Privacy option on: fields the rules did not need were removed. Their names are "
        "listed below and their values are not in this file.",
        Lang.es: "Opción de privacidad activada: se quitaron los campos que las reglas no "
        "necesitaron. Sus nombres están en la lista y sus valores no están en este archivo.",
    },
    "bn_not_chosen": {Lang.en: "{s} (not chosen)", Lang.es: "{s} (no elegido)"},
    "bn_doc_not_chosen": {
        Lang.en: "{d} (document not chosen)",
        Lang.es: "{d} (documento no elegido)",
    },
    "bn_summary_text": {
        Lang.en: "{d}: automatic summary text (privacy option)",
        Lang.es: "{d}: texto del resumen automático (opción de privacidad)",
    },
    "bn_fields_dropped": {
        Lang.en: "{d}: {f} (privacy option)",
        Lang.es: "{d}: {f} (opción de privacidad)",
    },
    "bn_no_docs": {
        Lang.en: "No documents were chosen or uploaded.",
        Lang.es: "No se eligió ni se subió ningún documento.",
    },
    "bn_fields_read": {
        Lang.en: "What we read from this document:",
        Lang.es: "Lo que leímos de este documento:",
    },
    "bn_name_hint": {
        Lang.en: "Write your name and case number on every page you send.",
        Lang.es: "Escriba su nombre y su número de caso en cada página que envíe.",
    },
    "bn_skipped_appeal": {
        Lang.en: "Request for a fair hearing (not needed for these answers)",
        Lang.es: "Solicitud de audiencia imparcial (no hace falta con estas respuestas)",
    },
    "bn_skipped_clin": {
        Lang.en: "Clinician letter (not needed for these answers)",
        Lang.es: "Carta para un profesional de salud (no hace falta con estas respuestas)",
    },
}

SECTION_LABEL: dict[str, dict[Lang, str]] = {
    "summary": {Lang.en: "Summary of the check", Lang.es: "Resumen de la revisión"},
    "rules": {Lang.en: "Rule by rule", Lang.es: "Regla por regla"},
    "checklist": {Lang.en: "Proof checklist", Lang.es: "Lista de pruebas"},
    "documents": {Lang.en: "Your documents", Lang.es: "Sus documentos"},
    "appeal": {Lang.en: "Request for a fair hearing", Lang.es: "Solicitud de audiencia"},
    "clinician": {Lang.en: "Clinician letter", Lang.es: "Carta para el profesional de salud"},
}

CLIN_LIMITS: dict[Lang, list[str]] = {
    Lang.en: [
        "ability to work at all",
        "ability to work a set number of hours a week. Hours: " + SHORT_BLANK,
        "lifting, standing, walking or using hands",
        "thinking, memory, concentration or dealing with people",
        "seeing, hearing or communicating",
        "self-care or daily tasks without help",
        "schedule, because of treatment or appointments",
        "other: " + BLANK,
    ],
    Lang.es: [
        "capacidad para trabajar en general",
        "capacidad para trabajar un número fijo de horas por semana. Horas: " + SHORT_BLANK,
        "cargar peso, estar de pie, caminar o usar las manos",
        "pensar, memoria, concentración o trato con otras personas",
        "ver, oír o comunicarse",
        "cuidado personal o tareas diarias sin ayuda",
        "horario, por tratamientos o citas",
        "otra: " + BLANK,
    ],
}
CLIN_DURATION: dict[Lang, list[str]] = {
    Lang.en: ["less than 12 months", "12 months or more", "lasting or permanent", "not sure"],
    Lang.es: ["menos de 12 meses", "12 meses o más", "duradera o permanente", "no estoy seguro"],
}

LEVEL = {
    "full_time": {Lang.en: "full time", Lang.es: "tiempo completo"},
    "half_time": {Lang.en: "half time", Lang.es: "medio tiempo"},
    "less_than_half_time": {
        Lang.en: "less than half time",
        Lang.es: "menos de medio tiempo",
    },
}


def _tx(key: str, lang: Lang, **kw: Any) -> str:
    return T[key][lang].format(**kw) if kw else T[key][lang]


# ---------- stated facts (only what the person gave us) ----------


def stated_facts(facts: Facts, lang: Lang) -> list[str]:
    """Plain sentences for the facts the person gave. Unknown and false facts are left out."""
    es = lang == Lang.es
    out: list[str] = []

    def add(en: str, sp: str) -> None:
        out.append(sp if es else en)

    if facts.higher_education_student:
        add("I am a college or university student.", "Soy estudiante universitario.")
    if facts.enrolled_in_school:
        level = LEVEL.get(facts.school_enrollment_level or "")
        if level:
            add(
                f"I am enrolled in school, {level[Lang.en]}.",
                f"Estoy inscrito en la escuela, {level[Lang.es]}.",
            )
        else:
            add("I am enrolled in school.", "Estoy inscrito en la escuela.")
    if facts.work_study:
        add("I have a work-study job.", "Tengo un trabajo de estudio y trabajo (work-study).")
    if facts.monthly_work_hours is not None:
        h = f"{facts.monthly_work_hours:g}"
        add(f"I work about {h} hours a month.", f"Trabajo unas {h} horas al mes.")
    if facts.monthly_earned_income is not None:
        m = f"${facts.monthly_earned_income:,.2f}".replace(".00", "")
        add(f"I earn about {m} a month.", f"Gano unos {m} al mes.")
    if facts.monthly_volunteer_hours:
        h = f"{facts.monthly_volunteer_hours:g}"
        add(f"I volunteer about {h} hours a month.", f"Hago voluntariado unas {h} horas al mes.")
    if facts.child_under_6 or facts.parent_of_child_under_14 or facts.parent_of_child_under_18:
        add("I care for a child in my household.", "Cuido a un niño en mi hogar.")
    if facts.caregiver_of_disabled_person:
        add(
            "I care for a person with a disability.",
            "Cuido a una persona con una discapacidad.",
        )
    if facts.medically_frail or facts.has_disability:
        add(
            "I have a health condition or disability that limits my work.",
            "Tengo una condición de salud o discapacidad que limita mi trabajo.",
        )
    if facts.pregnant or facts.pregnant_or_postpartum:
        add("I am pregnant or recently gave birth.", "Estoy embarazada o di a luz hace poco.")
    if facts.in_sud_treatment:
        add("I am in treatment for substance use.", "Estoy en tratamiento por uso de sustancias.")
    if facts.receiving_unemployment:
        add("I receive unemployment benefits.", "Recibo beneficios de desempleo.")
    if facts.veteran:
        add("I am a veteran.", "Soy veterano.")
    return out


# ---------- appeal ----------


def appeal_deadline(facts: Facts) -> tuple[date | None, date | None]:
    """(deadline, action date). Only from a known SNAP action date, never guessed.

    Uses the SNAP denial date, or the notice date when the notice is a SNAP denial or when SNAP
    is the only program. Anything else gives (None, None).
    """
    action = facts.snap_denial_date
    snap_notice = facts.snap_denied or facts.programs == [Program.snap]
    if action is None and facts.notice_date is not None and snap_notice:
        action = facts.notice_date
    if action is None:
        return None, None
    return fair_hearing_deadline(action), action


def _met_hits(
    results: list[ProgramResult], programs: set[Program]
) -> list[tuple[Program, RuleHit]]:
    return [
        (r.program, h) for r in results if r.program in programs for h in r.hits if h.met is True
    ]


def _appeal_programs(facts: Facts, results: list[ProgramResult]) -> set[Program]:
    if facts.snap_denied or facts.snap_denial_date:
        return {Program.snap}
    return {r.program for r in results} or set(facts.programs)


def appeal_suggested(facts: Facts, results: list[ProgramResult]) -> bool:
    """A notice or denial is known, and the rules say the person is exempt or compliant.

    That is the "the notice may be wrong" case. At-risk results do not trigger it.
    """
    has_notice = bool(facts.notice_date or facts.snap_denial_date or facts.snap_denied)
    ok = any(r.status in (Status.exempt, Status.compliant) for r in results)
    return has_notice and ok and bool(_met_hits(results, _appeal_programs(facts, results)))


def _notice_reason(documents: list[ExtractedDocument]) -> str | None:
    for d in documents:
        if d.doc_type in (DocType.snap_notice, DocType.dhs_notice):
            r = d.fields.get("reason_text")
            if isinstance(r, str) and r.strip():
                return r.strip()
    return None


def _who(req: Ring2Request) -> str:
    """Name for the page: typed, else read from the person's own documents, else blank."""
    return pk.known_name(req.name, req.documents, use_documents=not getattr(req, "redact", False))


def _case(req: Ring2Request) -> str:
    return "" if getattr(req, "redact", False) else pk.known_case_number(req.documents)


def build_appeal(req: Ring2Request, today: date | None = None) -> Draft:
    lang, facts = req.lang, req.facts
    today = today or date.today()
    deadline, action = appeal_deadline(facts)
    programs = _appeal_programs(facts, req.results)
    county = facts.county or T["county_blank"][lang]
    snap_in = Program.snap in programs
    who = _who(req)
    names = " / ".join(pk.PROGRAM_NAME[p][lang] for p in sorted(programs, key=lambda p: p.value))
    b: list[Block] = []

    b.append(("box", _tx("not_official", lang)))
    # Note for the person, shown as a shaded box that is not part of the letter
    b.append(("ntitle", _tx("ap_note_h", lang)))
    b.append(("ntext", _tx("ap_note_form", lang)))
    if deadline and action:
        b.append(
            (
                "nbold",
                _tx(
                    "ap_deadline_known",
                    lang,
                    d=pk._fmt_date(deadline, lang),
                    n=SNAP_HEARING_DAYS,
                    a=pk._fmt_date(action, lang),
                ),
            )
        )
        b.append(("ntext", _tx("ap_sources", lang)))
    elif snap_in:
        b.append(("nbold", _tx("ap_deadline_unknown_snap", lang, n=SNAP_HEARING_DAYS)))
        b.append(("ntext", _tx("ap_sources", lang)))
    else:
        b.append(("nbold", _tx("ap_deadline_other", lang)))
    b.append(
        (
            "ntext",
            _tx(
                "ap_where",
                lang,
                cao=pk.CAO_URL,
                phone=pk.SCSC_PHONE,
                philly=pk.SCSC_PHILLY,
            ),
        )
    )
    if Program.medicaid in programs:
        b.append(("ntext", _tx("ap_help", lang, phone=pk.PHLP_HELPLINE)))
    b.append(("gap", ""))

    # The letter: sender block to fill in, date, recipient, subject, body, closing, signature
    notice_for_grid = facts.snap_denial_date or facts.notice_date
    nd = pk._fmt_date(notice_for_grid, lang) if notice_for_grid else ""
    b.append(("fill", f"{_tx('f_name', lang)}\t{who}\t1\t11"))
    b.append(("fill", f"{_tx('f_case', lang)}\t{_case(req)}\t1\t11"))
    b.append(("fill", f"{_tx('f_address', lang)}\t\t2\t11"))
    b.append(("fill", f"{_tx('f_phone', lang)}\t\t1\t11"))
    b.append(("fill", f"{_tx('f_notice_date', lang)}\t{nd}\t1\t11"))
    b.append(("fill", f"{_tx('f_program', lang)}\t{names}\t2\t11"))
    b.append(("ldate", f"{_tx('date', lang)}: {pk._fmt_date(today, lang)}"))
    b.append(("lto", f"{_tx('to', lang)}: {_tx('cao', lang, county=county)}"))
    b.append(("lre", f"Re: {_tx('ap_title', lang)}"))
    b.append(("lbody", _tx("ap_open", lang, programs=names)))
    date_for_notice = facts.snap_denial_date or facts.notice_date
    if date_for_notice:
        b.append(("lbody", _tx("ap_notice_date", lang, d=pk._fmt_date(date_for_notice, lang))))
    else:
        b.append(("lbody", _tx("ap_notice_date_blank", lang, b=SHORT_BLANK)))
    reason = _notice_reason(req.documents)
    if reason:
        b.append(("lbody", _tx("ap_notice_reason", lang, r=reason)))

    mine = stated_facts(facts, lang)
    b.append(("lbody", _tx("ap_think_wrong", lang)))
    if mine:
        for line in mine:
            b.append(("bullet", line))
    else:
        b.append(("note", _tx("ap_no_facts", lang)))

    hits = _met_hits(req.results, programs)
    if hits:
        b.append(("lbody", _tx("ap_rule_intro", lang)))
        seen: set[str] = set()
        for _prog, h in hits:
            if h.rule_id in seen:
                continue
            seen.add(h.rule_id)
            b.append(("bullet", f"{h.title} ({h.rule_id})"))
            b.append(("small", f"{_tx('ap_source', lang)}: {h.citation_url}"))
    else:
        b.append(("lbody", _tx("ap_rule_none", lang)))
        b.append(("lbody", BLANK * 3))

    b.append(("wlines", f"{_tx('ap_reason', lang)}\t3"))
    b.append(("lbody", _tx("ap_request", lang)))
    b.append(("check", _tx("ap_interp", lang, b=SHORT_BLANK)))
    b.append(("lbody", _tx("ap_attach", lang)))
    b.append(("lclose", _tx("closing", lang)))
    b.append(("fill", f"{_tx('f_sign', lang)}\t\t1\t14"))
    b.append(("fill", f"{_tx('f_date', lang)}\t\t1\t14"))
    b.append(("h3", _tx("rep_h", lang)))
    b.append(("fill", f"{_tx('rep_name', lang)}\t\t1\t11"))
    b.append(("fill", f"{_tx('rep_rel', lang)}\t\t1\t11"))
    b.append(("fill", f"{_tx('f_phone', lang)}\t\t1\t11"))
    b.append(("fill", f"{_tx('rep_sign', lang)}\t\t1\t11"))

    fname = (
        "coveragekeeper-appeal-request-es.pdf"
        if lang == Lang.es
        else ("coveragekeeper-appeal-request.pdf")
    )
    return Draft(
        blocks=b,
        filename=fname,
        suggested=appeal_suggested(facts, req.results),
        deadline=deadline,
        today=today,
    )


# ---------- clinician letter ----------


def clinician_suggested(facts: Facts, results: list[ProgramResult]) -> bool:
    if facts.medically_frail or facts.has_disability:
        return True
    return any(
        h.met is True and ("FRAIL" in h.rule_id.upper() or "UNFIT" in h.rule_id.upper())
        for r in results
        for h in r.hits
    )


def build_clinician(req: Ring2Request, today: date | None = None, name: str | None = None) -> Draft:
    lang = req.lang
    today = today or date.today()
    who = name if name is not None else _who(req)
    if name == "":
        who = ""
    b: list[Block] = [
        ("box", _tx("cl_header", lang)),
        ("lre", f"Re: {_tx('cl_title', lang)}"),
        ("lbody", _tx("cl_body", lang)),
        ("small", _tx("cl_proof", lang)),
        ("fill", f"{_tx('cl_patient_name', lang)}\t{who}\t1\t10"),
        ("fill", f"{_tx('cl_dob', lang)}\t\t1\t10"),
        ("wlines", f"{_tx('cl_cond', lang)}\t2"),
        ("bold", f"{_tx('cl_mark', lang)}. {_tx('cl_limits', lang)}"),
    ]
    b += [("check", x) for x in CLIN_LIMITS[lang]]
    b.append(("p", _tx("cl_dur", lang)))
    b += [("check", x) for x in CLIN_DURATION[lang]]
    b.append(("small", _tx("cl_consent", lang)))
    b.append(("fill", f"{_tx('cl_patient_sign', lang)}\t\t1\t12"))
    b.append(("fill", f"{_tx('f_date', lang)}\t\t1\t12"))
    b.append(("fill", f"{_tx('cl_name', lang)}\t\t1\t10"))
    b.append(("fill", f"{_tx('cl_cred', lang)}\t\t1\t10"))
    b.append(("fill", f"{_tx('cl_license', lang)}\t\t1\t10"))
    b.append(("fill", f"{_tx('cl_npi', lang)}\t\t1\t10"))
    b.append(("fill", f"{_tx('cl_practice', lang)}\t\t1\t10"))
    b.append(("fill", f"{_tx('f_phone', lang)}\t\t1\t10"))
    b.append(("fill", f"{_tx('cl_practice_addr', lang)}\t\t2\t10"))
    b.append(("fill", f"{_tx('cl_sign', lang)}\t\t1\t12"))
    b.append(("fill", f"{_tx('f_date', lang)}\t\t1\t12"))
    b.append(
        (
            "small",
            _tx("cl_foot", lang, a=medicaid_rules.CFR_554, b=snap_rules.USC_2015),
        )
    )
    fname = (
        "coveragekeeper-clinician-letter-es.pdf"
        if lang == Lang.es
        else ("coveragekeeper-clinician-letter.pdf")
    )
    return Draft(
        blocks=b,
        filename=fname,
        suggested=clinician_suggested(req.facts, req.results),
        today=today,
    )


# ---------- bundle ----------

# Fields the rules can use, per document type. With the privacy option on, every other
# extracted field (dates of birth, account numbers, addresses, diagnoses, ...) is left out.
KEEP_FIELDS = pk.KEEP_FIELDS
split_fields = pk.split_fields


def _label(key: str) -> str:
    return key.replace("_", " ")


def _bundle_docs(req: BundleRequest) -> list[tuple[int, ExtractedDocument]]:
    if req.document_indexes is None:
        return list(enumerate(req.documents))
    chosen = set(req.document_indexes)
    return [(i, d) for i, d in enumerate(req.documents) if i in chosen]


def build_bundle(req: BundleRequest, today: date | None = None) -> Draft:
    lang = req.lang
    today = today or date.today()
    lang_label = SECTION_LABEL
    wanted = [s for s in SECTION_ORDER if s in req.include]
    included: list[str] = []
    left_out: list[str] = []
    body: list[Block] = []
    pr = PacketRequest(
        facts=req.facts, results=req.results, documents=req.documents, lang=lang, name=req.name
    )

    for s in SECTION_ORDER:
        if s not in wanted:
            left_out.append(_tx("bn_not_chosen", lang, s=lang_label[s][lang]))

    if "summary" in wanted:
        included.append(lang_label["summary"][lang])
        body.append(("h2", lang_label["summary"][lang]))
        if not req.results:
            body.append(("note", pk.S["no_results"][lang]))
        for r in req.results:
            dl = pk._fmt_date(r.deadline, lang) if r.deadline else ""
            body.append(
                (
                    "verdict",
                    "\t".join(
                        [
                            pk.PROGRAM_NAME[r.program][lang],
                            pk.STATUS_LABEL[r.status][lang],
                            r.status.value,
                            dl,
                            " ".join([pk.status_text(r, lang), *pk.caveat_lines(r, lang)]),
                        ]
                    ),
                )
            )
        if req.results:
            body.append(("small", pk.S["standing"][lang]))
        body.append(("small", decision_note(req.results, lang, final=False)))

    if "rules" in wanted:
        included.append(lang_label["rules"][lang])
        body.append(("h2", lang_label["rules"][lang]))
        skipped = 0
        for r in req.results:
            hits = pk.applied_hits(r)
            skipped += len(r.hits) - len(hits)
            if not hits:
                continue
            if len(req.results) > 1:
                body.append(("bold", pk.PROGRAM_NAME[r.program][lang]))
            for h in hits:
                body.append(
                    (
                        "hit",
                        "\t".join(
                            [
                                pk._hit_line(h, lang),
                                "good" if h.met else "accent",
                                f"{h.title} ({h.rule_id})",
                                h.explanation,
                                f"{pk.S['source'][lang]}: {h.citation_url}",
                            ]
                        ),
                    )
                )
        if skipped:
            body.append(("small", pk.S["other_rules"][lang].format(n=skipped)))

    if "checklist" in wanted:
        included.append(lang_label["checklist"][lang])
        body.append(("h2", lang_label["checklist"][lang]))
        items = pk.build_checklist(req.results, req.documents)
        if not items:
            body.append(("note", pk.S["nothing_needed"][lang]))
        else:
            body.append(("small", pk.S["checklist_intro"][lang]))
        for item, have in items:
            tag = pk.S["have_it"][lang] if have else pk.S["need_it"][lang]
            body.append(("check_done" if have else "check", f"{item}\t{tag}"))
        extra = pk.other_proof(req.results, req.documents)
        if extra:
            body.append(("small", f"{pk.S['other_proof'][lang]}: " + ", ".join(extra) + "."))

    docs = _bundle_docs(req)
    if "documents" in wanted:
        included.append(lang_label["documents"][lang])
        body.append(("h2", lang_label["documents"][lang]))
        if not docs:
            body.append(("note", _tx("bn_no_docs", lang)))
        for _i, d in docs:
            label = pk.DOC_LABEL[d.doc_type][lang]
            kept, dropped = split_fields(d, req.redact)
            if req.redact:
                left_out.append(_tx("bn_summary_text", lang, d=label))
                if dropped:
                    left_out.append(
                        _tx(
                            "bn_fields_dropped",
                            lang,
                            d=label,
                            f=", ".join(_label(k) for k in dropped),
                        )
                    )
                desc = ""
            else:
                desc = pk.safe_summary(d, pr, lang)
            body.append(("doc", f"{label}\t{d.filename or ''}\t{desc}"))
            shown = {k: v for k, v in kept.items() if v not in (None, "")}
            if shown:
                body.append(("kvhead", pk.S["fields_read"][lang]))
                for k, v in shown.items():
                    body.append(("kv", f"{pk.field_label(k)}\t{pk.field_value(v, lang, k)}"))
        if req.document_indexes is not None:
            for i, d in enumerate(req.documents):
                if i not in set(req.document_indexes):
                    left_out.append(
                        _tx("bn_doc_not_chosen", lang, d=pk.DOC_LABEL[d.doc_type][lang])
                    )

    if "appeal" in wanted:
        a = build_appeal(req, today)
        if a.suggested:
            included.append(lang_label["appeal"][lang])
            body.append(("page", ""))
            body += a.blocks
        else:
            left_out.append(_tx("bn_skipped_appeal", lang))
    if "clinician" in wanted:
        c = build_clinician(req, today)
        if c.suggested:
            included.append(lang_label["clinician"][lang])
            body.append(("page", ""))
            body += c.blocks
        else:
            left_out.append(_tx("bn_skipped_clin", lang))

    head: list[Block] = [
        ("title", _tx("bn_title", lang)),
        ("small", _tx("bn_intro", lang)),
        ("fill", f"{_tx('f_name', lang)}\t{_who(req)}\t1\t12"),
        ("fill", f"{_tx('f_case', lang)}\t{_case(req)}\t1\t12"),
        ("fill", f"{pk.S['f_prepared'][lang]}\t{pk._fmt_date(today, lang)}\t1\t12"),
        ("fill", f"{_tx('f_phone', lang)}\t\t1\t12"),
        ("small", _tx("bn_name_hint", lang)),
    ]
    if req.redact:
        head.append(("bold", _tx("bn_redacted", lang)))
    head.append(("h3", _tx("bn_included", lang)))
    head += [("bullet", x) for x in included] or [("note", "-")]
    head.append(("h3", _tx("bn_left_out", lang)))
    head += [("bullet", x) for x in left_out] or [("note", _tx("bn_nothing_left", lang))]

    fname = (
        "coveragekeeper-proof-bundle-es.pdf"
        if lang == Lang.es
        else ("coveragekeeper-proof-bundle.pdf")
    )
    return Draft(
        blocks=head + body,
        filename=fname,
        suggested=True,
        included=included,
        left_out=left_out,
        today=today,
        who=(req.name or "").strip(),
    )


# ---------- rendering ----------

_BLANK_LINE = BLANK


def preview_blocks(blocks: list[Block], lang: Lang = Lang.en) -> list[Block]:
    """The plain blocks the page shows. PDF-only kinds are turned into the older kinds."""
    out: list[Block] = []
    for kind, text in blocks:
        if kind == "page":
            continue
        if kind in ("ntitle",):
            out.append(("h3", text))
        elif kind == "nbold":
            out.append(("bold", text))
        elif kind == "ntext":
            out.append(("small", text))
        elif kind in ("lfrom", "ldate", "lto", "lbody", "lclose", "lsign"):
            out.append(("p", text))
        elif kind == "lre":
            out.append(("bold", text))
        elif kind == "fill":
            label, value, _span, _h = text.split("\t")
            out.append(("p", f"{label}: {value or '____________'}"))
        elif kind == "wlines":
            out.append(("p", text.split("\t")[0]))
        elif kind == "ident":
            k, _, v = text.partition("\t")
            out.append(("p", f"{k}: {v}"))
        elif kind == "verdict":
            prog, status, _key, dl, _adv = text.split("\t")
            out.append(("bold", prog))
            out.append(("p", status))
            if dl:
                out.append(("p", f"{pk.S['deadline'][lang]}: {dl}"))
        elif kind == "hit":
            label, _c, title, why, src = text.split("\t")
            out.append(("p", f"[{label}] {title}"))
            out.append(("small", why))
            out.append(("small", src))
        elif kind == "doc":
            label, fname, desc = text.split("\t")
            out.append(("bold", f"{label}{' - ' + fname if fname else ''}"))
            if desc:
                out.append(("p", desc))
        elif kind == "kvhead":
            out.append(("small", text))
        elif kind == "kv":
            k, _, v = text.partition("\t")
            out.append(("bullet", f"{k}: {v}"))
        elif kind in ("check", "check_done") and "\t" in text:
            item, _, tag = text.partition("\t")
            out.append((kind, f"{item} ({tag})"))
        else:
            out.append((kind, text))
    return out


def render_blocks(
    blocks: list[Block],
    lang: Lang,
    title: str,
    today: date | None = None,
    who: str = "",
    max_pages: int | None = None,
) -> tuple[bytes, int]:
    """Draw blocks with the shared PDF style. Returns (bytes, page count).

    Tries normal spacing first, then tighter ones when the last page would be nearly empty
    (or, with max_pages, when the page limit is not met).
    """
    best: tuple[ps.StyledPDF, float] | None = None
    for tight in (0, 1, 2):
        pdf = ps.StyledPDF(lang, title, today or date.today(), who=who, tight=tight)
        pdf.add_page()
        draw_blocks(pdf, blocks, lang)
        body = pdf.page_break_trigger - pdf.t_margin
        tail = 1.0 if pdf.page_no() == 1 else (pdf.get_y() - pdf.t_margin) / body
        if best is None or tail > best[1] or pdf.page_no() < best[0].page_no():
            best = (pdf, tail)
        if best[1] >= 0.4 and (max_pages is None or best[0].page_no() <= max_pages):
            break
        if max_pages is None and tight >= 1:
            break
    pdf = best[0]
    return bytes(pdf.output()), pdf.page_no()


def _need_after(pdf: ps.StyledPDF, blocks: list[Block], i: int, lang: Lang) -> float:
    """Millimetres of the content after a heading that should stay on the heading's page."""
    # Skip a short intro paragraph, so the heading, the intro and the first item stay together.
    extra = 0.0
    while i < len(blocks) and blocks[i][0] in ("small", "note", "p"):
        extra += 12
        i += 1
    if i >= len(blocks):
        return 26.0
    kind, text = blocks[i]
    if kind == "doc":
        label, fname, desc = text.split("\t")
        j, caption, kv = i + 1, "", []
        while j < len(blocks) and blocks[j][0] in ("kvhead", "kv"):
            if blocks[j][0] == "kvhead":
                caption = blocks[j][1]
            else:
                k, _, v = blocks[j][1].partition("\t")
                kv.append((k, v))
            j += 1
        return extra + pdf.card_need(fname, desc, caption, kv)
    if kind == "hit":
        label, color, title_, why, src = text.split("\t")
        row = [(title_, "B", "ink"), (label, "B", color), f"{why}\n{src}"]
        return extra + pdf.table_need([row], pk.RULE_WIDTHS, pk.rule_header(lang))
    if kind == "verdict":
        return extra + 45.0
    if kind in ("check", "check_done"):
        return extra + 16.0
    return extra + 26.0


def draw_blocks(pdf: ps.StyledPDF, blocks: list[Block], lang: Lang) -> None:
    """Draw blocks onto an open page of `pdf` (used by the combined packet too)."""
    i, n = 0, len(blocks)
    first = True
    while i < n:
        kind, text = blocks[i]
        if kind == "page":
            if not first:
                pdf.add_page()
            i += 1
            continue
        first = False
        # Kinds that draw as one group take the run of blocks they belong to.
        if kind in ("check", "check_done"):
            items: list[tuple[str, bool, str]] = []
            while i < n and blocks[i][0] in ("check", "check_done"):
                k, t = blocks[i]
                item, _, tag = t.partition("\t")
                items.append((item, k == "check_done", tag))
                i += 1
            if any(t for _, _, t in items):
                pdf.checklist(items)
            elif len(items) >= 3:
                pdf.check_grid([t for t, _, _ in items], cols=4 if len(items) == 4 else 2)
            else:
                pdf.checklist(items, size=ps.SIZE_SMALL)
            continue
        if kind in ("ntitle", "nbold", "ntext"):
            panel: list[tuple[str, float, str, Any, float]] = []
            while i < n and blocks[i][0] in ("ntitle", "nbold", "ntext"):
                k, t = blocks[i]
                if k == "ntitle":
                    panel.append((t, ps.SIZE_SMALL, "B", "teal", 1.2))
                elif k == "nbold":
                    panel.append((t, ps.SIZE_SMALL, "B", "ink", 1.2))
                else:
                    panel.append((t, ps.SIZE_SMALL, "", "ink", 1.2))
                i += 1
            pdf.panel(panel, fill=ps.PANEL, bar=ps.ACCENT)
            continue
        if kind == "fill":
            fields: list[tuple[str, str, int, float]] = []
            while i < n and blocks[i][0] == "fill":
                label, value, span, h = blocks[i][1].split("\t")
                fields.append((label, value, int(span), float(h)))
                i += 1
            pdf.fill_grid(fields)
            continue
        if kind == "wlines":
            label, count = text.split("\t")
            pdf.write_lines(label, int(count))
            i += 1
            continue
        if kind == "ident":
            rows: list[list[Any]] = []
            while i < n and blocks[i][0] == "ident":
                k, _, v = blocks[i][1].partition("\t")
                rows.append([(k, "", "muted"), (v, "B", "ink")])
                i += 1
            pdf.table(rows, [0.28, 0.72], size=ps.SIZE_BODY)
            continue
        if kind == "verdict":
            vit: list[tuple[str, float, str, Any, float]] = []
            while i < n and blocks[i][0] == "verdict":
                prog, status, key, dl, adv = blocks[i][1].split("\t")
                vit.append((prog, ps.SIZE_SMALL, "B", "muted", 0.6))
                vit.append((status, 15, "B", pk.STATUS_COLOR[Status(key)], 1.2))
                vit.append((adv, ps.SIZE_BODY, "", "ink", 1.4))
                if dl:
                    vit.append((f"{pk.S['send_by_label'][lang]}: {dl}", 12, "B", "accent", 3.5))
                elif i + 1 < n and blocks[i + 1][0] == "verdict":
                    vit[-1] = (*vit[-1][:4], 3.5)
                i += 1
            pdf.panel(vit, fill=ps.TEAL_TINT)
            continue
        if kind == "hit":
            hrows: list[list[Any]] = []
            while i < n and blocks[i][0] == "hit":
                label, color, title_, why, src = blocks[i][1].split("\t")
                hrows.append([(title_, "B", "ink"), (label, "B", color), f"{why}\n{src}"])
                i += 1
            pdf.table(
                hrows,
                [0.30, 0.11, 0.59],
                header=[pk.S["col_rule"][lang], pk.S["col_result"][lang], pk.S["col_why"][lang]],
            )
            continue
        if kind == "doc":
            label, fname, desc = text.split("\t")
            i += 1
            caption = ""
            kv: list[tuple[str, str]] = []
            while i < n and blocks[i][0] in ("kvhead", "kv"):
                if blocks[i][0] == "kvhead":
                    caption = blocks[i][1]
                else:
                    k, _, v = blocks[i][1].partition("\t")
                    kv.append((k, v))
                i += 1
            pdf.card(label, fname, desc, caption, kv)
            continue
        i += 1
        if kind == "title":
            pdf.h1(text)
        elif kind == "h2":
            pdf.h2(text, follow=_need_after(pdf, blocks, i, lang))
        elif kind == "h3":
            pdf.h3(text)
        elif kind == "p":
            pdf.para(text)
        elif kind == "bold":
            pdf.para(text, style="B")
        elif kind == "small":
            pdf.para(text, size=ps.SIZE_SMALL, color="muted")
        elif kind == "note":
            pdf.para(text, size=ps.SIZE_SMALL, style="I", color="muted")
        elif kind == "bullet":
            pdf.bullet(text)
        elif kind == "box":
            pdf.para(text, size=ps.SIZE_SMALL, style="B", color="muted", after=2.5)
        elif kind == "rule":
            pdf.rule()
        elif kind == "gap":
            pdf.ln(2.5)
        elif kind == "lfrom":
            pdf.letter_line("from", text)
        elif kind == "ldate":
            pdf.letter_line("date", text)
        elif kind == "lto":
            pdf.letter_line("to", text)
        elif kind == "lre":
            pdf.letter_line("re", text)
        elif kind == "lbody":
            pdf.letter_line("body", text)
        elif kind == "lclose":
            pdf.letter_line("close", text)
        elif kind == "lsign":
            pdf.letter_line("sign", text)


def _render(
    d: Draft, lang: Lang, title: str, max_pages: int | None = None
) -> tuple[bytes, int]:
    return render_blocks(d.blocks, lang, title, d.today, d.who, max_pages)


def _pdf_response(content: bytes, filename: str) -> Response:
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _preview(
    d: Draft, lang: Lang, title: str, max_pages: int | None = None
) -> DraftPreview:
    content, pages = _render(d, lang, title, max_pages)
    return DraftPreview(
        filename=d.filename,
        size_bytes=len(content),
        pages=pages,
        suggested=d.suggested,
        deadline=d.deadline,
        blocks=preview_blocks(d.blocks, lang),
        included=d.included or [],
        left_out=d.left_out or [],
    )


def appeal_pdf(req: Ring2Request) -> Response:
    d = build_appeal(req)
    return _pdf_response(_render(d, req.lang, T["ap_title"][req.lang])[0], d.filename)


def appeal_preview(req: Ring2Request) -> DraftPreview:
    return _preview(build_appeal(req), req.lang, T["ap_title"][req.lang])


def clinician_pdf(req: Ring2Request) -> Response:
    d = build_clinician(req)
    return _pdf_response(_render(d, req.lang, T["cl_title"][req.lang], 1)[0], d.filename)


def clinician_preview(req: Ring2Request) -> DraftPreview:
    return _preview(build_clinician(req), req.lang, T["cl_title"][req.lang], 1)


def bundle_pdf(req: BundleRequest) -> Response:
    d = build_bundle(req)
    return _pdf_response(_render(d, req.lang, T["bn_title"][req.lang])[0], d.filename)


def bundle_preview(req: BundleRequest) -> DraftPreview:
    return _preview(build_bundle(req), req.lang, T["bn_title"][req.lang])
