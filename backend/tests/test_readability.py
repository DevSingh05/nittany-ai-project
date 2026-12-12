"""The reading-level check scores body text, in both languages, and fails on new hard strings."""

import pytest

from app.ai import interview
from app.schemas import Lang
from app.services import packet, ring2, script
from evals import readability as r
from evals.readability import Item


@pytest.fixture(scope="module")
def items() -> list[Item]:
    return r.all_items()


# ---------- the measures ----------


def test_flesch_kincaid_on_a_sentence_counted_by_hand():
    # 6 words, 1 sentence, 6 syllables: 0.39*6 + 11.8*1 - 15.59
    assert r.flesch_kincaid(["The cat sat on the mat."]) == pytest.approx(-1.45)
    # 2 sentences, 9 words, 11 syllables (You meet the rule to-day. Keep your pa-pers safe.)
    two = r.flesch_kincaid(["You meet the rule today. Keep your papers safe."])
    assert two == pytest.approx(0.39 * 4.5 + 11.8 * 11 / 9 - 15.59)


def test_fernandez_huerta_on_a_sentence_counted_by_hand():
    # 4 words, 1 sentence, 6 syllables (el ga-to co-me pan): 206.84 - 1.02*4 - 60*1.5
    assert r.fernandez_huerta(["El gato come pan."]) == pytest.approx(112.76)


@pytest.mark.parametrize(
    ("word", "n"),
    [("que", 1), ("muy", 1), ("hoy", 1), ("día", 2), ("país", 2), ("trabajo", 3), ("cuidado", 3),
     ("guía", 2), ("ciudad", 2), ("aéreo", 4), ("información", 4), ("renovación", 4),
     ("elegible", 4), ("seguir", 2), ("y", 1)],
)  # fmt: skip
def test_spanish_syllables(word, n):
    assert r.syllables_es(word) == n


@pytest.mark.parametrize(
    ("word", "n"), [("the", 1), ("work", 1), ("hours", 1), ("rule", 1), ("income", 2),
                    ("renewal", 3), ("exemption", 3), ("disability", 5), ("rules", 1),
                    ("table", 2), ("worked", 1), ("wanted", 2), ("boxes", 2), ("people", 2),
                    ("while", 1), ("notice", 2), ("eligible", 4), ("Medicaid", 3)],
)  # fmt: skip
def test_english_syllables(word, n):
    assert r.syllables_en(word) == n


def test_numbers_placeholders_and_links_are_not_words():
    text = "Send {count} pay stubs by 12/28/2026 to www.example.gov or call 1-800-692-7462."
    assert r.words(text) == ["Send", "pay", "stubs", "by", "to", "or", "call"]
    assert r.sentences("Bring this: pay stubs. A letter!\nYour notice") == 4


# ---------- what is scored ----------


def test_labels_are_not_scored():
    """The old check counted button labels as sentences and reported about grade 1."""
    for label in ("Download packet", "Show more", "Next steps", "Add to calendar", "Yes"):
        assert not r.is_body(label)
    assert r.is_body("You meet the rule now, so keep your pay stubs somewhere safe.")


def test_only_body_text_is_scored(items):
    assert all(len(r.words(i.text)) >= r.MIN_WORDS for i in items)
    assert len({(i.lang, i.text) for i in items}) == len(items)  # no string counted twice


def test_backend_rule_text_and_frontend_copy_are_both_covered():
    items = r.backend_items() + r.frontend_items()  # before strings both sides carry are merged
    by_source = {s: {i.lang for i in items if i.source == s} for s in {i.source for i in items}}
    assert by_source["backend: rules"] == {Lang.en}  # rule explanations are English only today
    assert by_source["backend: explain"] == {Lang.en}
    for source in ("backend: script", "backend: packet", "backend: drafts", "backend: interview"):
        assert by_source[source] == {Lang.en, Lang.es}, source
    for rel in r.FRONTEND_COPY:
        assert by_source[rel] == {Lang.en, Lang.es}, rel
    assert sum(i.source == "backend: rules" for i in items) >= 50
    assert sum(i.source.startswith("frontend/") for i in items) >= 200


def test_language_guess_agrees_with_every_string_whose_language_is_known():
    tables = (
        script.SAY, script.T, packet.S, packet.STATUS_ADVICE, ring2.T, interview.QUESTIONS,
        interview.VARIANTS, interview.DONE, interview.DONE_UNKNOWN,
    )  # fmt: skip
    known = [(lang, s) for t in tables for lang, s in r._by_lang(t) if r.is_body(s)]
    assert len(known) >= 150
    assert [(lang, s) for lang, s in known if r.guess_lang(s) != lang] == []


def test_ts_strings_reads_literals_and_skips_comments():
    src = """
    // "not this"
    /* 'nor this' */
    const en = { a: "He said \\"hi\\" to me.", b: 'It\\'s fine', c: `Line one\\nLine two` };
    """
    assert r.ts_strings(src) == ['He said "hi" to me.', "It's fine", "Line one\nLine two"]


# ---------- the bars ----------


def test_a_hard_string_misses_the_bar_and_a_plain_one_meets_it():
    hard_en = Item("t", Lang.en, (
        "Notwithstanding the aforementioned determination, beneficiaries must substantiate "
        "documentation requirements immediately."
    ))  # fmt: skip
    plain_en = Item("t", Lang.en, "You meet the rule now, so keep your pay stubs in a safe place.")
    hard_es = Item("t", Lang.es, (
        "La determinación de elegibilidad correspondiente requiere documentación comprobatoria "
        "adicional inmediatamente."
    ))  # fmt: skip
    plain_es = Item("t", Lang.es, "Usted cumple la regla hoy, así que guarde sus talones de pago.")
    assert not r.score(hard_en).ok and r.score(plain_en).ok
    assert not r.score(hard_es).ok and r.score(plain_es).ok


def test_all_text_together_meets_the_bar_in_both_languages(items):
    """Spanish missed its bar (79.9 against 80) until the copy rewrite in issue #86."""
    en, es = r.corpus(items, Lang.en), r.corpus(items, Lang.es)
    assert en is not None and en <= r.EN_MAX_GRADE_CORPUS
    assert es is not None and es >= r.ES_MIN_SCORE_CORPUS


def test_backend_and_frontend_text_each_meet_the_bar_in_both_languages():
    for group in (r.backend_items(), r.frontend_items()):
        for lang in Lang:
            assert r.corpus_ok(r.corpus(group, lang), lang), (group[0].source, lang)


def test_no_new_string_misses_the_single_string_bar(items):
    """Known misses are listed in evals/readability_baseline.json.
    A string that is new or was edited and misses the bar fails here. Fix the wording, or if it
    really cannot be simpler, run `uv run python -m evals.run_readability --update-baseline`."""
    known = r.load_baseline()
    new = [
        (s.score, s.item.source, s.item.text)
        for s in r.failing(items)
        if (s.item.lang.value, s.item.text) not in known
    ]
    assert new == []
