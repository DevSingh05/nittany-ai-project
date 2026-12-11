"""Next steps: appeal request, clinician letter, proof bundle."""

import io
import re
import zlib
from datetime import date

import pytest
from fastapi.testclient import TestClient

from app.demo.personas import JAMES, JORDAN, MARIA
from app.main import app
from app.rules.engine import evaluate
from app.schemas import Facts, Lang, Program
from app.services import ring2

client = TestClient(app)


def pdf_text(data: bytes) -> str:
    """All text drawn in a PDF made by fpdf2 (core fonts), whitespace collapsed."""
    assert data.startswith(b"%PDF")
    parts: list[str] = []
    for m in re.finditer(rb"stream\r?\n(.*?)endstream", data, re.DOTALL):
        try:
            raw = zlib.decompress(m.group(1)).decode("latin-1")
        except zlib.error:
            continue
        for s in re.findall(r"\(((?:\\.|[^\\)])*)\)\s*Tj", raw):
            parts.append(re.sub(r"\\(.)", r"\1", s))
    return re.sub(r"\s+", " ", " ".join(parts))


def page_count(data: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page\b", data))


def body(persona, **extra):
    res = evaluate(persona.facts)
    return {
        "facts": persona.facts.model_dump(mode="json"),
        "results": [r.model_dump(mode="json") for r in res.results],
        "documents": [d.model_dump(mode="json") for d in persona.documents],
        **extra,
    }


# ---------- appeal ----------


def test_appeal_jordan_has_computed_deadline_rule_and_blanks():
    res = client.post("/api/appeal", json=body(JORDAN, lang="en"))
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    text = pdf_text(res.content)
    assert "not an official DHS form" in text
    assert "fair hearing" in text
    assert "March 1, 2027" in text  # 2026-12-01 + 90 days
    assert "SNAP-STU-WORKSTUDY" in text
    assert "https://www.ecfr.gov" in text  # citation of the rule
    assert "College students are not eligible for SNAP" in text
    assert "Signature: ____" in text and "Case number: ____" in text
    assert "Jordan" not in text  # name is left for the person to write


def test_appeal_spanish():
    res = client.post("/api/appeal", json=body(JORDAN, lang="es"))
    text = pdf_text(res.content)
    assert "1 de marzo de 2027" in text
    assert "audiencia imparcial" in text
    assert "no es un formulario oficial del DHS" in text
    assert "Firma: ____" in text


def test_appeal_unknown_notice_date_has_no_invented_deadline():
    facts = Facts(programs=[Program.snap], enrolled_in_school=True, work_study=True)
    results = evaluate(facts).results
    req = ring2.Ring2Request(facts=facts, results=results)
    assert ring2.appeal_deadline(facts) == (None, None)
    d = ring2.build_appeal(req)
    assert d.deadline is None
    text = " ".join(t for _, t in d.blocks)
    assert "could not work out your deadline" in text
    assert not re.search(r"by (January|February|March|April|May) \d", text)


def test_appeal_deadline_comes_from_rules_code():
    f = Facts(programs=[Program.snap], snap_denied=True, snap_denial_date=date(2026, 12, 1))
    assert ring2.appeal_deadline(f) == (date(2027, 3, 1), date(2026, 12, 1))
    f = Facts(programs=[Program.snap], snap_denied=True, notice_date=date(2026, 12, 1))
    assert ring2.appeal_deadline(f)[0] == date(2027, 3, 1)
    # A Medicaid notice date alone gives no appeal deadline here
    f = Facts(programs=[Program.medicaid], notice_date=date(2027, 1, 8))
    assert ring2.appeal_deadline(f) == (None, None)


def test_appeal_preview_matches_pdf_and_flags_suggested():
    res = client.post("/api/appeal/preview", json=body(JORDAN))
    data = res.json()
    assert data["suggested"] is True and data["deadline"] == "2027-03-01"
    assert data["filename"].endswith(".pdf") and data["size_bytes"] > 1000
    texts = " ".join(t for _, t in data["blocks"])
    assert "SNAP-STU-WORKSTUDY" in texts
    no_notice = body(MARIA)
    no_notice["facts"]["notice_date"] = None
    assert client.post("/api/appeal/preview", json=no_notice).json()["suggested"] is False


# ---------- clinician letter ----------


@pytest.mark.parametrize(
    "lang,header",
    [
        ("en", "Draft letter for a clinician, not an official DHS form"),
        ("es", "Borrador de carta para un profesional de salud"),
    ],
)
def test_clinician_letter_one_page(lang, header):
    res = client.post("/api/clinician-letter", json=body(JAMES, lang=lang))
    assert res.status_code == 200
    assert page_count(res.content) == 1
    text = pdf_text(res.content)
    assert header in text
    assert "[ ]" in text
    assert text.count("____") >= 6  # signature, date and blanks


def test_clinician_letter_makes_no_dhs_claims_or_diagnoses():
    for lang in (Lang.en, Lang.es):
        d = ring2.build_clinician(ring2.Ring2Request(facts=Facts(), lang=lang))
        text = " ".join(t for _, t in d.blocks).lower()
        for banned in ("dhs accepts", "will accept", "dementia", "diabetes", "depression"):
            assert banned not in text


def test_clinician_suggested_only_with_health_facts():
    assert ring2.clinician_suggested(Facts(medically_frail=True), []) is True
    assert ring2.clinician_suggested(Facts(), []) is False


# ---------- bundle ----------

SENSITIVE = {
    "date_of_birth": "1999-04-02",
    "ssn": "123-45-6789",
    "account_number": "9988776655",
    "home_address": "12 Oak Street Altoona",
}


def bundle_body(redact: bool, include=None, indexes=None, lang="en"):
    b = body(MARIA, lang=lang, redact=redact)
    for d in b["documents"]:
        d["fields"].update(SENSITIVE)
    b["include"] = include or ["summary", "checklist", "documents"]
    if indexes is not None:
        b["document_indexes"] = indexes
    return b


def test_bundle_without_redaction_keeps_fields():
    res = client.post("/api/bundle", json=bundle_body(False))
    text = pdf_text(res.content)
    assert "9988776655" in text


def test_bundle_redaction_removes_unneeded_fields_and_lists_them():
    res = client.post("/api/bundle", json=bundle_body(True))
    assert res.status_code == 200
    text = pdf_text(res.content)
    for value in SENSITIVE.values():
        assert value not in text
    assert "Maria Delgado" not in text  # employee name is not a field the rules need
    assert "date of birth" in text and "account number" in text and "home address" in text
    assert "What was left out" in text
    assert "monthly hours estimate" in text  # fields the rules need are kept
    assert res.headers["content-disposition"].endswith('.pdf"')


def test_bundle_preview_lists_left_out_and_size():
    data = client.post("/api/bundle/preview", json=bundle_body(True)).json()
    assert any("date of birth" in x for x in data["left_out"])
    assert any("Rule by rule (not chosen)" in x for x in data["left_out"])
    assert data["filename"] == "coveragekeeper-proof-bundle.pdf"
    assert 0 < data["size_bytes"] < 500_000


def test_bundle_document_choice_and_sections():
    data = client.post(
        "/api/bundle/preview", json=bundle_body(False, include=["documents"], indexes=[0])
    ).json()
    assert sum("document not chosen" in x for x in data["left_out"]) == len(MARIA.documents) - 1
    full = client.post(
        "/api/bundle/preview",
        json=bundle_body(False, include=["summary", "rules", "checklist", "documents"]),
    ).json()
    assert not any("Rule by rule" in x for x in full["left_out"])


def test_bundle_appeal_included_only_when_suggested():
    jordan = body(JORDAN, include=["appeal", "clinician"])
    data = client.post("/api/bundle/preview", json=jordan).json()
    assert "Request for a fair hearing" in data["included"]
    assert any("Clinician letter" in x for x in data["left_out"])
    text = pdf_text(client.post("/api/bundle", json=jordan).content)
    assert "March 1, 2027" in text


def test_bundle_rejects_unknown_section():
    res = client.post("/api/bundle", json={**body(MARIA), "include": ["everything"]})
    assert res.status_code == 422


def test_pdfs_open_with_a_reader():
    pypdf = pytest.importorskip("pypdf")
    for path, b in (
        ("/api/appeal", body(JORDAN)),
        ("/api/clinician-letter", body(JAMES, lang="es")),
        ("/api/bundle", bundle_body(True)),
    ):
        reader = pypdf.PdfReader(io.BytesIO(client.post(path, json=b).content))
        assert len(reader.pages) >= 1
