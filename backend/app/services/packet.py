"""POST /api/packet: the proof packet PDF (fpdf2). Template-based, EN and ES, works offline.

No model calls here: every sentence comes from the templates below or from the rules engine's
results, so the packet is the same with or without DEMO_MODE. The one piece of model prose that
can reach the packet, each uploaded document's summary, goes through the provenance guard first.

Look and layout live in app/services/pdf_style.py (fonts, colors, header and footer, tables,
checkboxes). This file decides what goes in the packet and in what order.
"""

from datetime import date
from typing import Any

from fastapi.responses import Response

from app.ai import guard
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
from app.services import pdf_style as ps

# ---------- verified contacts (checked Dec 10, 2026) ----------
# DHS HelpLine and COMPASS benefits line: https://www.pa.gov/agencies/dhs/contact
# Statewide Customer Service Center (report changes, send documents):
#   https://www.pa.gov/agencies/dhs/contact/helpful-phone-numbers.html
# County Assistance Office directory: https://www.pa.gov/agencies/dhs/contact/cao-information.html
# PHLP Helpline: https://www.phlp.org/en/contact
DHS_HELPLINE = "1-800-692-7462"
DHS_HELPLINE_TDD = "1-800-451-5886"
SCSC_PHONE = "1-877-395-8930"
SCSC_PHILLY = "215-560-7226"
PHLP_HELPLINE = "1-800-274-3258"
COMPASS_URL = "www.compass.state.pa.us"
CAO_URL = "www.pa.gov/agencies/dhs/contact/cao-information.html"
DHS_CONTACT_URL = "www.pa.gov/agencies/dhs/contact"
PHLP_URL = "www.phlp.org"


def _t(text: Any) -> str:
    """Text for the PDF. The embedded font covers Spanish and typographic characters."""
    return str(text)


# ---------- strings ----------

S: dict[str, dict[Lang, str]] = {
    "title": {Lang.en: "Proof packet", Lang.es: "Paquete de pruebas"},
    "subtitle": {
        Lang.en: "Medicaid and SNAP work requirement check",
        Lang.es: "Revisión de los requisitos de trabajo de Medicaid y SNAP",
    },
    "prepared_for": {Lang.en: "Prepared for", Lang.es: "Preparado para"},
    "county": {Lang.en: "County", Lang.es: "Condado"},
    "made_on": {Lang.en: "Made on", Lang.es: "Fecha"},
    "summary_unverified": {
        Lang.en: "Automatic summary left out: it had a number or date we could not match to the "
        "document. Check the document itself.",
        Lang.es: "Se omitió el resumen automático: tenía un número o una fecha que no pudimos "
        "comprobar en el documento. Revise el documento.",
    },
    "summary": {Lang.en: "Summary", Lang.es: "Resumen"},
    "summary_intro": {
        Lang.en: "This is what the rules check found, based on the facts and documents you gave "
        "us. Your County Assistance Office makes the final decision.",
        Lang.es: "Esto es lo que encontró la revisión de reglas, según los datos y documentos "
        "que usted nos dio. Su Oficina de Asistencia del Condado toma la decisión final.",
    },
    "deadline": {Lang.en: "Deadline", Lang.es: "Fecha límite"},
    "no_results": {
        Lang.en: "No rules check results yet. Run the check, then make the packet again.",
        Lang.es: "Todavía no hay resultados. Haga la revisión y vuelva a crear el paquete.",
    },
    "reasons": {Lang.en: "Why this result", Lang.es: "Por qué este resultado"},
    "reasons_note_es": {
        Lang.en: "",
        Lang.es: "Las explicaciones de cada regla vienen del motor de reglas y pueden estar en "
        "inglés. Pida ayuda en su idioma a la Oficina de Asistencia del Condado.",
    },
    "met": {Lang.en: "Met", Lang.es: "Cumple"},
    "not_met": {Lang.en: "Not met", Lang.es: "No cumple"},
    "unknown": {Lang.en: "Need info", Lang.es: "Falta info"},
    "source": {Lang.en: "Source", Lang.es: "Fuente"},
    "proof": {Lang.en: "Proof", Lang.es: "Prueba"},
    "checklist": {Lang.en: "What to send", Lang.es: "Qué enviar"},
    "checklist_intro": {
        Lang.en: "Send copies of these. In 2027, DHS asks for proof of paid work (like pay stubs) "
        "and takes your answers for most other items. Keep proof of the rest, because documents "
        "are required for everything starting in 2028.",
        Lang.es: "Envíe copias de estos documentos. En 2027, el DHS pide prueba del trabajo pagado "
        "(como talones de pago) y acepta sus respuestas para casi todo lo demás. Guarde prueba "
        "de lo demás, porque desde 2028 se piden documentos para todo.",
    },
    "other_proof": {
        Lang.en: "Other proof that may help, if it applies to you",
        Lang.es: "Otras pruebas que pueden ayudar, si le corresponden",
    },
    "have_it": {Lang.en: "Uploaded", Lang.es: "Ya subido"},
    "need_it": {Lang.en: "Still needed", Lang.es: "Todavía falta"},
    "uploaded": {Lang.en: "Documents included", Lang.es: "Documentos incluidos"},
    "nothing_needed": {
        Lang.en: "The rules check did not list any documents. Keep your notice and recent pay "
        "stubs in case the county asks.",
        Lang.es: "La revisión no pidió documentos. Guarde su aviso y sus talones de pago "
        "recientes por si el condado los pide.",
    },
    "dates": {Lang.en: "Key dates", Lang.es: "Fechas importantes"},
    "notice_date": {Lang.en: "Date on your DHS notice", Lang.es: "Fecha de su aviso del DHS"},
    "renewal_date": {Lang.en: "Your renewal date", Lang.es: "Su fecha de renovación"},
    "deadline_for": {Lang.en: "Deadline for", Lang.es: "Fecha límite para"},
    "send_by": {
        Lang.en: "Send your proof by {d}. Earlier is better: it can take the county a few weeks "
        "to process it.",
        Lang.es: "Envíe sus pruebas antes del {d}. Mejor antes: el condado puede tardar unas "
        "semanas en procesarlas.",
    },
    "no_dates": {
        Lang.en: 'We don\'t know your deadline. Look for a "respond by" date on your DHS notice, '
        "or call the DHS HelpLine.",
        Lang.es: "No sabemos su fecha límite. Busque la fecha de respuesta en su aviso del DHS o "
        "llame a la línea de ayuda del DHS.",
    },
    "appeal": {
        Lang.en: "What to do: reapply or request a fair hearing",
        Lang.es: "Qué hacer: volver a solicitar o pedir una audiencia imparcial",
    },
    "appeal_why_denied": {
        Lang.en: "Your SNAP notice says your SNAP was denied. The rules check found that you "
        "meet a college student exemption ({rules}). If you were denied for being a student, "
        "the denial may be wrong.",
        Lang.es: "Su aviso de SNAP dice que le negaron SNAP. La revisión de reglas encontró que "
        "usted cumple una exención para estudiantes universitarios ({rules}). Si le negaron "
        "SNAP por ser estudiante, la decisión puede estar equivocada.",
    },
    "appeal_why_risk": {
        Lang.en: "The rules check found that you meet a college student exemption ({rules}). "
        "If DHS denies or stops your SNAP because you are a student, you can ask again or "
        "appeal.",
        Lang.es: "La revisión de reglas encontró que usted cumple una exención para estudiantes "
        "universitarios ({rules}). Si el DHS le niega o le quita SNAP por ser estudiante, puede "
        "volver a solicitar o apelar.",
    },
    "appeal_hearing_by": {
        Lang.en: "Ask for a fair hearing by {d}. That is 90 days from the date of the action on "
        "your notice ({n}). Use the appeal form that came with your notice, or call or write "
        'your County Assistance Office and say "I want a fair hearing."',
        Lang.es: "Pida una audiencia imparcial antes del {d}. Son 90 días desde la fecha de la "
        "decisión en su aviso ({n}). Use el formulario de apelación que vino con su aviso, o "
        'llame o escriba a su Oficina de Asistencia del Condado y diga "Quiero una audiencia '
        'imparcial."',
    },
    "appeal_hearing_generic": {
        Lang.en: "You have 90 days from the date of the action on a SNAP notice to ask for a "
        "fair hearing. Use the appeal form that comes with the notice, or call or write your "
        "County Assistance Office.",
        Lang.es: "Tiene 90 días desde la fecha de la decisión en un aviso de SNAP para pedir una "
        "audiencia imparcial. Use el formulario de apelación que viene con el aviso, o llame o "
        "escriba a su Oficina de Asistencia del Condado.",
    },
    "appeal_reapply": {
        Lang.en: "Or apply again on COMPASS ({url}). Send the proof of your exemption with the "
        "new application (see the checklist).",
        Lang.es: "O vuelva a solicitar en COMPASS ({url}). Envíe la prueba de su exención con la "
        "nueva solicitud (vea la lista).",
    },
    "appeal_proof": {
        Lang.en: "Either way, bring proof: {proof}.",
        Lang.es: "En los dos casos, lleve pruebas: {proof}.",
    },
    "appeal_sources": {
        Lang.en: "Sources: 55 Pa. Code 275.3(b)(4) and 7 CFR 273.15(g) for the 90 days to ask for "
        "a SNAP fair hearing. 7 CFR 273.5(b) and PA DHS, SNAP for college students, for the "
        "student exemptions.",
        Lang.es: "Fuentes: 55 Pa. Code 275.3(b)(4) y 7 CFR 273.15(g) para los 90 días para pedir "
        "una audiencia de SNAP. 7 CFR 273.5(b) y PA DHS, SNAP para estudiantes universitarios, "
        "para las exenciones para estudiantes.",
    },
    "next": {Lang.en: "How to send this", Lang.es: "Cómo enviar esto"},
    "next_compass": {
        Lang.en: "Online: upload your documents on COMPASS ({url}) or the myCOMPASS PA app.",
        Lang.es: "En línea: suba sus documentos en COMPASS ({url}) o en la app myCOMPASS PA.",
    },
    "next_cao": {
        Lang.en: "In person or by mail: take or send copies to your County Assistance Office. "
        "Find yours at {url}.",
        Lang.es: "En persona o por correo: lleve o envíe copias a su Oficina de Asistencia del "
        "Condado. Encuentre la suya en {url}.",
    },
    "next_scsc": {
        Lang.en: "By phone: Statewide Customer Service Center {phone} (Philadelphia: {philly}), "
        "to report changes or ask how to send documents.",
        Lang.es: "Por teléfono: Centro Estatal de Servicio al Cliente {phone} (Filadelfia: "
        "{philly}), para reportar cambios o preguntar cómo enviar documentos.",
    },
    "next_helpline": {
        Lang.en: "Questions about your benefits: DHS HelpLine {phone} (TDD {tdd}).",
        Lang.es: "Preguntas sobre sus beneficios: línea de ayuda del DHS {phone} (TDD {tdd}).",
    },
    "next_legal": {
        Lang.en: "Free legal help with Medicaid: Pennsylvania Health Law Project (PHLP) Helpline "
        "{phone} ({url}). Call them if your coverage is cut off or you get a notice you think "
        "is wrong.",
        Lang.es: "Ayuda legal gratis con Medicaid: línea de ayuda del Pennsylvania Health Law "
        "Project (PHLP) {phone} ({url}). Llámelos si le quitan la cobertura o recibe un aviso que "
        "cree que está mal. Tienen intérpretes gratis.",
    },
    "next_keep": {
        Lang.en: "Send copies, not originals. Write your name and case number on every page. Keep a "
        "copy of everything and write down the date you sent it.",
        Lang.es: "Envíe copias, no originales. Escriba su nombre y su número de caso en cada página. "
        "Guarde una copia de todo y anote la fecha en que lo envió.",
    },
    "contacts_sources": {
        Lang.en: "Phone numbers checked Dec 2026 at {a} and {b}.",
        Lang.es: "Teléfonos verificados en dic. 2026 en {a} y {b}.",
    },
    "letter": {
        Lang.en: "Letter for your clinician to sign",
        Lang.es: "Carta para que la firme su médico",
    },
    "letter_howto": {
        Lang.en: "Give this page to the doctor, nurse practitioner or other clinician who knows "
        "the situation. Ask them to fill in the blanks, sign it, and give it back to you. Then "
        "send it with your other proof.",
        Lang.es: "Dé esta página al médico, enfermera practicante u otro profesional de salud que "
        "conozca la situación. Pídale que llene los espacios, la firme y se la devuelva. Luego "
        "envíela con sus otras pruebas.",
    },
    "disclaimer_h": {Lang.en: "Important", Lang.es: "Importante"},
    "disclaimer": {
        Lang.en: "CoverageKeeper is a student prototype, not legal advice and not a decision by "
        "the Pennsylvania Department of Human Services. Rules can change. This packet is what "
        "the rules check found. Only your County "
        "Assistance Office can decide if you meet the work requirements or qualify for an "
        "exemption. If you get a notice that your coverage will end, call the PHLP Helpline "
        f"({PHLP_HELPLINE}) or your local legal aid office right away.",
        Lang.es: "CoverageKeeper es un prototipo de estudiantes. No es asesoría legal ni una "
        "decisión del Departamento de Servicios Humanos de Pennsylvania. Las reglas pueden "
        "cambiar. Solo su Oficina de Asistencia del Condado puede decidir si usted cumple los "
        "requisitos de trabajo o si tiene una exención. Si recibe un aviso de que su cobertura "
        f"terminará, llame enseguida a la línea de ayuda de PHLP ({PHLP_HELPLINE}) o a su "
        "oficina local de ayuda legal.",
    },
    "footer": {
        Lang.en: "CoverageKeeper (student prototype). Not legal advice. Page {p}",
        Lang.es: "CoverageKeeper (prototipo de estudiantes). No es asesoría legal. Página {p}",
    },
}

S.update(
    {
        "prepared_by_note": {
            Lang.en: "Made from the facts and documents the person gave.",
            Lang.es: "Hecho con los datos y documentos que la persona dio.",
        },
        "case_number": {Lang.en: "Case number", Lang.es: "Número de caso"},
        "send_by_label": {Lang.en: "Send proof by", Lang.es: "Envíe las pruebas antes del"},
        "what_to_send": {Lang.en: "What to send", Lang.es: "Qué enviar"},
        "col_rule": {Lang.en: "Rule", Lang.es: "Regla"},
        "col_result": {Lang.en: "Result", Lang.es: "Resultado"},
        "col_why": {Lang.en: "Why, and where it comes from", Lang.es: "Por qué y de dónde viene"},
        "col_date": {Lang.en: "Date", Lang.es: "Fecha"},
        "col_what": {Lang.en: "What it is", Lang.es: "Qué es"},
        "other_rules": {
            Lang.en: "{n} other rules we checked are not listed. They do not apply, or we need more "
            "answers to tell.",
            Lang.es: "Otras {n} reglas que revisamos no están en la lista. No se aplican o "
            "necesitamos más respuestas para saberlo.",
        },
        "fields_read": {
            Lang.en: "What we read from this document",
            Lang.es: "Lo que leímos de este documento",
        },
        "phone_help": {
            Lang.en: "Questions about your benefits: DHS HelpLine {phone} (TDD {tdd}).",
            Lang.es: "Preguntas sobre sus beneficios: línea de ayuda del DHS {phone} (TDD {tdd}).",
        },
        "yes": {Lang.en: "Yes", Lang.es: "Sí"},
        "no": {Lang.en: "No", Lang.es: "No"},
    }
)

PROGRAM_NAME = {
    Program.medicaid: {
        Lang.en: "Medicaid (Medical Assistance)",
        Lang.es: "Medicaid (Asistencia Médica)",
    },
    Program.snap: {Lang.en: "SNAP (food assistance)", Lang.es: "SNAP (ayuda para comida)"},
}

STATUS_LABEL = {
    Status.exempt: {
        Lang.en: "Exempt from the work requirement",
        Lang.es: "Exento del requisito de trabajo",
    },
    Status.compliant: {
        Lang.en: "Meets the work requirement",
        Lang.es: "Cumple el requisito de trabajo",
    },
    Status.at_risk: {
        Lang.en: "At risk of losing benefits",
        Lang.es: "En riesgo de perder beneficios",
    },
    Status.needs_info: {Lang.en: "Need more information", Lang.es: "Falta información"},
}

STATUS_COLOR = {
    Status.exempt: ps.GOOD,
    Status.compliant: ps.GOOD,
    Status.at_risk: ps.BAD,
    Status.needs_info: ps.ACCENT,
}

STATUS_ADVICE = {
    Status.exempt: {
        Lang.en: "You still need to send proof of the exemption. See the checklist.",
        Lang.es: "Todavía tiene que enviar pruebas de la exención. Vea la lista.",
    },
    Status.compliant: {
        Lang.en: "Send proof of your hours, pay or school. See the checklist.",
        Lang.es: "Envíe pruebas de sus horas, pago o estudios. Vea la lista.",
    },
    Status.at_risk: {
        Lang.en: "Act now: look at the rules below, and call for help if anything is wrong.",
        Lang.es: "Actúe ahora: revise las reglas abajo y llame para pedir ayuda si algo está mal.",
    },
    Status.needs_info: {
        Lang.en: "Answer the missing questions in CoverageKeeper, then make a new packet.",
        Lang.es: "Conteste las preguntas que faltan en CoverageKeeper y cree un nuevo paquete.",
    },
}

DOC_LABEL = {
    DocType.dhs_notice: {Lang.en: "DHS notice", Lang.es: "Aviso del DHS"},
    DocType.paystub: {Lang.en: "Pay stub", Lang.es: "Talón de pago"},
    DocType.school_enrollment: {
        Lang.en: "School enrollment letter",
        Lang.es: "Carta de inscripción escolar",
    },
    DocType.medical_note: {Lang.en: "Clinician's note", Lang.es: "Nota médica"},
    DocType.financial_aid_offer: {
        Lang.en: "Financial aid offer",
        Lang.es: "Oferta de ayuda financiera",
    },
    DocType.snap_notice: {Lang.en: "SNAP notice", Lang.es: "Aviso de SNAP"},
    DocType.other: {Lang.en: "Other document", Lang.es: "Otro documento"},
}

# Which uploaded doc type satisfies an evidence line (matched on keywords in the engine's text).
_EVIDENCE_KEYWORDS: list[tuple[tuple[str, ...], DocType]] = [
    (("financial aid", "work-study", "aid offer"), DocType.financial_aid_offer),
    (("pay stub", "paystub", "pay statement", "earnings", "income", "wage"), DocType.paystub),
    (("enroll", "school", "registrar", "student", "transcript"), DocType.school_enrollment),
    (
        ("doctor", "clinician", "physician", "medical", "provider", "health care", "statement"),
        DocType.medical_note,
    ),
    (("notice", "dhs letter"), DocType.dhs_notice),
]


def _fmt_date(d: date | None, lang: Lang) -> str:
    return ps.fmt_date(d, lang)


def _evidence_doc_type(text: str) -> DocType | None:
    t = text.lower()
    for words, dt in _EVIDENCE_KEYWORDS:
        if any(w in t for w in words):
            return dt
    return None


def _evidence_lists(
    results: list[ProgramResult],
) -> tuple[list[str], list[str]]:
    """(evidence for rules the person meets, evidence for rules still undecided), deduplicated.

    Rules that are not met are left out, so a person who is exempt as a caregiver is not told to
    find a VA letter, a tribal card or release papers.
    """
    met: list[str] = []
    undecided: list[str] = []
    seen: set[str] = set()
    for want, out in ((True, met), (None, undecided)):
        for r in results:
            for h in r.hits:
                if h.met is not want:
                    continue
                for ev in h.evidence_needed:
                    key = ev.strip().lower()
                    if not key or key in seen:
                        continue
                    seen.add(key)
                    out.append(ev.strip())
    return met, undecided


def build_checklist(
    results: list[ProgramResult], documents: list[ExtractedDocument]
) -> list[tuple[str, bool]]:
    """(item, already_uploaded) for what to send: proof for the rules the person meets.

    When no rule is met yet, the proof for the undecided rules is listed instead, so the
    person still has something to gather. Rules that are not met never add items.
    """
    have = {d.doc_type for d in documents}
    met, undecided = _evidence_lists(results)
    chosen = met or undecided[:6]
    return [(ev, _evidence_doc_type(ev) in have) for ev in chosen]


def other_proof(results: list[ProgramResult], documents: list[ExtractedDocument]) -> list[str]:
    """Up to three more items that might help, from rules that are still undecided."""
    met, undecided = _evidence_lists(results)
    if not met:
        return []
    return undecided[:3]


def appeal_advice(facts: Facts, results: list[ProgramResult]) -> list[RuleHit] | None:
    """Student exemptions met, when SNAP was denied or is at risk but the student rule is met.

    Reads only the rules engine's results (plus the denial flag from the SNAP notice). Returns
    None when the reapply / fair-hearing section should not be shown.
    """
    snap = next((r for r in results if r.program == Program.snap), None)
    if snap is None:
        return None
    if not (facts.snap_denied is True or snap.status == Status.at_risk):
        return None
    by_id = {h.rule_id: h for h in snap.hits}
    elig, meal = by_id.get("SNAP-STUDENT-ELIG"), by_id.get("SNAP-STUDENT-MEALPLAN")
    if elig is None or elig.met is not True or (meal is not None and meal.met is False):
        return None
    met = [h for h in snap.hits if h.rule_id.startswith("SNAP-STU-") and h.met is True]
    return met or None


def appeal_relevant(
    facts: Facts, results: list[ProgramResult], documents: list[ExtractedDocument]
) -> bool:
    """A fair hearing request only makes sense after a denial or other adverse action."""
    if facts.snap_denied or facts.snap_denial_date:
        return True
    words = ("denial", "denied", "terminat", "closure", "discontinu", "reduc")
    return any(
        d.doc_type in (DocType.snap_notice, DocType.dhs_notice)
        and any(w in str(d.fields.get("notice_type") or "").lower() for w in words)
        for d in documents
    )


def needs_clinician_letter(facts: Facts, results: list[ProgramResult]) -> str | None:
    """'caregiver' or 'frail' when a signed clinician statement would help, else None."""
    for r in results:
        for h in r.hits:
            rid = h.rule_id.upper()
            if h.met is not False and "CAREGIV" in rid:
                return "caregiver"
            if h.met is not False and ("FRAIL" in rid or "DISAB" in rid or "MEDICAL" in rid):
                return "frail"
    if facts.caregiver_of_disabled_person:
        return "caregiver"
    if facts.medically_frail or facts.has_disability:
        return "frail"
    return None


# ---------- what we read from documents ----------

# Fields the rules can use, per document type. The packet and the privacy option of the bundle
# show only these. Every other extracted field (dates of birth, account numbers, addresses,
# diagnoses, ...) stays out of the PDF.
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


def field_label(key: str) -> str:
    text = key.replace("_", " ")
    return text[:1].upper() + text[1:]


def field_value(value: Any, lang: Lang, key: str = "") -> str:
    """A value as a person would write it: dates spelled out, trailing zeros trimmed."""
    if isinstance(value, bool):
        return S["yes"][lang] if value else S["no"][lang]
    money = any(w in key for w in ("pay", "income", "award")) and "year" not in key
    if isinstance(value, (int, float)) and money:
        return "$" + f"{value:,.2f}".replace(".00", "")
    if isinstance(value, float):
        return f"{value:,.2f}".rstrip("0").rstrip(".") if value % 1 else f"{value:,.0f}"
    if isinstance(value, str) and len(value) == 10 and value[4] == "-" and value[7] == "-":
        try:
            return _fmt_date(date.fromisoformat(value), lang)
        except ValueError:
            return value
    if isinstance(value, str) and "_" in value and " " not in value:
        return value.replace("_", " ")
    return "-" if value is None else str(value)


def split_fields(doc: ExtractedDocument, redact: bool) -> tuple[dict[str, Any], list[str]]:
    """(kept fields, names left out). Without redaction nothing is left out."""
    if not redact:
        return dict(doc.fields), []
    keep = KEEP_FIELDS.get(doc.doc_type, frozenset())
    kept = {k: v for k, v in doc.fields.items() if k in keep}
    return kept, [k for k in doc.fields if k not in keep]


def doc_card_args(
    doc: ExtractedDocument, description: str, fields: dict[str, Any], lang: Lang
) -> tuple[str, str, str, str, list[tuple[str, str]]]:
    rows = [
        (field_label(k), field_value(v, lang, k)) for k, v in fields.items() if v not in (None, "")
    ]
    return (
        DOC_LABEL[doc.doc_type][lang],
        doc.filename or "",
        description,
        S["fields_read"][lang],
        rows,
    )


def doc_card(
    pdf: ps.StyledPDF,
    doc: ExtractedDocument,
    description: str,
    fields: dict[str, Any],
    lang: Lang,
) -> None:
    pdf.card(*doc_card_args(doc, description, fields, lang))


def how_to_send(lang: Lang) -> list[str]:
    """The ways to send proof, from the contacts verified in this file."""
    return [
        S["next_compass"][lang].format(url=COMPASS_URL),
        S["next_cao"][lang].format(url=CAO_URL),
        S["next_scsc"][lang].format(phone=SCSC_PHONE, philly=SCSC_PHILLY),
        S["next_keep"][lang],
    ]


def help_lines(lang: Lang, medicaid: bool = True) -> list[str]:
    out = [S["next_helpline"][lang].format(phone=DHS_HELPLINE, tdd=DHS_HELPLINE_TDD)]
    if medicaid:
        out.append(S["next_legal"][lang].format(phone=PHLP_HELPLINE, url=PHLP_URL))
    return out


def status_chip(h: RuleHit, lang: Lang) -> tuple[str, str, tuple[int, int, int]]:
    if h.met is True:
        return S["met"][lang], "B", ps.GOOD
    if h.met is False:
        return S["not_met"][lang], "B", ps.BAD
    return S["unknown"][lang], "B", ps.ACCENT


RULE_WIDTHS = [0.30, 0.11, 0.59]


def rule_rows(hits: list[RuleHit], lang: Lang) -> list[list[Any]]:
    return [
        [
            (f"{h.title} ({h.rule_id})", "B", "ink"),
            status_chip(h, lang),
            f"{h.explanation}\n{S['source'][lang]}: {h.citation_url}",
        ]
        for h in hits
    ]


def rule_header(lang: Lang) -> list[str]:
    return [S["col_rule"][lang], S["col_result"][lang], S["col_why"][lang]]


def rule_table(pdf: ps.StyledPDF, hits: list[RuleHit], lang: Lang) -> None:
    """Rules that applied, each with its source as a readable line."""
    pdf.table(rule_rows(hits, lang), RULE_WIDTHS, header=rule_header(lang), size=ps.SIZE_SMALL)


def applied_hits(r: ProgramResult) -> list[RuleHit]:
    return [h for h in r.hits if h.met is True]


def safe_summary(doc: ExtractedDocument, req: PacketRequest, lang: Lang) -> str:
    """The document's model-written summary, if every quantity in it traces to a source."""
    allowed = guard.build_allowed(req.facts, documents=req.documents, results=req.results)
    result = guard.check(doc.summary, allowed)
    if result.ok:
        return doc.summary
    guard.log_rejection("packet.document_summary", result.rejected, filename=doc.filename)
    return S["summary_unverified"][lang]


def _hit_line(h: RuleHit, lang: Lang) -> str:
    return status_chip(h, lang)[0]


def summary_panel(pdf: ps.StyledPDF, results: list[ProgramResult], lang: Lang) -> None:
    """The box at the top: the result in plain words and the date that matters."""
    items: list[tuple[str, float, str, Any, float]] = []
    if not results:
        items.append((S["no_results"][lang], ps.SIZE_BODY, "I", "ink", 0))
    for n, r in enumerate(results):
        items.append((PROGRAM_NAME[r.program][lang], ps.SIZE_SMALL, "B", "muted", 0.6))
        items.append((STATUS_LABEL[r.status][lang], 15, "B", STATUS_COLOR[r.status], 1.2))
        items.append((STATUS_ADVICE[r.status][lang], ps.SIZE_BODY, "", "ink", 1.4))
        if r.deadline:
            items.append(
                (
                    f"{S['send_by_label'][lang]}: {_fmt_date(r.deadline, lang)}",
                    12,
                    "B",
                    "accent",
                    3.5,
                )
            )
        elif n < len(results) - 1:
            items[-1] = (*items[-1][:4], 3.5)
    pdf.panel(items, fill=ps.TEAL_TINT)


# ---------- the clinician's statement (a letter to the county) ----------

Line = tuple[str, str]  # (kind, text) with kind in from, date, to, re, body, close, sign


def clinician_statement(kind: str, name: str, facts: Facts, lang: Lang, today: date) -> list[Line]:
    blank = "______________________"
    county = facts.county or "________"
    out: list[Line] = []
    if lang == Lang.es:
        out += [
            ("from", f"Profesional de salud (nombre y título): {blank}"),
            ("from", f"Clínica o práctica: {blank}"),
            ("from", "Teléfono: ____________   Licencia o NPI: ____________"),
            ("date", f"Fecha: {_fmt_date(today, lang)}"),
            (
                "to",
                (
                    f"A: Oficina de Asistencia del Condado de {county}, Departamento de Servicios "
                    "Humanos de Pennsylvania"
                ),
            ),
            ("re", f"Asunto: Declaración del profesional de salud para {name}"),
        ]
        if kind == "caregiver":
            out += [
                (
                    "body",
                    f"Yo atiendo a {blank} (nombre del paciente), fecha de nacimiento {blank}.",
                ),
                (
                    "body",
                    (
                        "Este paciente tiene la siguiente condición médica o discapacidad: "
                        f"{blank}{blank}."
                    ),
                ),
                (
                    "body",
                    (
                        "Por esta condición, el paciente necesita cuidado o supervisión regular de "
                        f"otra persona. {name} es la persona que le da este cuidado. Se espera que "
                        f'esta necesidad dure hasta {blank} (o: "de forma permanente").'
                    ),
                ),
            ]
        else:
            out += [
                ("body", f"Yo atiendo a {name}, fecha de nacimiento {blank}."),
                (
                    "body",
                    (
                        f"{name} tiene la siguiente condición física, mental o de salud: "
                        f"{blank}{blank}."
                    ),
                ),
                (
                    "body",
                    (
                        "Esta condición limita de forma importante su capacidad para trabajar o hacer "
                        f'actividades diarias. Se espera que dure hasta {blank} (o: "de forma '
                        'permanente").'
                    ),
                ),
            ]
        out += [
            (
                "body",
                "Certifico que esta información es verdadera según mi conocimiento profesional.",
            ),
            ("close", "Atentamente,"),
            ("sign", f"Firma: {blank}        Fecha: ____________"),
            ("sign", f"Nombre en letra de molde y título: {blank}"),
        ]
    else:
        out += [
            ("from", f"Clinician name and title: {blank}"),
            ("from", f"Clinic or practice: {blank}"),
            ("from", "Phone: ____________   License or NPI number: ____________"),
            ("date", f"Date: {_fmt_date(today, lang)}"),
            (
                "to",
                f"To: {county} County Assistance Office, Pennsylvania Department of Human Services",
            ),
            ("re", f"Re: Clinician statement for {name}"),
        ]
        if kind == "caregiver":
            out += [
                ("body", f"I treat {blank} (patient name), date of birth {blank}."),
                (
                    "body",
                    (
                        "This patient has the following medical condition or disability: "
                        f"{blank}{blank}."
                    ),
                ),
                (
                    "body",
                    (
                        "Because of this condition, the patient needs regular care or supervision "
                        f"from another person. {name} is the person who provides this care. I expect "
                        f'this need to last until {blank} (or: "permanently").'
                    ),
                ),
            ]
        else:
            out += [
                ("body", f"I treat {name}, date of birth {blank}."),
                (
                    "body",
                    (
                        f"{name} has the following physical, mental or behavioral health condition: "
                        f"{blank}{blank}."
                    ),
                ),
                (
                    "body",
                    (
                        "This condition seriously limits their ability to work or do daily "
                        f'activities. I expect it to last until {blank} (or: "permanently").'
                    ),
                ),
            ]
        out += [
            (
                "body",
                "I certify that this information is true to the best of my professional knowledge.",
            ),
            ("close", "Sincerely,"),
            ("sign", f"Signature: {blank}        Date: ____________"),
            ("sign", f"Printed name and title: {blank}"),
        ]
    return out


# ---------- PDF ----------


S.update(
    {
        "told_us": {Lang.en: "What you told us", Lang.es: "Lo que usted nos dijo"},
        "told_none": {
            Lang.en: "No answers yet. Answer the questions in CoverageKeeper and make a new packet "
            "so this page shows your situation.",
            Lang.es: "Todavía no hay respuestas. Conteste las preguntas en CoverageKeeper y cree "
            "un nuevo paquete para que esta página muestre su situación.",
        },
        "say_h": {Lang.en: "What to say to DHS", Lang.es: "Qué decirle al DHS"},
        "still_need": {Lang.en: "We still need", Lang.es: "Todavía necesitamos"},
        "still_need_intro": {
            Lang.en: "Answer these in CoverageKeeper, then make a new packet:",
            Lang.es: "Conteste esto en CoverageKeeper y cree un nuevo paquete:",
        },
        "say_unknown": {
            Lang.en: "We could not confirm a rule yet, so there is nothing to tell DHS for now. "
            "If DHS asks, say that you are still gathering your information.",
            Lang.es: "Todavía no pudimos confirmar una regla, así que por ahora no hay nada que "
            "decirle al DHS. Si el DHS pregunta, diga que todavía está reuniendo su información.",
        },
        "no_docs": {
            Lang.en: "No documents were added to this packet. When you have the items in "
            '"What to send", upload them on COMPASS or bring copies to your County '
            "Assistance Office.",
            Lang.es: "No se agregó ningún documento a este paquete. Cuando tenga lo que dice "
            '"Qué enviar", súbalo en COMPASS o lleve copias a su Oficina de Asistencia del '
            "Condado.",
        },
        "no_rules": {
            Lang.en: "No rule is confirmed yet, so there are no rules to cite.",
            Lang.es: "Todavía no se confirma ninguna regla, así que no hay reglas que citar.",
        },
        "send_by_none": {
            Lang.en: 'We do not know your date yet. Look for a "respond by" date on your notice.',
            Lang.es: "Todavía no sabemos su fecha. Busque la fecha de respuesta en su aviso.",
        },
        "attachment": {Lang.en: "Attachment", Lang.es: "Anexo"},
        "ap_attachment": {
            Lang.en: "Request for a fair hearing (a letter you can sign and send)",
            Lang.es: "Solicitud de audiencia imparcial (una carta que puede firmar y enviar)",
        },
        "nothing_yet": {
            Lang.en: "Keep your DHS notice and recent pay stubs in case the county asks.",
            Lang.es: "Guarde su aviso del DHS y sus talones de pago recientes por si el condado "
            "los pide.",
        },
    }
)


def questions_for(
    facts: Facts, lang: Lang, missing: list[str] | None = None, n: int = 5
) -> list[str]:
    """The unanswered questions behind a thin result, in the order the interview asks them."""
    from app.ai.interview import QUESTIONS, open_questions

    fields = open_questions(facts, priority=missing or None)
    return [QUESTIONS[f][lang] for f in fields if f in QUESTIONS][:n]


def _still_need(pdf: ps.StyledPDF, lines: list[str], lang: Lang) -> None:
    if not lines:
        return
    pdf.para(
        f"{S['still_need'][lang]}: {S['still_need_intro'][lang]}",
        style="B",
        color="accent",
        after=1,
    )
    for q in lines:
        pdf.bullet(q, size=ps.SIZE_SMALL + 0.5)


def draw_main(pdf: ps.StyledPDF, req: PacketRequest, today: date, name: str) -> None:
    """The main pages: every section always has content, or says plainly what is still missing."""
    from app.services import ring2
    from app.services.script import build_script

    lang = req.lang
    facts = req.facts
    pdf.h1(S["title"][lang])
    pdf.para(S["subtitle"][lang], size=ps.SIZE_BODY, color="muted", after=2.5)
    blank = "________________________"
    ident: list[list[Any]] = [
        [(S["prepared_for"][lang], "", "muted"), (name, "B", "ink")],
        [(S["case_number"][lang], "", "muted"), (blank, "", "ink")],
    ]
    if facts.county:
        ident.insert(1, [(S["county"][lang], "", "muted"), (facts.county, "B", "ink")])
    ident.append([(S["made_on"][lang], "", "muted"), (_fmt_date(today, lang), "", "ink")])
    pdf.table(ident, [0.28, 0.72], size=ps.SIZE_BODY, pad=1.2)

    # ---- summary ----
    pdf.h2(S["summary"][lang], follow=40)
    summary_panel(pdf, req.results, lang)
    if req.results:
        pdf.para(decision_note(req.results, lang), size=ps.SIZE_SMALL, color="muted")
    else:
        _still_need(pdf, questions_for(facts, lang), lang)

    # ---- what you told us ----
    pdf.h2(S["told_us"][lang], follow=20)
    told = ring2.stated_facts(facts, lang)
    if facts.county:
        told.insert(0, f"{S['county'][lang]}: {facts.county}.")
    if told:
        for line in told:
            pdf.bullet(line, size=ps.SIZE_BODY)
    else:
        pdf.para(S["told_none"][lang], style="I", color="muted")

    # ---- what to say to DHS ----
    pdf.h2(S["say_h"][lang], follow=30)
    scripts = build_script(req).scripts if req.results else []
    if not scripts:
        pdf.para(S["say_unknown"][lang])
    for sc in scripts:
        res = next((r for r in req.results if r.program == sc.program), None)
        if len(scripts) > 1:
            pdf.h3(PROGRAM_NAME[sc.program][lang], follow=24)
        if sc.ready and sc.lines:
            pdf.para(sc.intro, style="B", after=1)
            for ln in sc.lines:
                pdf.bullet(f"“{ln.say}”", size=ps.SIZE_BODY)
        else:
            pdf.para(sc.intro)
            if not sc.ready:
                _still_need(
                    pdf, questions_for(facts, lang, res.missing_facts if res else None), lang
                )
        if sc.attach_note:
            pdf.para(sc.attach_note, size=ps.SIZE_SMALL, color="muted", after=1)
        if sc.keep_note:
            pdf.para(sc.keep_note, size=ps.SIZE_SMALL, color="muted", after=1)
        if sc.deadline_text:
            pdf.para(sc.deadline_text, size=ps.SIZE_SMALL, style="B", after=2)

    # ---- what to send ----
    pdf.h2(S["checklist"][lang], follow=30)
    items = build_checklist(req.results, req.documents)
    deadlines = [r.deadline for r in req.results if r.deadline]
    first = min(deadlines) if deadlines else facts.renewal_date
    if not items:
        pdf.para(S["nothing_needed"][lang], style="I")
    else:
        pdf.para(S["checklist_intro"][lang], size=ps.SIZE_SMALL, color="muted", after=2.5)
        pdf.checklist(
            [
                (item, have, S["have_it"][lang] if have else S["need_it"][lang])
                for item, have in items
            ]
        )
    extra = other_proof(req.results, req.documents)
    if extra:
        pdf.para(
            f"{S['other_proof'][lang]}: " + ", ".join(extra) + ".",
            size=ps.SIZE_SMALL,
            color="muted",
        )
    if not req.documents:
        pdf.para(S["no_docs"][lang], size=ps.SIZE_SMALL, color="muted")
    if first:
        pdf.para(S["send_by"][lang].format(d=_fmt_date(first, lang)), style="B", color="accent")
    else:
        pdf.para(S["send_by_none"][lang], size=ps.SIZE_SMALL, color="muted")

    # ---- dates ----
    pdf.h2(S["dates"][lang], follow=28)
    date_rows: list[list[Any]] = []
    if facts.notice_date:
        date_rows.append([_fmt_date(facts.notice_date, lang), S["notice_date"][lang]])
    for r in req.results:
        if r.deadline:
            date_rows.append(
                [
                    (_fmt_date(r.deadline, lang), "B", "accent"),
                    f"{S['deadline_for'][lang]} {PROGRAM_NAME[r.program][lang]}",
                ]
            )
    if facts.renewal_date:
        date_rows.append([_fmt_date(facts.renewal_date, lang), S["renewal_date"][lang]])
    if date_rows:
        pdf.table(date_rows, [0.4, 0.6], header=[S["col_date"][lang], S["col_what"][lang]])
    else:
        pdf.para(S["no_dates"][lang])

    # ---- reapply or fair hearing (SNAP student exemption met, but denied / at risk) ----
    exemptions = appeal_advice(facts, req.results)
    if exemptions:
        pdf.h2(S["appeal"][lang], follow=40)
        rules = ", ".join(f"{h.title} ({h.rule_id})" for h in exemptions)
        why = "appeal_why_denied" if facts.snap_denied else "appeal_why_risk"
        pdf.para(S[why][lang].format(rules=rules))
        if facts.snap_denied and facts.snap_denial_date:
            by = fair_hearing_deadline(facts.snap_denial_date)
            pdf.bullet(
                S["appeal_hearing_by"][lang].format(
                    d=_fmt_date(by, lang), n=_fmt_date(facts.snap_denial_date, lang)
                ),
                mark="1.",
            )
        else:
            pdf.bullet(S["appeal_hearing_generic"][lang], mark="1.")
        pdf.bullet(S["appeal_reapply"][lang].format(url=COMPASS_URL), mark="2.")
        proof = ", ".join(dict.fromkeys(e for h in exemptions for e in h.evidence_needed))
        if proof:
            pdf.bullet(S["appeal_proof"][lang].format(proof=proof), mark="3.")
        pdf.para(S["appeal_sources"][lang], size=ps.SIZE_SMALL, color="muted", after=0.8)
        pdf.para(
            f"{snap_rules.PA_CODE_275_3}  |  {snap_rules.CFR_273_15}  |  {snap_rules.PA_STUDENTS}",
            size=ps.SIZE_SMALL,
            color="muted",
        )

    # ---- how to send ----
    pdf.h2(S["next"][lang], follow=40)
    for n, line in enumerate(how_to_send(lang), 1):
        pdf.bullet(line, mark=f"{n}.", size=ps.SIZE_SMALL + 0.5)
    medicaid = any(r.program == Program.medicaid for r in req.results) or not req.results
    pdf.ln(1)
    for line in help_lines(lang, medicaid):
        pdf.para(line, size=ps.SIZE_SMALL, after=1)
    pdf.para(
        S["contacts_sources"][lang].format(a=DHS_CONTACT_URL, b=PHLP_URL),
        size=ps.SIZE_SMALL,
        style="I",
        color="muted",
    )

    # ---- important ----
    pdf.ln(1)
    pdf.panel(
        [
            (S["disclaimer_h"][lang], ps.SIZE_SMALL, "B", "ink", 1),
            (S["disclaimer"][lang], ps.SIZE_SMALL, "", "ink", 0),
        ],
        bar=ps.ACCENT,
    )

    # ---- why ----
    first_hits = next((h for r in req.results if (h := applied_hits(r))), [])
    why_need = (
        pdf.table_need(rule_rows(first_hits, lang), RULE_WIDTHS, rule_header(lang))
        + (10 if len(req.results) > 1 else 0)
        if first_hits
        else 24
    )
    pdf.h2(S["reasons"][lang], follow=why_need)
    if S["reasons_note_es"][lang]:
        pdf.para(S["reasons_note_es"][lang], size=ps.SIZE_SMALL, style="I", color="muted")
    skipped = 0
    shown = 0
    for r in req.results:
        hits = applied_hits(r)
        skipped += len(r.hits) - len(hits)
        if not hits:
            continue
        shown += 1
        if len(req.results) > 1:
            pdf.h3(PROGRAM_NAME[r.program][lang], follow=30)
        rule_table(pdf, hits, lang)
    if not shown:
        pdf.para(S["no_rules"][lang])
        _still_need(
            pdf,
            questions_for(facts, lang, [m for r in req.results for m in r.missing_facts]),
            lang,
        )
    if skipped:
        pdf.para(S["other_rules"][lang].format(n=skipped), size=ps.SIZE_SMALL, color="muted")

    # ---- documents ----
    cards = [
        doc_card_args(d, safe_summary(d, req, lang), split_fields(d, True)[0], lang)
        for d in req.documents
    ]
    if cards:
        c0 = cards[0]
        pdf.h2(S["uploaded"][lang], follow=pdf.card_need(c0[1], c0[2], c0[3], c0[4]))
    for c in cards:
        pdf.card(*c)


def render_packet(req: PacketRequest, today: date | None = None) -> bytes:
    """The combined packet: main pages, then the appeal request and the clinician letter on
    their own pages when they apply (or when include_appeal / include_clinician force them)."""
    today = today or date.today()
    pdf, tail = _build_packet(req, today, tight=False)
    if tail < 0.4:  # a short last main page: try again with less space
        retry, retry_tail = _build_packet(req, today, tight=True)
        if retry_tail >= tail:
            pdf = retry
    return bytes(pdf.output())


def _build_packet(req: PacketRequest, today: date, tight: bool) -> tuple[ps.StyledPDF, float]:
    """(pdf, how full the last main page is, 0 to 1). A one page main part counts as full."""
    from app.services import ring2

    lang = req.lang
    name = (req.name or "").strip() or "________________________"
    facts = req.facts

    pdf = ps.StyledPDF(
        lang,
        S["title"][lang],
        today,
        subject=S["subtitle"][lang],
        who=(req.name or "").strip(),
        tight=tight,
    )
    pdf.add_page()
    draw_main(pdf, req, today, name)
    body = pdf.page_break_trigger - pdf.t_margin
    tail = 1.0 if pdf.page_no() == 1 else (pdf.get_y() - pdf.t_margin) / body

    # ---- fair hearing request letter (own pages) ----
    r2 = ring2.Ring2Request(facts=facts, results=req.results, documents=req.documents, lang=lang)
    appeal = ring2.build_appeal(r2, today)
    relevant = appeal_relevant(facts, req.results, req.documents) and appeal.suggested
    if req.include_appeal if req.include_appeal is not None else relevant:
        pdf.add_page()
        pdf.h2(f"{S['attachment'][lang]}: {S['ap_attachment'][lang]}", follow=20)
        ring2.draw_blocks(pdf, appeal.blocks, lang)

    # ---- clinician letter (own page) ----
    kind = needs_clinician_letter(facts, req.results)
    want = req.include_clinician if req.include_clinician is not None else kind is not None
    if want:
        pdf.add_page()
        pdf.h2(f"{S['attachment'][lang]}: {S['letter'][lang]}", follow=10)
        pdf.para(S["letter_howto"][lang], size=ps.SIZE_SMALL, style="I", color="muted", after=4)
        for k, text in clinician_statement(kind or "frail", name, facts, lang, today):
            pdf.letter_line(k, text)

    return pdf, tail


def build_packet(req: PacketRequest) -> Response:
    pdf = render_packet(req)
    fname = "coveragekeeper-packet-es.pdf" if req.lang == Lang.es else "coveragekeeper-packet.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )
