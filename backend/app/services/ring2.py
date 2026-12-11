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
from fpdf.enums import XPos, YPos
from pydantic import BaseModel, Field

from app.rules import medicaid as medicaid_rules
from app.rules import snap as snap_rules
from app.rules.engine import decision_note, fair_hearing_deadline
from app.schemas import (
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
    documents: list[ExtractedDocument] = Field(default_factory=list)
    lang: Lang = Lang.en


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
        Lang.en: "[ ] I need an interpreter or other language help. Language: {b}",
        Lang.es: "[ ] Necesito un intérprete u otra ayuda de idioma. Idioma: {b}",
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
        "I will give it to my County Assistance Office so it can consider whether I qualify for "
        "an exemption from the Medicaid or SNAP work requirement because of my health. Please "
        "describe my condition and how it limits my ability to work or do daily activities, in "
        "your own words and as you judge appropriate. I am not asking you for any particular "
        "finding. Please write only what is true to your professional knowledge.",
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


def build_appeal(req: Ring2Request, today: date | None = None) -> Draft:
    lang, facts = req.lang, req.facts
    today = today or date.today()
    deadline, action = appeal_deadline(facts)
    programs = _appeal_programs(facts, req.results)
    county = facts.county or T["county_blank"][lang]
    snap_in = Program.snap in programs
    names = " / ".join(pk.PROGRAM_NAME[p][lang] for p in sorted(programs, key=lambda p: p.value))
    b: list[Block] = []

    b.append(("title", _tx("ap_title", lang)))
    b.append(("box", _tx("not_official", lang)))
    # Note for the person
    b.append(("h3", _tx("ap_note_h", lang)))
    b.append(("small", _tx("ap_note_form", lang)))
    if deadline and action:
        b.append(
            (
                "bold",
                _tx(
                    "ap_deadline_known",
                    lang,
                    d=pk._fmt_date(deadline, lang),
                    n=SNAP_HEARING_DAYS,
                    a=pk._fmt_date(action, lang),
                ),
            )
        )
        b.append(("small", _tx("ap_sources", lang)))
    elif snap_in:
        b.append(("bold", _tx("ap_deadline_unknown_snap", lang, n=SNAP_HEARING_DAYS)))
        b.append(("small", _tx("ap_sources", lang)))
    else:
        b.append(("bold", _tx("ap_deadline_other", lang)))
    b.append(
        (
            "small",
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
        b.append(("small", _tx("ap_help", lang, phone=pk.PHLP_HELPLINE)))
    b.append(("rule", ""))

    # The letter
    b.append(("p", f"{_tx('date', lang)}: {pk._fmt_date(today, lang)}"))
    b.append(("p", f"{_tx('to', lang)}: {_tx('cao', lang, county=county)}"))
    b.append(("bold", f"Re: {_tx('ap_title', lang)}"))
    b.append(("p", f"{_tx('ap_name', lang)}: {BLANK}     {_tx('case_number', lang)}: {BLANK}"))
    b.append(("gap", ""))
    b.append(("p", _tx("ap_open", lang, programs=names)))
    date_for_notice = facts.snap_denial_date or facts.notice_date
    if date_for_notice:
        b.append(("p", _tx("ap_notice_date", lang, d=pk._fmt_date(date_for_notice, lang))))
    else:
        b.append(("p", _tx("ap_notice_date_blank", lang, b=SHORT_BLANK)))
    reason = _notice_reason(req.documents)
    if reason:
        b.append(("p", _tx("ap_notice_reason", lang, r=reason)))

    mine = stated_facts(facts, lang)
    b.append(("p", _tx("ap_think_wrong", lang)))
    if mine:
        for line in mine:
            b.append(("bullet", line))
    else:
        b.append(("note", _tx("ap_no_facts", lang)))

    hits = _met_hits(req.results, programs)
    if hits:
        b.append(("p", _tx("ap_rule_intro", lang)))
        seen: set[str] = set()
        for _prog, h in hits:
            if h.rule_id in seen:
                continue
            seen.add(h.rule_id)
            b.append(("bullet", f"{h.title} ({h.rule_id})"))
            b.append(("small", f"{_tx('ap_source', lang)}: {h.citation_url}"))
    else:
        b.append(("p", _tx("ap_rule_none", lang)))
        b.append(("p", BLANK * 3))

    b.append(("p", _tx("ap_request", lang)))
    b.append(("p", _tx("ap_interp", lang, b=SHORT_BLANK)))
    b.append(("p", _tx("ap_attach", lang)))
    b.append(("gap", ""))
    b.append(("p", f"{_tx('signature', lang)}: {BLANK}     {_tx('date', lang)}: {SHORT_BLANK}"))
    b.append(("p", f"{_tx('printed_name', lang)}: {BLANK}     {_tx('phone', lang)}: {SHORT_BLANK}"))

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


def build_clinician(req: Ring2Request, today: date | None = None) -> Draft:
    lang = req.lang
    today = today or date.today()
    b: list[Block] = [
        ("box", _tx("cl_header", lang)),
        ("title", _tx("cl_title", lang)),
        ("p", f"{_tx('date', lang)}: {pk._fmt_date(today, lang)}"),
        ("p", _tx("cl_to", lang, b=BLANK)),
        ("p", _tx("cl_from", lang, b=BLANK)),
        ("p", _tx("cl_body", lang)),
        ("small", _tx("cl_proof", lang)),
        ("h3", _tx("cl_cond", lang)),
        ("p", BLANK * 3),
        ("h3", _tx("cl_mark", lang)),
        ("p", _tx("cl_limits", lang)),
    ]
    b += [("check", x) for x in CLIN_LIMITS[lang]]
    b.append(("p", _tx("cl_dur", lang)))
    b += [("check", x) for x in CLIN_DURATION[lang]]
    b.append(("h3", _tx("cl_sign_h", lang)))
    b.append(("p", f"{_tx('signature', lang)}: {BLANK}     {_tx('date', lang)}: {SHORT_BLANK}"))
    pn = "Printed name and title" if lang == Lang.en else "Nombre y cargo"
    lic = "License or NPI" if lang == Lang.en else "Licencia o NPI"
    b.append(("p", f"{pn}: {BLANK}     {lic}: {SHORT_BLANK}"))
    clinic = "Clínica" if lang == Lang.es else "Clinic"
    b.append(("p", f"{_tx('phone', lang)}: {SHORT_BLANK}     {clinic}: {BLANK}"))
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
    return Draft(blocks=b, filename=fname, suggested=clinician_suggested(req.facts, req.results))


# ---------- bundle ----------

# Fields the rules can use, per document type. With the privacy option on, every other
# extracted field (dates of birth, account numbers, addresses, diagnoses, ...) is left out.
KEEP_FIELDS: dict[DocType, frozenset[str]] = {
    DocType.paystub: frozenset(
        {
            "employer",
            "pay_frequency",
            "period_start",
            "period_end",
            "period_hours",
            "period_gross_pay",
            "monthly_hours_estimate",
            "monthly_income_estimate",
        }
    ),
    DocType.dhs_notice: frozenset(
        {"program", "notice_type", "notice_date", "response_due", "renewal_date", "county"}
    ),
    DocType.snap_notice: frozenset(
        {
            "program",
            "notice_type",
            "notice_date",
            "reason_text",
            "county",
            "fair_hearing_deadline_computed",
        }
    ),
    DocType.school_enrollment: frozenset(
        {"school", "term", "credits", "enrollment_level", "term_start", "term_end"}
    ),
    DocType.financial_aid_offer: frozenset(
        {"school", "award_year", "term", "credits", "enrollment_status", "work_study_award"}
    ),
    DocType.medical_note: frozenset({"clinician", "practice", "care_needed", "note_date"}),
    DocType.other: frozenset(),
}


def _label(key: str) -> str:
    return key.replace("_", " ")


def split_fields(doc: ExtractedDocument, redact: bool) -> tuple[dict[str, Any], list[str]]:
    """(kept fields, names left out). Without redaction nothing is left out."""
    if not redact:
        return dict(doc.fields), []
    keep = KEEP_FIELDS.get(doc.doc_type, frozenset())
    kept = {k: v for k, v in doc.fields.items() if k in keep}
    return kept, [k for k in doc.fields if k not in keep]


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
        body.append(("small", decision_note(req.results, lang)))
        if not req.results:
            body.append(("note", pk.S["no_results"][lang]))
        for r in req.results:
            body.append(("bold", pk.PROGRAM_NAME[r.program][lang]))
            body.append(("p", pk.STATUS_LABEL[r.status][lang]))
            if r.deadline:
                body.append(("p", f"{pk.S['deadline'][lang]}: {pk._fmt_date(r.deadline, lang)}"))

    if "rules" in wanted:
        included.append(lang_label["rules"][lang])
        body.append(("h2", lang_label["rules"][lang]))
        for r in req.results:
            body.append(("bold", pk.PROGRAM_NAME[r.program][lang]))
            for h in r.hits:
                body.append(("p", f"[{pk._hit_line(h, lang)}] {h.title} ({h.rule_id})"))
                body.append(("small", h.explanation))
                body.append(("small", f"{pk.S['source'][lang]}: {h.citation_url}"))

    if "checklist" in wanted:
        included.append(lang_label["checklist"][lang])
        body.append(("h2", lang_label["checklist"][lang]))
        items = pk.build_checklist(req.results, req.documents)
        if not items:
            body.append(("note", pk.S["nothing_needed"][lang]))
        for item, have in items:
            tag = pk.S["have_it"][lang] if have else pk.S["need_it"][lang]
            body.append(("check_done" if have else "check", f"{item} ({tag})"))

    docs = _bundle_docs(req)
    if "documents" in wanted:
        included.append(lang_label["documents"][lang])
        body.append(("h2", lang_label["documents"][lang]))
        if not docs:
            body.append(("note", _tx("bn_no_docs", lang)))
        for _i, d in docs:
            label = pk.DOC_LABEL[d.doc_type][lang]
            body.append(("bold", f"{label}{' - ' + d.filename if d.filename else ''}"))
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
            else:
                body.append(("p", pk.safe_summary(d, pr, lang)))
            if kept:
                body.append(("small", _tx("bn_fields_read", lang)))
                for k, v in kept.items():
                    body.append(("bullet", f"{_label(k)}: {v}"))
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
        ("box", _tx("not_official", lang)),
        ("small", _tx("bn_intro", lang)),
        ("p", f"{pk.S['made_on'][lang]}: {pk._fmt_date(today, lang)}"),
    ]
    if (req.name or "").strip():
        head.append(("p", f"{pk.S['prepared_for'][lang]}: {req.name.strip()}"))  # type: ignore[union-attr]
    head.append(("p", f"{_tx('case_number', lang)}: {BLANK}"))
    head.append(("small", _tx("bn_name_hint", lang)))
    if req.redact:
        head.append(("bold", _tx("bn_redacted", lang)))
    head.append(("h3", _tx("bn_included", lang)))
    head += [("bullet", x) for x in included] or [("note", "-")]
    head.append(("h3", _tx("bn_left_out", lang)))
    head += [("bullet", x) for x in left_out] or [("note", _tx("bn_nothing_left", lang))]
    head.append(("page", ""))

    fname = (
        "coveragekeeper-proof-bundle-es.pdf"
        if lang == Lang.es
        else ("coveragekeeper-proof-bundle.pdf")
    )
    return Draft(
        blocks=head + body, filename=fname, suggested=True, included=included, left_out=left_out
    )


# ---------- rendering ----------


def render_blocks(blocks: list[Block], lang: Lang, title: str) -> tuple[bytes, int]:
    """Render blocks with the packet's PDF class. Returns (bytes, page count)."""
    pdf = pk._PDF(lang)
    pdf.set_title(pk._t(title))
    pdf.set_author("CoverageKeeper")
    pdf.add_page()
    first = True
    for kind, text in blocks:
        if kind == "page":
            if not first:
                pdf.add_page()
            continue
        first = False
        if kind == "title":
            pdf.h1(text)
        elif kind == "h2":
            pdf.h2(text)
        elif kind == "h3":
            pdf.ln(1.5)
            pdf.para(text, size=11, style="B", h=5.5)
        elif kind == "p":
            pdf.para(text, size=10.5, h=5.2)
        elif kind == "bold":
            pdf.para(text, size=10.5, style="B", h=5.2)
        elif kind == "small":
            pdf.para(text, size=9, h=4.4)
        elif kind == "note":
            pdf.para(text, size=10, style="I", h=5)
        elif kind == "bullet":
            pdf.bullet(text, size=10)
        elif kind in ("check", "check_done"):
            pdf.bullet(text, mark="[x]" if kind == "check_done" else "[ ]", size=10)
        elif kind == "box":
            pdf.set_fill_color(243, 244, 246)
            pdf.set_font("Helvetica", "B", 10.5)
            pdf.multi_cell(0, 6, pk._t(text), fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
            pdf.ln(1.5)
        elif kind == "rule":
            pdf.ln(1)
            pdf.set_draw_color(150, 150, 150)
            pdf.line(pdf.l_margin, pdf.get_y(), pdf.w - pdf.r_margin, pdf.get_y())
            pdf.ln(3)
        elif kind == "gap":
            pdf.ln(2.5)
    pages = pdf.page_no()
    return bytes(pdf.output()), pages


def _render(d: Draft, lang: Lang, title: str) -> tuple[bytes, int]:
    return render_blocks(d.blocks, lang, title)


def _pdf_response(content: bytes, filename: str) -> Response:
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _preview(d: Draft, lang: Lang, title: str) -> DraftPreview:
    content, pages = _render(d, lang, title)
    return DraftPreview(
        filename=d.filename,
        size_bytes=len(content),
        pages=pages,
        suggested=d.suggested,
        deadline=d.deadline,
        blocks=[b for b in d.blocks if b[0] != "page"],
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
    return _pdf_response(_render(d, req.lang, T["cl_title"][req.lang])[0], d.filename)


def clinician_preview(req: Ring2Request) -> DraftPreview:
    return _preview(build_clinician(req), req.lang, T["cl_title"][req.lang])


def bundle_pdf(req: BundleRequest) -> Response:
    d = build_bundle(req)
    return _pdf_response(_render(d, req.lang, T["bn_title"][req.lang])[0], d.filename)


def bundle_preview(req: BundleRequest) -> DraftPreview:
    return _preview(build_bundle(req), req.lang, T["bn_title"][req.lang])
