"""The look of the downloadable PDFs: page limits, headings, metadata, checklist, contrast."""

import pytest
from fastapi.testclient import TestClient

from app.demo.personas import JAMES, JORDAN, MARIA, PRIYA
from app.main import app
from app.rules.engine import evaluate
from app.schemas import Facts, Lang, Program
from app.services import pdf_style as ps
from app.services.packet import build_checklist, other_proof
from tests.pdf_util import HEADING_PT, page_count, page_infos, pdf_text, reader

client = TestClient(app)
PERSONAS = {"maria": MARIA, "james": JAMES, "priya": PRIYA, "jordan": JORDAN}
NEARLY_EMPTY = 0.3  # the text on a page should reach at least this far down


def body(persona, **extra):
    res = evaluate(persona.facts)
    return {
        "facts": persona.facts.model_dump(mode="json"),
        "results": [r.model_dump(mode="json") for r in res.results],
        "documents": [d.model_dump(mode="json") for d in persona.documents],
        "name": persona.name,
        **extra,
    }


def make(kind: str, persona, lang: str) -> bytes:
    path = {
        "packet": "/api/packet",
        "bundle": "/api/bundle",
        "appeal": "/api/appeal",
        "clinician": "/api/clinician-letter",
    }[kind]
    res = client.post(path, json=body(persona, lang=lang))
    assert res.status_code == 200 and res.headers["content-type"] == "application/pdf"
    return res.content


ALL = [
    (k, p, lang)
    for k in ("packet", "bundle", "appeal", "clinician")
    for p in PERSONAS
    for lang in ("en", "es")
]


# ---------- page count and fill ----------


@pytest.mark.parametrize("lang", ["en", "es"])
def test_james_bundle_fits_two_pages_with_no_nearly_empty_page(lang):
    data = make("bundle", JAMES, lang)
    assert page_count(data) <= 2
    for info in page_infos(data):
        assert info.body_bottom >= NEARLY_EMPTY


@pytest.mark.parametrize("lang", ["en", "es"])
def test_clinician_letter_stays_one_page(lang):
    for p in PERSONAS.values():
        assert page_count(make("clinician", p, lang)) == 1


@pytest.mark.parametrize(
    "kind,name,lang",
    [(k, n, lang) for k, n, lang in [(k, p, l) for k, p, l in ALL] for _ in [0]]
    if False
    else [(k, n, l) for k in ("packet", "bundle") for n in PERSONAS for l in ("en", "es")],
)
def test_no_nearly_empty_page_in_packet_or_bundle(kind, name, lang):
    for i, info in enumerate(page_infos(make(kind, PERSONAS[name], lang))):
        assert info.body_bottom >= NEARLY_EMPTY, f"{kind} {name} {lang} page {i + 1}"


@pytest.mark.parametrize(
    "kind,name,lang",
    [
        (k, n, l)
        for k in ("packet", "bundle", "appeal", "clinician")
        for n in PERSONAS
        for l in ("en", "es")
    ],
)
def test_no_heading_is_the_last_thing_on_a_page(kind, name, lang):
    for i, info in enumerate(page_infos(make(kind, PERSONAS[name], lang))):
        assert info.last_size < HEADING_PT, f"{kind} {name} {lang} page {i + 1} ends on a heading"


# ---------- metadata, page numbers, selectable text ----------


@pytest.mark.parametrize("kind", ["packet", "bundle", "appeal", "clinician"])
@pytest.mark.parametrize("lang,tag", [("en", "en-US"), ("es", "es-US")])
def test_title_author_and_language_are_set(kind, lang, tag):
    r = reader(make(kind, JORDAN, lang))
    assert r.metadata.title and len(r.metadata.title) > 5
    assert r.metadata.author == "CoverageKeeper"
    assert r.trailer["/Root"]["/Lang"] == tag
    assert r.trailer["/Root"]["/ViewerPreferences"]["/DisplayDocTitle"]


def test_every_page_has_header_footer_and_page_x_of_y():
    data = make("packet", PRIYA, "en")
    n = page_count(data)
    r = reader(data)
    for i, page in enumerate(r.pages, 1):
        text = " ".join(page.extract_text().split())
        assert "CoverageKeeper" in text
        assert "Prepared by the person for the caseworker. Not an official DHS form." in text
        assert f"Page {i} of {n}" in text


def test_spanish_footer_and_accents_are_real_text():
    text = pdf_text(make("packet", MARIA, "es"))
    assert "Preparado por la persona para el trabajador del caso" in text
    assert "Página 1 de" in text
    assert "diciembre" in text or "enero" in text or "febrero" in text


@pytest.mark.parametrize("kind", ["packet", "bundle", "appeal", "clinician"])
def test_text_is_selectable_not_an_image(kind):
    data = make(kind, JORDAN, "en")
    assert len(pdf_text(data)) > 600
    assert b"/Subtype /Image" not in data and b"/Subtype/Image" not in data


@pytest.mark.parametrize("persona", [MARIA, JORDAN])
def test_body_text_is_at_least_10_points(persona):
    # The one-page clinician letter is the only page allowed to go down to 9.5 pt.
    for info in page_infos(make("packet", persona, "en")):
        assert min(info.sizes) >= 10


# ---------- no state seal, logo or form number ----------


def test_no_agency_branding_or_form_numbers():
    data = make("packet", JORDAN, "en")
    assert b"/Subtype /Image" not in data
    text = pdf_text(data)
    assert "Not an official DHS form" in text
    assert "PA 600" not in text and "PA-600" not in text


# ---------- checklist is limited to what applies ----------


def test_james_checklist_only_has_caregiver_items():
    res = evaluate(JAMES.facts).results
    items = [i for i, _ in build_checklist(res, JAMES.documents)]
    text = " ".join(items).lower()
    assert "doctor's statement that the person has a disability" in text
    for banned in ("va letter", "tribal", "release papers", "enrollment", "school", "discharge"):
        assert banned not in text
    assert other_proof(res, JAMES.documents) == []
    pdf = pdf_text(make("packet", JAMES, "en")).lower()
    for banned in ("va letter", "tribal enrollment", "release papers"):
        assert banned not in pdf


def test_undecided_rules_never_crowd_the_checklist_when_a_rule_is_met():
    res = evaluate(PRIYA.facts).results
    met_items = [i for i, _ in build_checklist(res, PRIYA.documents)]
    assert met_items and len(met_items) <= 8
    assert len(other_proof(res, PRIYA.documents)) <= 3


# ---------- contrast ----------


@pytest.mark.parametrize("name", ["INK", "TEAL", "MUTED", "ACCENT", "GOOD", "BAD"])
def test_text_colors_have_enough_contrast_on_white_and_panels(name):
    color = getattr(ps, name)
    for ground in (ps.WHITE, ps.PANEL, ps.TEAL_TINT):
        assert ps.contrast_ratio(color, ground) >= 4.5, (name, ground)


def test_palette_has_no_violet_purple_or_indigo():
    for rgb in (ps.INK, ps.TEAL, ps.MUTED, ps.ACCENT, ps.GOOD, ps.BAD, ps.TEAL_TINT, ps.PANEL):
        r, g, b = rgb
        assert not (b > g and b > r > g)  # a blue-violet hue has r above g and b above both


# ---------- the combined packet is never thin ----------

THIN_CASES = {
    "unknown facts": Facts(programs=[Program.medicaid, Program.snap]),
    "no programs": Facts(),
}


@pytest.mark.parametrize("lang", ["en", "es"])
@pytest.mark.parametrize("case", list(THIN_CASES))
def test_packet_with_unknown_facts_still_has_every_section_and_open_questions(case, lang):
    facts = THIN_CASES[case]
    results = evaluate(facts).results if facts.programs else []
    res = client.post(
        "/api/packet",
        json={
            "facts": facts.model_dump(mode="json"),
            "results": [r.model_dump(mode="json") for r in results],
            "documents": [],
            "lang": lang,
        },
    )
    assert res.status_code == 200
    text = pdf_text(res.content)
    heads = {
        "en": [
            "Summary",
            "What you told us",
            "What to say to DHS",
            "What to send",
            "How to send this",
        ],
        "es": [
            "Resumen",
            "Lo que usted nos dijo",
            "Qué decirle al DHS",
            "Qué enviar",
            "Cómo enviar esto",
        ],
    }[lang]
    for h in heads:
        assert h in text
    assert ("We still need" if lang == "en" else "Todavía necesitamos") in text
    assert page_count(res.content) >= 2
    assert len(text) > 1800
    for info in page_infos(res.content):
        assert info.body_bottom >= NEARLY_EMPTY


@pytest.mark.parametrize("name", list(PERSONAS))
def test_packet_without_documents_is_still_filled(name):
    b = body(PERSONAS[name], lang="en")
    b["documents"] = []
    data = client.post("/api/packet", json=b).content
    text = pdf_text(data)
    for h in ("Summary", "What to say to DHS", "What to send", "Key dates", "How to send this"):
        assert h in text
    assert "No documents were added" in text
    assert len(text) > 1800


# ---------- one combined packet: letters only when relevant ----------


def test_combined_packet_adds_letters_only_when_relevant():
    james = pdf_text(make("packet", JAMES, "en"))
    assert "Attachment: Letter for your clinician to sign" in james
    assert "Request for a fair hearing" not in james  # no denial for James
    jordan = pdf_text(make("packet", JORDAN, "en"))
    assert "Attachment: Request for a fair hearing" in jordan
    assert "Letter for your clinician to sign" not in jordan  # no health facts for Jordan
    maria = pdf_text(make("packet", MARIA, "en"))
    assert "Attachment:" not in maria


def test_combined_packet_include_flags_force_or_remove_letters():
    forced = pdf_text(
        client.post(
            "/api/packet", json=body(MARIA, lang="en", include_appeal=True, include_clinician=True)
        ).content
    )
    assert "Attachment: Request for a fair hearing" in forced
    assert "Attachment: Letter for your clinician to sign" in forced
    off = pdf_text(
        client.post("/api/packet", json=body(JAMES, lang="en", include_clinician=False)).content
    )
    assert "Attachment:" not in off


def test_what_to_say_lines_and_rule_citations_are_in_the_packet():
    text = pdf_text(make("packet", JAMES, "en"))
    assert "I give regular care to a person with a disability." in text
    assert "MA-EX-CAREGIVER" in text and "https://www.ecfr.gov" in text
    assert "1-877-395-8930" in text  # where to send it


def test_packet_language_switch_keeps_spanish_sections():
    text = pdf_text(make("packet", JORDAN, "es"))
    for h in ("Qué decirle al DHS", "Qué enviar", "Cómo enviar esto", "Anexo"):
        assert h in text
    assert Lang.es.value == "es"


# ---------- fill-in blocks ----------


def test_fill_lines_are_long_enough_to_write_on():
    import datetime

    pdf = ps.StyledPDF(Lang.en, "t", datetime.date(2026, 12, 11))
    assert (pdf.epw - 6) / 2 >= 60  # one column of the two-column grid, in mm


def test_packet_cover_has_fields_and_a_confirmation_to_sign():
    text = pdf_text(make("packet", JORDAN, "en"))
    for label in ("Name", "Case number", "County", "Phone", "Prepared on", "Signature", "Date"):
        assert label in text
    assert "I confirm the information in this packet is true to the best of my knowledge." in text
    assert "Jordan Ellis" in text and "SAMPLE-0144-2087" in text  # filled from the notice
    assert "birth" not in text.lower().split("what you told us")[0]  # date of birth left out


def test_packet_cover_fields_stay_blank_when_nothing_is_known():
    b = {"facts": {}, "results": [], "documents": [], "lang": "en"}
    text = pdf_text(client.post("/api/packet", json=b).content)
    assert "Case number" in text and "Signature" in text and "SAMPLE" not in text


def test_appeal_has_the_sender_fields_reason_lines_and_optional_representative():
    text = pdf_text(make("appeal", JORDAN, "en"))
    for label in (
        "Mailing address",
        "Phone",
        "Date of the notice",
        "Why I think the decision is wrong, in my own words",
        "Signature",
        "Authorized representative (optional)",
        "Relationship to me",
        "Representative signature",
    ):
        assert label in text
    assert "December 1, 2026" in text  # notice date, filled when known


def test_clinician_letter_has_clinician_and_patient_blocks_on_one_page():
    data = make("clinician", JAMES, "en")
    assert page_count(data) == 1
    text = pdf_text(data)
    for label in (
        "Clinician name",
        "Credentials (MD, DO, NP, PA)",
        "License number and issuing state",
        "NPI number",
        "Practice name",
        "Practice address",
        "Patient name",
        "Date of birth (clinician fills in)",
        "Patient signature",
        "Clinician signature",
        "I allow my clinician to share the information on this page",
    ):
        assert label in text
