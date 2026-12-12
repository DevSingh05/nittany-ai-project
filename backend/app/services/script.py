"""POST /api/script: "What to tell DHS". Template-based, EN and ES. No model calls.

For each program, turns the rule hits that are met into short first-person lines the person can
say or select when DHS asks, plus what to attach now, what to keep, and the deadline. Every line
carries the rule ID and the rule's citation.

Facts behind the 2027 / 2028 split (docs/product/facts.md):
- F14: in 2027 most Medicaid activities and exemptions can be self-attested.
- F15: paid work must always be verified, e.g. with pay stubs.
- F16: in 2028 documents are needed for everything.
These three are Medicaid rules. SNAP has no such split here, so SNAP proof is listed as
"have ready now".
"""

from datetime import date

from pydantic import BaseModel, Field

from app.rules import medicaid, time_model
from app.schemas import Facts, Lang, PacketRequest, Program, ProgramResult, RuleHit, Status
from app.services.packet import _fmt_date

DHS_FAQ_URL = "https://www.pa.gov/agencies/dhs/resources/medicaid/faq-medicaid-changes"

# ---------- response models ----------


class ScriptLine(BaseModel):
    rule_id: str
    say: str  # first-person sentence to say or select
    citation_url: str
    templated: bool = True  # False = generic fallback built from the rule's own text
    detail: str = ""  # the rule's explanation, shown with the fallback


class ProgramScript(BaseModel):
    program: Program
    status: Status
    ready: bool  # True when the rules engine found the person exempt or compliant
    intro: str
    lines: list[ScriptLine] = Field(default_factory=list)
    attach_now: list[str] = Field(default_factory=list)
    attach_note: str = ""
    keep_for_later: list[str] = Field(default_factory=list)
    keep_note: str = ""
    deadline: date | None = None
    deadline_text: str = ""
    # What the next date is (time model): "answer_letter_by", "renewal_due", "fair_hearing_by".
    next_date: date | None = None
    next_date_kind: str = ""
    source_url: str = ""  # source for the attach / keep notes
    text: str = ""  # the whole script as plain text (copy, read aloud)


class ScriptResponse(BaseModel):
    scripts: list[ProgramScript]
    disclaimer: str
    lang: Lang
    generated_by: str = "templates"  # never a model


# ---------- templates ----------

_INCOME = f"${medicaid.INCOME_THRESHOLD:,.0f}"

# First-person lines keyed by rule ID. A rule with no entry uses the generic fallback.
SAY: dict[str, dict[Lang, str]] = {
    "MA-EX-PARENT": {
        Lang.en: "I am the parent or caretaker of a child age 13 or younger.",
        Lang.es: "Soy padre, madre o cuidador de un niño de 13 años o menos.",
    },
    "MA-EX-CAREGIVER": {
        Lang.en: "I give regular care to a person with a disability.",
        Lang.es: "Cuido de forma regular a una persona con una discapacidad.",
    },
    "MA-EX-PREGNANT": {
        Lang.en: "I am pregnant or postpartum.",
        Lang.es: "Estoy embarazada o en el período de posparto.",
    },
    "MA-EX-FRAIL": {
        Lang.en: "I am medically frail or have special medical needs.",
        Lang.es: "Tengo una condición médica frágil o necesidades médicas especiales.",
    },
    "MA-EX-SUD-TREATMENT": {
        Lang.en: "I am in a drug or alcohol treatment program.",
        Lang.es: "Estoy en un programa de tratamiento de drogas o alcohol.",
    },
    "MA-EX-VETERAN": {
        Lang.en: "I am a veteran with a total (100%) disability rating.",
        Lang.es: "Soy veterano con una calificación de discapacidad total (100%).",
    },
    "MA-EX-TRIBAL": {
        Lang.en: "I am American Indian or Alaska Native.",
        Lang.es: "Soy indígena americano o nativo de Alaska.",
    },
    "MA-EX-FOSTER": {
        Lang.en: "I was in foster care and I am under 26.",
        Lang.es: "Estuve en cuidado de crianza (foster care) y tengo menos de 26 años.",
    },
    "MA-EX-SNAP": {
        # DHS: "Receiving SNAP and subject to SNAP work requirements".
        Lang.en: "I get SNAP and I am subject to the SNAP work requirement.",
        Lang.es: "Recibo SNAP y estoy sujeto al requisito de trabajo de SNAP.",
    },
    "MA-EX-TANF": {
        Lang.en: "I am meeting TANF work requirements.",
        Lang.es: "Cumplo los requisitos de trabajo de TANF.",
    },
    "MA-CE-HOURS": {
        Lang.en: "I work, volunteer or do job training at least 80 hours a month.",
        Lang.es: "Trabajo, soy voluntario o tomo cursos de trabajo al menos 80 horas al mes.",
    },
    "MA-CE-INCOME": {
        # DHS: "their household's monthly income if it is at least $580 each month".
        Lang.en: f"My household's income is at least {_INCOME} a month before taxes.",
        Lang.es: f"El ingreso de mi hogar es de al menos {_INCOME} al mes antes de impuestos.",
    },
    "MA-CE-SCHOOL": {
        Lang.en: "I am enrolled in school at least half-time.",
        Lang.es: "Estoy inscrito en la escuela al menos a medio tiempo.",
    },
    "SNAP-EX-STUDENT": {
        Lang.en: "I am enrolled in school or training at least half-time.",
        Lang.es: "Estoy inscrito en la escuela o en capacitación al menos a medio tiempo.",
    },
    "SNAP-EX-CAREGIVER": {
        Lang.en: "I care for a person who cannot care for themselves.",
        Lang.es: "Cuido a una persona que no puede cuidarse sola.",
    },
    "SNAP-EX-PREGNANT": {Lang.en: "I am pregnant.", Lang.es: "Estoy embarazada."},
    "SNAP-EX-HOMELESS": {
        Lang.en: "I am homeless.",
        Lang.es: "No tengo hogar.",
    },
    "SNAP-EX-DV": {
        Lang.en: "I am unable to work because of domestic violence.",
        Lang.es: "No puedo trabajar debido a la violencia doméstica.",
    },
    "SNAP-EX-DISABILITY-BENEFIT": {
        Lang.en: "I get a disability benefit. Or the VA rates my disability at 10% or more.",
        Lang.es: "Recibo un beneficio por discapacidad. O el VA califica mi discapacidad en "
        "10% o más.",
    },
    "SNAP-EX-TANF": {
        Lang.en: "I am meeting TANF work requirements.",
        Lang.es: "Cumplo los requisitos de trabajo de TANF.",
    },
    "SNAP-EX-RETURN-60": {
        Lang.en: "I worked in the last six months and I expect to return to work, at least "
        "20 hours a week, within 60 days.",
        Lang.es: "Trabajé en los últimos seis meses y espero volver a trabajar, al menos 20 "
        "horas a la semana, dentro de 60 días.",
    },
    "SNAP-CE-HOURS": {
        Lang.en: "I work, volunteer or take part in a work program at least 80 hours a month.",
        Lang.es: "Trabajo, hago voluntariado o participo en un programa de trabajo al menos "
        "80 horas al mes.",
    },
    "SNAP-STU-WORKSTUDY": {
        Lang.en: "I am a college student with an approved Federal or State Work-Study award.",
        Lang.es: "Voy a la universidad y tengo una beca aprobada de Work-Study, federal o del "
        "estado.",
    },
    "SNAP-STU-WORK20": {
        Lang.en: "I am a college student and I do paid work at least 20 hours a week.",
        Lang.es: "Voy a la universidad y tengo trabajo pagado al menos 20 horas a la semana.",
    },
    "SNAP-STUDENT-MEALPLAN": {
        Lang.en: "I have no college meal plan, or my plan covers 10 or fewer meals a week.",
        Lang.es: "No tengo plan de comidas de la universidad, o mi plan cubre 10 comidas o "
        "menos a la semana.",
    },
}

# Rules that are summaries of other rules, or that say nothing the person would tell DHS.
_SKIP = {"SNAP-STUDENT-ELIG"}

# Medicaid rules that rest on paid work: proof is needed even in 2027 (F15).
_ALWAYS_PAID = {"MA-CE-INCOME"}
_PAID_IF_WORK_HOURS = {"MA-CE-HOURS"}

T: dict[str, dict[Lang, str]] = {
    "fallback": {
        Lang.en: 'This applies to me: "{title}".',
        Lang.es: 'Esto se aplica a mí: "{title}".',
    },
    "intro_ready": {
        Lang.en: "When DHS asks about {program}, you can say or select:",
        Lang.es: "Cuando el DHS le pregunte sobre {program}, puede decir o marcar:",
    },
    "intro_not_ready": {
        Lang.en: "We could not confirm that you meet the {program} rule yet. Answer the open "
        "questions first. This is what the check found so far:",
        Lang.es: "Todavía no pudimos confirmar que cumple la regla de {program}. Responda "
        "primero las preguntas pendientes. Esto es lo que encontró la revisión hasta ahora:",
    },
    "intro_empty": {
        Lang.en: "We could not confirm that you meet the {program} rule yet, so there is "
        "nothing to tell DHS for now. Answer the open questions or call the number on your "
        "letter.",
        Lang.es: "Todavía no pudimos confirmar que cumple la regla de {program}, así que por "
        "ahora no hay nada que decirle al DHS. Responda las preguntas pendientes o llame al "
        "número de su carta.",
    },
    "ma_attach": {
        Lang.en: "Attach in 2027: paid work must always be verified, even in 2027.",
        Lang.es: "Adjunte en 2027: el trabajo pagado siempre se debe comprobar, incluso en "
        "2027.",
    },
    "ma_attach_none": {
        Lang.en: "Nothing to attach in 2027 for these answers. In 2027 you can answer the "
        "questions yourself (self-attestation). Only paid work must be verified.",
        Lang.es: "No tiene que adjuntar nada en 2027 para estas respuestas. En 2027 puede "
        "responder las preguntas usted mismo (autodeclaración). Solo el trabajo pagado se "
        "debe comprobar.",
    },
    "ma_keep": {
        Lang.en: "Keep for 2028: starting in 2028, DHS asks for documents for everything.",
        Lang.es: "Guarde para 2028: desde 2028, el DHS pide documentos para todo.",
    },
    "snap_attach": {
        Lang.en: "Have this proof ready for SNAP. The 2027 answer-it-yourself rule is for "
        "Medicaid.",
        Lang.es: "Tenga esta prueba lista para SNAP. La regla de 2027 de responder usted "
        "mismo es para Medicaid.",
    },
    "ma_deadline": {
        Lang.en: "If DHS sends you a letter, you have {days} days from the date on the letter "
        "to answer. Your date: {d}.",
        Lang.es: "Si el DHS le envía una carta, tiene {days} días desde la fecha de la carta "
        "para responder. Su fecha: {d}.",
    },
    "ma_deadline_none": {
        Lang.en: "If DHS sends you a letter, you have {days} days from the date on the letter "
        "to answer.",
        Lang.es: "Si el DHS le envía una carta, tiene {days} días desde la fecha de la carta "
        "para responder.",
    },
    # ----- the time model (issue #85): say what each date is -----
    "ma_letter_by": {
        Lang.en: "Answer the DHS letter by {d}. That is {days} days from the date on the letter.",
        Lang.es: "Responda la carta del DHS antes del {d}. Son {days} días desde la fecha de "
        "la carta.",
    },
    "ma_renewal_due": {
        Lang.en: "Your renewal is due {d}. Send it back on time.",
        Lang.es: "Su renovación vence el {d}. Envíela a tiempo.",
    },
    "ma_renewal_month": {
        Lang.en: "Your renewal is due in {m}. Send it back on time.",
        Lang.es: "Su renovación vence en {m}. Envíela a tiempo.",
    },
    "ma_hold_this_renewal": {
        Lang.en: "This is before July 1, 2027. DHS says it will not end Medicaid only for the "
        "work rule before that day.",
        Lang.es: "Esto es antes del 1 de julio de 2027. El DHS dice que no quitará Medicaid "
        "solo por la regla de trabajo antes de ese día.",
    },
    "ma_hold_general": {
        Lang.en: "DHS says it will not end Medicaid only for the work rule before July 1, 2027.",
        Lang.es: "El DHS dice que no quitará Medicaid solo por la regla de trabajo antes del "
        "1 de julio de 2027.",
    },
    "ma_enforced": {
        Lang.en: "At this renewal, DHS can end Medicaid if you do not meet the work rule or "
        "an exemption.",
        Lang.es: "En esta renovación, el DHS puede quitar Medicaid si usted no cumple la regla "
        "de trabajo ni una exención.",
    },
    "ma_work_rule_renewal": {
        Lang.en: "The work rule can first count against you at your renewal in {m}.",
        Lang.es: "La regla de trabajo puede contar en su contra por primera vez en su "
        "renovación de {m}.",
    },
    "ma_window": {
        Lang.en: "For this renewal you need one month that meets the rule. It can be any "
        "month from {a} through {b}.",
        Lang.es: "Para esta renovación necesita un mes que cumpla la regla. Puede ser "
        "cualquier mes de {a} a {b}.",
    },
    "ma_window_apply": {
        Lang.en: "When you apply, DHS looks at the month before. For you that is {a}.",
        Lang.es: "Cuando solicita, el DHS mira el mes anterior. Para usted es {a}.",
    },
    "ma_best_month": {
        Lang.en: "Your best month is {m}. Keep the proof for that month.",
        Lang.es: "Su mejor mes es {m}. Guarde la prueba de ese mes.",
    },
    "snap_letter_by": {
        Lang.en: "Answer the SNAP letter by {d}. That is {days} days from the date on the letter.",
        Lang.es: "Responda la carta de SNAP antes del {d}. Son {days} días desde la fecha de "
        "la carta.",
    },
    "snap_renewal_due": {
        Lang.en: "Your renewal is due {d}. Send it back on time.",
        Lang.es: "Su renovación vence el {d}. Envíela a tiempo.",
    },
    "snap_deadline": {
        Lang.en: "Your SNAP date: {d}.",
        Lang.es: "Su fecha de SNAP: {d}.",
    },
    "snap_deadline_denied": {
        Lang.en: "Your SNAP date: {d}. This is the last day to ask for a fair hearing about "
        "the denial.",
        Lang.es: "Su fecha de SNAP: {d}. Es el último día para pedir una audiencia imparcial "
        "sobre la denegación.",
    },
    "snap_deadline_none": {
        Lang.en: 'Look for a "respond by" date on your SNAP notice.',
        Lang.es: 'Busque la fecha de "responder antes de" en su aviso de SNAP.',
    },
    "disclaimer": {
        Lang.en: "This is a guide, not legal advice. DHS makes the final decision.",
        Lang.es: "Esto es una guía, no un consejo legal. El DHS toma la decisión final.",
    },
}

PROGRAM_NAME: dict[Program, dict[Lang, str]] = {
    Program.medicaid: {Lang.en: "Medicaid", Lang.es: "Medicaid"},
    Program.snap: {Lang.en: "SNAP", Lang.es: "SNAP"},
}


# ---------- builder ----------


def _line(hit: RuleHit, lang: Lang) -> ScriptLine:
    tpl = SAY.get(hit.rule_id)
    if tpl is not None:
        return ScriptLine(rule_id=hit.rule_id, say=tpl[lang], citation_url=hit.citation_url)
    return ScriptLine(
        rule_id=hit.rule_id,
        say=T["fallback"][lang].format(title=hit.title),
        citation_url=hit.citation_url,
        templated=False,
        detail=hit.explanation,
    )


def _is_paid_work(hit: RuleHit, facts: Facts) -> bool:
    if hit.rule_id in _ALWAYS_PAID:
        return True
    return hit.rule_id in _PAID_IF_WORK_HOURS and (facts.monthly_work_hours or 0) > 0


def _dedupe(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _program_script(res: ProgramResult, facts: Facts, lang: Lang) -> ProgramScript:
    met = [h for h in res.hits if h.met is True]
    # Drop the summary rule only when a specific rule already says the same thing.
    specific = [h for h in met if h.rule_id not in _SKIP]
    hits = specific if len(specific) < len(met) and specific else met
    ready = res.status in (Status.exempt, Status.compliant)
    name = PROGRAM_NAME[res.program][lang]

    key = "intro_empty" if not hits else "intro_ready" if ready else "intro_not_ready"
    out = ProgramScript(
        program=res.program,
        status=res.status,
        ready=ready,
        intro=T[key][lang].format(program=name),
        lines=[_line(h, lang) for h in hits],
        deadline=res.deadline,
    )

    if res.program == Program.medicaid:
        days = medicaid.NOTICE_RESPONSE_DAYS
        out.source_url = DHS_FAQ_URL
        if hits:
            paid = [h for h in hits if _is_paid_work(h, facts)]
            other = [h for h in hits if not _is_paid_work(h, facts)]
            out.attach_now = _dedupe([e for h in paid for e in h.evidence_needed])
            out.attach_note = T["ma_attach" if out.attach_now else "ma_attach_none"][lang]
            out.keep_for_later = _dedupe([e for h in other for e in h.evidence_needed])
            if out.keep_for_later:
                out.keep_note = T["ma_keep"][lang]
        if res.timeline is not None:
            out.deadline_text = _medicaid_dates(res, lang)
        elif res.deadline:
            out.deadline_text = T["ma_deadline"][lang].format(
                days=days, d=_fmt_date(res.deadline, lang)
            )
        else:
            out.deadline_text = T["ma_deadline_none"][lang].format(days=days)
    else:
        out.attach_now = _dedupe([e for h in hits for e in h.evidence_needed])
        if out.attach_now:
            out.attach_note = T["snap_attach"][lang]
        nxt = res.timeline.next_date if res.timeline else None
        if nxt is not None and nxt.kind == "answer_letter_by":
            out.deadline_text = T["snap_letter_by"][lang].format(
                d=_fmt_date(nxt.date, lang), days=time_model.SNAP_NOTICE_DAYS
            )
        elif nxt is not None and nxt.kind == "renewal_due":
            out.deadline_text = T["snap_renewal_due"][lang].format(d=_fmt_date(nxt.date, lang))
        elif res.deadline:
            denied = bool(facts.snap_denied and facts.snap_denial_date)
            out.deadline_text = T["snap_deadline_denied" if denied else "snap_deadline"][
                lang
            ].format(d=_fmt_date(res.deadline, lang))
        else:
            out.deadline_text = T["snap_deadline_none"][lang]

    if res.timeline is not None and res.timeline.next_date is not None:
        out.next_date = res.timeline.next_date.date
        out.next_date_kind = res.timeline.next_date.kind
    out.text = _plain_text(out, lang)
    return out


_MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre",
]  # fmt: skip


def fmt_month(month: str, lang: Lang) -> str:
    """"2027-03" as "March 2027" or "marzo de 2027"."""
    d = time_model.first_day(month)
    return f"{_MESES[d.month - 1]} de {d.year}" if lang == Lang.es else f"{d:%B} {d.year}"


def _medicaid_dates(res: ProgramResult, lang: Lang) -> str:
    """The Medicaid dates in plain words, each from the time model (app/rules/time_model.py)."""
    tl = res.timeline
    assert tl is not None
    days = medicaid.NOTICE_RESPONSE_DAYS
    parts: list[str] = []
    if tl.notice is not None:
        parts.append(
            T["ma_letter_by"][lang].format(d=_fmt_date(tl.notice.respond_by, lang), days=days)
        )
    else:
        parts.append(T["ma_deadline_none"][lang].format(days=days))
    renewal = next((d for d in tl.dates if d.kind == "renewal_due"), None)
    if renewal is not None and renewal.month_only:
        month = time_model.month_of(renewal.date)
        parts.append(T["ma_renewal_month"][lang].format(m=fmt_month(month, lang)))
    elif renewal is not None:
        parts.append(T["ma_renewal_due"][lang].format(d=_fmt_date(renewal.date, lang)))
    exempt = res.status == Status.exempt
    if tl.window is not None and tl.window.months and not exempt:
        first, last = tl.window.months[0], tl.window.months[-1]
        key = "ma_window" if tl.window.kind == "renewal" else "ma_window_apply"
        parts.append(T[key][lang].format(a=fmt_month(first, lang), b=fmt_month(last, lang)))
    if tl.best_month is not None and tl.best_month.qualifies and tl.best_month.in_window:
        parts.append(T["ma_best_month"][lang].format(m=fmt_month(tl.best_month.month, lang)))
    stage = tl.hold_harmless.stage if tl.hold_harmless else None
    if stage == "enforced":
        parts.append(T["ma_enforced"][lang])
    elif stage == "hold_harmless":
        parts.append(T["ma_hold_this_renewal"][lang])
    else:
        parts.append(T["ma_hold_general"][lang])
    wr = tl.work_rule_renewal
    if wr is not None and not wr.is_next_renewal:
        parts.append(T["ma_work_rule_renewal"][lang].format(m=fmt_month(wr.month, lang)))
    return " ".join(parts)


def _plain_text(s: ProgramScript, lang: Lang) -> str:
    """The script as plain text: what the Copy button copies and Listen reads."""
    parts = [s.intro]
    parts += [f"- {ln.say}" for ln in s.lines]
    if s.attach_note:
        parts.append(s.attach_note)
        parts += [f"- {e}" for e in s.attach_now]
    if s.keep_note:
        parts.append(s.keep_note)
        parts += [f"- {e}" for e in s.keep_for_later]
    if s.deadline_text:
        parts.append(s.deadline_text)
    return "\n".join(parts)


def build_script(req: PacketRequest) -> ScriptResponse:
    return ScriptResponse(
        scripts=[_program_script(r, req.facts, req.lang) for r in req.results],
        disclaimer=T["disclaimer"][req.lang],
        lang=req.lang,
    )
