"""POST /api/packet: the proof packet PDF (fpdf2). Template-based, EN and ES, works offline.

No model calls here: every sentence comes from the templates below or from the rules engine's
results, so the packet is the same with or without DEMO_MODE. The one piece of model prose that
can reach the packet, each uploaded document's summary, goes through the provenance guard first.

Fonts: fpdf2's core Helvetica covers Latin-1, which includes every Spanish letter (á é í ó ú ñ ü
¿ ¡). `_t()` maps the few common characters outside Latin-1 (dashes, curly quotes, ≥) to ASCII so
nothing ever fails to encode.
"""

from datetime import date
from typing import Any

from fastapi.responses import Response
from fpdf import FPDF
from fpdf.enums import XPos, YPos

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

_ASCII_MAP = str.maketrans(
    {
        "—": "-",
        "–": "-",
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "•": "-",
        "…": "...",
        "≥": ">=",
        "≤": "<=",
        "→": "->",
        "✓": "x",
        " ": " ",
    }
)


def _t(text: Any) -> str:
    """Make text safe for core fonts (Latin-1). Spanish accents pass through unchanged."""
    s = str(text).translate(_ASCII_MAP)
    return s.encode("latin-1", "replace").decode("latin-1")


# ---------- strings ----------

S: dict[str, dict[Lang, str]] = {
    "title": {Lang.en: "Your CoverageKeeper Packet", Lang.es: "Su paquete de CoverageKeeper"},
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
    "summary": {Lang.en: "1. Summary", Lang.es: "1. Resumen"},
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
    "reasons": {Lang.en: "2. Rule by rule", Lang.es: "2. Regla por regla"},
    "reasons_note_es": {
        Lang.en: "",
        Lang.es: "Las explicaciones de cada regla vienen del motor de reglas y pueden estar en "
        "inglés. Pida ayuda en su idioma a la Oficina de Asistencia del Condado.",
    },
    "met": {Lang.en: "MET", Lang.es: "CUMPLE"},
    "not_met": {Lang.en: "NOT MET", Lang.es: "NO CUMPLE"},
    "unknown": {Lang.en: "NEED INFO", Lang.es: "FALTA INFO"},
    "source": {Lang.en: "Source", Lang.es: "Fuente"},
    "proof": {Lang.en: "Proof", Lang.es: "Prueba"},
    "checklist": {Lang.en: "3. Proof to send or keep", Lang.es: "3. Pruebas para enviar o guardar"},
    "checklist_intro": {
        Lang.en: "In 2027, DHS asks for proof of paid work (like pay stubs); for most other items you can answer its questions yourself. Keep the rest: documents are required for everything starting in 2028. When you send anything, send copies, not originals, with your name and case number on every page.",
        Lang.es: "En 2027, el DHS pide prueba del trabajo pagado (como talones de pago); para casi todo lo demás puede responder sus preguntas usted mismo. Guarde lo demás: desde 2028 se piden documentos para todo. Cuando envíe algo, mande copias, no originales, con su nombre y número de caso en cada página.",
    },
    "have_it": {Lang.en: "you uploaded this", Lang.es: "usted ya lo subió"},
    "need_it": {Lang.en: "still needed", Lang.es: "todavía falta"},
    "uploaded": {Lang.en: "Documents you uploaded", Lang.es: "Documentos que usted subió"},
    "nothing_needed": {
        Lang.en: "The rules check did not list any documents. Keep your notice and recent pay "
        "stubs in case the county asks.",
        Lang.es: "La revisión no pidió documentos. Guarde su aviso y sus talones de pago "
        "recientes por si el condado los pide.",
    },
    "dates": {Lang.en: "4. Key dates", Lang.es: "4. Fechas importantes"},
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
        "your County Assistance Office and say \"I want a fair hearing.\"",
        Lang.es: "Pida una audiencia imparcial antes del {d}. Son 90 días desde la fecha de la "
        "decisión en su aviso ({n}). Use el formulario de apelación que vino con su aviso, o "
        "llame o escriba a su Oficina de Asistencia del Condado y diga \"Quiero una audiencia "
        "imparcial.\"",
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
        Lang.en: "Sources: 55 Pa. Code 275.3(b)(4) and 7 CFR 273.15(g) (90 days to ask for a SNAP "
        "fair hearing); 7 CFR 273.5(b) and PA DHS, SNAP for college students (student "
        "exemptions).",
        Lang.es: "Fuentes: 55 Pa. Code 275.3(b)(4) y 7 CFR 273.15(g) (90 días para pedir una "
        "audiencia de SNAP); 7 CFR 273.5(b) y PA DHS, SNAP para estudiantes universitarios "
        "(exenciones para estudiantes).",
    },
    "next": {Lang.en: "5. What to do next", Lang.es: "5. Qué hacer ahora"},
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
        Lang.en: "Keep a copy of everything you send, and write down the date you sent it.",
        Lang.es: "Guarde una copia de todo lo que envíe y anote la fecha en que lo envió.",
    },
    "contacts_sources": {
        Lang.en: "Phone numbers checked Dec 2026 at {a} and {b}.",
        Lang.es: "Teléfonos verificados en dic. 2026 en {a} y {b}.",
    },
    "letter": {
        Lang.en: "6. Letter for your clinician to sign",
        Lang.es: "6. Carta para que la firme su médico",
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
        "the Pennsylvania Department of Human Services. Rules can change. Only your County "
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
    Status.exempt: (22, 101, 52),
    Status.compliant: (22, 101, 52),
    Status.at_risk: (153, 27, 27),
    Status.needs_info: (146, 64, 14),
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
    if d is None:
        return "-"
    if lang == Lang.es:
        meses = [
            "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
            "septiembre", "octubre", "noviembre", "diciembre",
        ]  # fmt: skip
        return f"{d.day} de {meses[d.month - 1]} de {d.year}"
    return f"{d:%B} {d.day}, {d.year}"


def _evidence_doc_type(text: str) -> DocType | None:
    t = text.lower()
    for words, dt in _EVIDENCE_KEYWORDS:
        if any(w in t for w in words):
            return dt
    return None


def build_checklist(
    results: list[ProgramResult], documents: list[ExtractedDocument]
) -> list[tuple[str, bool]]:
    """(item, already_uploaded) from evidence_needed on rules that are met or undecided."""
    have = {d.doc_type for d in documents}
    seen: set[str] = set()
    items: list[tuple[str, bool]] = []
    for r in results:
        for h in r.hits:
            if h.met is False:
                continue
            for ev in h.evidence_needed:
                key = ev.strip().lower()
                if not key or key in seen:
                    continue
                seen.add(key)
                items.append((ev.strip(), _evidence_doc_type(ev) in have))
    return items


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


def _letter_text(kind: str, name: str, facts: Facts, lang: Lang, today: date) -> list[str]:
    blank = "______________________"
    county = facts.county or "________"
    if lang == Lang.es:
        head = [
            f"Fecha: {_fmt_date(today, lang)}",
            (
                f"A: Oficina de Asistencia del Condado de {county}, Departamento de Servicios Humanos "
                "de Pennsylvania"
            ),
            f"Asunto: Declaración del profesional de salud para {name}",
            "",
        ]
        if kind == "caregiver":
            body = [
                f"Yo atiendo a {blank} (nombre del paciente), fecha de nacimiento {blank}.",
                (
                    "Este paciente tiene la siguiente condición médica o discapacidad: "
                    f"{blank}{blank}."
                ),
                (
                    "Por esta condición, el paciente necesita cuidado o supervisión regular de otra "
                    f"persona. {name} es la persona que le da este cuidado. Se espera que esta "
                    f'necesidad dure hasta {blank} (o: "de forma permanente").'
                ),
                "Certifico que esta información es verdadera según mi conocimiento profesional.",
            ]
        else:
            body = [
                f"Yo atiendo a {name}, fecha de nacimiento {blank}.",
                f"{name} tiene la siguiente condición física, mental o de salud: {blank}{blank}.",
                (
                    "Esta condición limita de forma importante su capacidad para trabajar o hacer "
                    f'actividades diarias. Se espera que dure hasta {blank} (o: "de forma '
                    'permanente").'
                ),
                "Certifico que esta información es verdadera según mi conocimiento profesional.",
            ]
        sign = [
            "",
            f"Firma: {blank}        Fecha: ____________",
            f"Nombre en letra de molde y título: {blank}",
            f"Clínica / práctica: {blank}",
            f"Teléfono: {blank}   Número de licencia o NPI: ____________",
        ]
    else:
        head = [
            f"Date: {_fmt_date(today, lang)}",
            f"To: {county} County Assistance Office, Pennsylvania Department of Human Services",
            f"Re: Clinician statement for {name}",
            "",
        ]
        if kind == "caregiver":
            body = [
                f"I treat {blank} (patient name), date of birth {blank}.",
                f"This patient has the following medical condition or disability: {blank}{blank}.",
                (
                    "Because of this condition, the patient needs regular care or supervision from "
                    f"another person. {name} is the person who provides this care. I expect this need "
                    f'to last until {blank} (or: "permanently").'
                ),
                "I certify that this information is true to the best of my professional knowledge.",
            ]
        else:
            body = [
                f"I treat {name}, date of birth {blank}.",
                (
                    f"{name} has the following physical, mental or behavioral health condition: "
                    f"{blank}{blank}."
                ),
                (
                    "This condition seriously limits their ability to work or do daily activities. I "
                    f'expect it to last until {blank} (or: "permanently").'
                ),
                "I certify that this information is true to the best of my professional knowledge.",
            ]
        sign = [
            "",
            f"Signature: {blank}        Date: ____________",
            f"Printed name and title: {blank}",
            f"Clinic / practice: {blank}",
            f"Phone: {blank}   License or NPI number: ____________",
        ]
    return head + body + sign


# ---------- PDF ----------


class _PDF(FPDF):
    def __init__(self, lang: Lang):
        super().__init__(format="Letter")
        self.lang = lang
        self.set_auto_page_break(auto=True, margin=18)
        self.set_margins(18, 16, 18)

    def multi_cell(self, *args: Any, **kwargs: Any) -> Any:
        kwargs.setdefault("align", "L")  # left-aligned reads better than justified
        return super().multi_cell(*args, **kwargs)

    def footer(self) -> None:
        self.set_y(-13)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(110, 110, 110)
        self.cell(0, 6, _t(S["footer"][self.lang].format(p=self.page_no())), align="C")
        self.set_text_color(0, 0, 0)

    # helpers
    def h1(self, text: str) -> None:
        self.set_font("Helvetica", "B", 20)
        self.multi_cell(0, 9, _t(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def h2(self, text: str) -> None:
        self.ln(4)
        self.set_font("Helvetica", "B", 14)
        self.set_text_color(30, 58, 138)
        self.multi_cell(0, 7, _t(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_draw_color(30, 58, 138)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.set_text_color(0, 0, 0)
        self.ln(2)

    def para(self, text: str, size: float = 11, style: str = "", h: float = 5.5) -> None:
        self.set_font("Helvetica", style, size)
        self.multi_cell(0, h, _t(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def bullet(self, text: str, mark: str = "-", size: float = 11) -> None:
        self.set_font("Helvetica", "", size)
        x = self.l_margin
        self.set_x(x)
        self.cell(8, 5.5, _t(mark))
        self.multi_cell(0, 5.5, _t(text), new_x=XPos.LMARGIN, new_y=YPos.NEXT)


def _hit_line(h: RuleHit, lang: Lang) -> str:
    if h.met is True:
        return S["met"][lang]
    if h.met is False:
        return S["not_met"][lang]
    return S["unknown"][lang]


def safe_summary(doc: ExtractedDocument, req: PacketRequest, lang: Lang) -> str:
    """The document's model-written summary, if every quantity in it traces to a source."""
    allowed = guard.build_allowed(req.facts, documents=req.documents, results=req.results)
    result = guard.check(doc.summary, allowed)
    if result.ok:
        return doc.summary
    guard.log_rejection("packet.document_summary", result.rejected, filename=doc.filename)
    return S["summary_unverified"][lang]


def render_packet(req: PacketRequest, today: date | None = None) -> bytes:
    lang = req.lang
    today = today or date.today()
    name = (req.name or "").strip() or ("the applicant" if lang == Lang.en else "el solicitante")
    facts = req.facts

    pdf = _PDF(lang)
    pdf.set_title(_t(S["title"][lang]))
    pdf.set_author("CoverageKeeper")
    pdf.add_page()

    # ---- cover ----
    pdf.h1(S["title"][lang])
    pdf.para(S["subtitle"][lang], size=12, style="I")
    pdf.ln(2)
    pdf.para(f"{S['prepared_for'][lang]}: {name}")
    if facts.county:
        pdf.para(f"{S['county'][lang]}: {facts.county}")
    pdf.para(f"{S['made_on'][lang]}: {_fmt_date(today, lang)}")
    pdf.ln(1)
    pdf.para(decision_note(req.results, lang), size=10, style="B")

    # ---- 1. summary ----
    pdf.h2(S["summary"][lang])
    pdf.para(S["summary_intro"][lang])
    pdf.ln(2)
    if not req.results:
        pdf.para(S["no_results"][lang], style="I")
    for r in req.results:
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(0, 6, _t(PROGRAM_NAME[r.program][lang]), new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_text_color(*STATUS_COLOR[r.status])
        pdf.para(STATUS_LABEL[r.status][lang], size=13, style="B", h=6.5)
        pdf.set_text_color(0, 0, 0)
        pdf.para(STATUS_ADVICE[r.status][lang])
        if r.deadline:
            pdf.para(f"{S['deadline'][lang]}: {_fmt_date(r.deadline, lang)}", style="B")
        pdf.ln(2)

    # ---- 2. rule by rule ----
    if req.results:
        pdf.h2(S["reasons"][lang])
        if S["reasons_note_es"][lang]:
            pdf.para(S["reasons_note_es"][lang], size=9, style="I", h=4.5)
            pdf.ln(1)
        for r in req.results:
            pdf.para(PROGRAM_NAME[r.program][lang], size=12, style="B")
            for h in r.hits:
                pdf.set_font("Helvetica", "B", 11)
                pdf.multi_cell(
                    0, 5.5, _t(f"[{_hit_line(h, lang)}] {h.title} ({h.rule_id})"),
                    new_x=XPos.LMARGIN, new_y=YPos.NEXT,
                )  # fmt: skip
                pdf.para(h.explanation, size=10, h=5)
                if h.evidence_needed:
                    pdf.para(f"{S['proof'][lang]}: " + "; ".join(h.evidence_needed), size=10, h=5)
                pdf.set_text_color(30, 58, 138)
                pdf.para(f"{S['source'][lang]}: {h.citation_url}", size=9, h=4.5)
                pdf.set_text_color(0, 0, 0)
                pdf.ln(1.5)

    # ---- 3. checklist ----
    pdf.h2(S["checklist"][lang])
    pdf.para(S["checklist_intro"][lang])
    pdf.ln(1)
    items = build_checklist(req.results, req.documents)
    if not items:
        pdf.para(S["nothing_needed"][lang], style="I")
    for item, have in items:
        status = S["have_it"][lang] if have else S["need_it"][lang]
        pdf.bullet(f"{item} ({status})", mark="[x]" if have else "[ ]")
    if req.documents:
        pdf.ln(2)
        pdf.para(S["uploaded"][lang], style="B")
        for d in req.documents:
            label = DOC_LABEL[d.doc_type][lang]
            fname = f" - {d.filename}" if d.filename else ""
            pdf.bullet(f"{label}{fname}: {safe_summary(d, req, lang)}", size=10)

    # ---- 4. dates ----
    pdf.h2(S["dates"][lang])
    any_date = False
    if facts.notice_date:
        pdf.bullet(f"{S['notice_date'][lang]}: {_fmt_date(facts.notice_date, lang)}")
        any_date = True
    for r in req.results:
        if r.deadline:
            pdf.bullet(
                f"{S['deadline_for'][lang]} {PROGRAM_NAME[r.program][lang]}: "
                f"{_fmt_date(r.deadline, lang)}"
            )
            any_date = True
    if facts.renewal_date:
        pdf.bullet(f"{S['renewal_date'][lang]}: {_fmt_date(facts.renewal_date, lang)}")
        any_date = True
    deadlines = [r.deadline for r in req.results if r.deadline]
    first = min(deadlines) if deadlines else facts.renewal_date
    pdf.ln(1)
    if first:
        pdf.para(S["send_by"][lang].format(d=_fmt_date(first, lang)), style="B")
    if not any_date:
        pdf.para(S["no_dates"][lang])

    # ---- reapply or fair hearing (SNAP student exemption met, but denied / at risk) ----
    exemptions = appeal_advice(facts, req.results)
    if exemptions:
        pdf.h2(S["appeal"][lang])
        rules = ", ".join(f"{h.title} ({h.rule_id})" for h in exemptions)
        why = "appeal_why_denied" if facts.snap_denied else "appeal_why_risk"
        pdf.para(S[why][lang].format(rules=rules))
        pdf.ln(1)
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
        proof = "; ".join(dict.fromkeys(e for h in exemptions for e in h.evidence_needed))
        if proof:
            pdf.bullet(S["appeal_proof"][lang].format(proof=proof), mark="3.")
        pdf.ln(1)
        pdf.set_text_color(30, 58, 138)
        pdf.para(S["appeal_sources"][lang], size=9, h=4.5)
        pdf.para(f"{snap_rules.PA_CODE_275_3}", size=8, h=4)
        pdf.para(f"{snap_rules.CFR_273_15}  ·  {snap_rules.PA_STUDENTS}", size=8, h=4)
        pdf.set_text_color(0, 0, 0)

    # ---- 5. next steps ----
    pdf.h2(S["next"][lang])
    pdf.bullet(S["next_compass"][lang].format(url=COMPASS_URL), mark="1.")
    pdf.bullet(S["next_cao"][lang].format(url=CAO_URL), mark="2.")
    pdf.bullet(S["next_scsc"][lang].format(phone=SCSC_PHONE, philly=SCSC_PHILLY), mark="3.")
    pdf.bullet(S["next_helpline"][lang].format(phone=DHS_HELPLINE, tdd=DHS_HELPLINE_TDD), mark="4.")
    pdf.bullet(S["next_legal"][lang].format(phone=PHLP_HELPLINE, url=PHLP_URL), mark="5.")
    pdf.bullet(S["next_keep"][lang], mark="6.")
    pdf.ln(1)
    pdf.para(
        S["contacts_sources"][lang].format(a=DHS_CONTACT_URL, b=PHLP_URL), size=8, style="I", h=4
    )

    # ---- disclaimer ----
    pdf.ln(3)
    pdf.set_fill_color(243, 244, 246)
    pdf.set_font("Helvetica", "B", 10)
    pdf.multi_cell(
        0, 5, _t(S["disclaimer_h"][lang]), fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT
    )
    pdf.set_font("Helvetica", "", 9)
    pdf.multi_cell(
        0, 4.5, _t(S["disclaimer"][lang]), fill=True, new_x=XPos.LMARGIN, new_y=YPos.NEXT
    )

    # ---- 6. clinician letter (own page) ----
    kind = needs_clinician_letter(facts, req.results)
    if kind:
        pdf.add_page()
        pdf.h2(S["letter"][lang])
        pdf.para(S["letter_howto"][lang], size=10, style="I", h=5)
        pdf.ln(4)
        for line in _letter_text(kind, name, facts, lang, today):
            if line:
                pdf.para(line, h=6)
            else:
                pdf.ln(4)

    return bytes(pdf.output())


def build_packet(req: PacketRequest) -> Response:
    pdf = render_packet(req)
    fname = "coveragekeeper-packet-es.pdf" if req.lang == Lang.es else "coveragekeeper-packet.pdf"
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )
