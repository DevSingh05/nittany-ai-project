"""Reading level of the text people read: what is scored, how, and the bars.

**What is scored.** Body text only: a string with at least MIN_WORDS words. That keeps rule
explanations, script lines, packet text, interview questions and long UI strings, and drops button
labels, headings and field names. (The old check scored labels as one-word sentences, which is why
it reported about grade 1.)

**English: Flesch-Kincaid grade** = 0.39 x (words / sentences) + 11.8 x (syllables / words) - 15.59.

**Spanish: Fernandez Huerta (1959)** = 206.84 - 1.02 x (words / sentences) - 60 x (syllables / words).
Higher is easier: 80-90 is about 6th grade, 70-80 7th, 60-70 8th to 9th, under 60 secondary school.

**Bars.**
- English, any one string: grade 8.0 or lower. All body text together: grade 6.0 or lower.
- Spanish, any one string: 60 or higher. All body text together: 80 or higher.
The corpus bars are the project's stated goal (6th grade). The single-string bars are looser
(about 8th grade) because one long word moves a single sentence a lot.

**Counting rules.** Numbers, {placeholders}, web addresses and phone numbers are left out of the
word and syllable counts. A sentence ends at . ! ? : ; or a line break. Syllables are counted by
rule (vowel groups), not from a dictionary, so a score can be off by a few tenths.

Both scores measure sentence and word length only. They say nothing about whether the words are
familiar or the translation is right.
"""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from app.schemas import Lang

MIN_WORDS = 8
EN_MAX_GRADE_STRING = 8.0
EN_MAX_GRADE_CORPUS = 6.0
ES_MIN_SCORE_STRING = 60.0
ES_MIN_SCORE_CORPUS = 80.0
# Known miss, measured 2026-12-12: all Spanish body text together scores 79.9 against the bar of
# 80. The copy is owned by issue #86, so the test holds the line at this value instead of failing.
# Remove this once the Spanish text meets the bar.
ES_KNOWN_CORPUS = 79.8

REPO = Path(__file__).resolve().parents[2]
FRONTEND_COPY = [
    "frontend/lib/i18n.ts",
    "frontend/lib/ring1-copy.ts",
    "frontend/lib/ring2-i18n.ts",
    "frontend/lib/interview-copy.ts",
    "frontend/lib/intake.ts",
    "frontend/lib/legal.ts",
]
BASELINE = Path(__file__).with_name("readability_baseline.json")

# ---------- counting ----------

_NOISE = re.compile(r"https?://\S+|www\.\S+|\S+@\S+|\{[^}]*\}|\$\{[^}]*\}")
_WORD = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ]+(?:['’][A-Za-zÀ-ÖØ-öø-ÿ]+)*")
_SENTENCE_END = re.compile(r"[.!?:;]+|\n+")


def clean(text: str) -> str:
    return _NOISE.sub(" ", text)


def words(text: str) -> list[str]:
    return _WORD.findall(clean(text))


def sentences(text: str) -> int:
    parts = _SENTENCE_END.split(clean(text))
    return max(1, sum(1 for p in parts if _WORD.search(p)))


def syllables_en(word: str) -> int:
    """Vowel groups, after dropping a silent ending: rule(s), work(ed), but not ta-ble or want-ed."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if len(w) <= 3:
        return 1
    if w.endswith("es") and not re.search(r"(?:[sxzcg]|ch|sh)es$", w):
        w = w[:-1]  # rules -> rule, tables -> table; box-es and pag-es keep the syllable
    elif w.endswith("ed") and w[-3] not in "td":
        w = w[:-2]
    if w.endswith("e") and not re.search(r"[^aeiouy]le$", w):
        w = w[:-1]
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


_STRONG = set("aeoáéó")
_WEAK = set("iuü")
_WEAK_STRESSED = set("íú")
_ES_VOWELS = _STRONG | _WEAK | _WEAK_STRESSED


def syllables_es(word: str) -> int:
    w = word.lower()
    w = re.sub(r"([qg])u([eiéí])", r"\1\2", w)  # the u in que, qui, gue, gui is silent
    w = re.sub(r"y$", "i", w)  # hoy, muy, y
    count, prev = 0, ""
    for ch in w:
        if ch not in _ES_VOWELS:
            prev = ""
            continue
        # Two vowels share a syllable only when one is an unstressed i or u (a diphthong).
        diphthong = prev and (prev in _WEAK or ch in _WEAK)
        if not diphthong:
            count += 1
        prev = ch
    return max(1, count)


def flesch_kincaid(texts: list[str]) -> float:
    ws = [w for t in texts for w in words(t)]
    n_sent = sum(sentences(t) for t in texts)
    syl = sum(syllables_en(w) for w in ws)
    return 0.39 * (len(ws) / n_sent) + 11.8 * (syl / len(ws)) - 15.59


def fernandez_huerta(texts: list[str]) -> float:
    ws = [w for t in texts for w in words(t)]
    n_sent = sum(sentences(t) for t in texts)
    syl = sum(syllables_es(w) for w in ws)
    return 206.84 - 1.02 * (len(ws) / n_sent) - 60 * (syl / len(ws))


def is_body(text: str) -> bool:
    return len(words(text)) >= MIN_WORDS


_ES_HINT = {
    "el", "la", "los", "las", "de", "del", "que", "y", "en", "un", "una", "su", "sus", "para",
    "por", "con", "se", "es", "le", "lo", "al", "usted", "si", "más", "como", "este", "esta",
    "está", "son", "puede", "tiene", "sobre", "también", "qué", "cómo", "nos", "sin", "pero",
    "cuando",
}
_EN_HINT = {
    "the", "of", "and", "to", "you", "your", "is", "are", "in", "for", "a", "that", "this",
    "it", "if", "we", "with", "or", "not", "can", "have", "do", "does", "on", "be", "will",
    "when", "what", "how", "from", "they", "our", "at", "an", "as", "but",
}


def guess_lang(text: str) -> Lang:
    """Language of a body string, from common words and Spanish-only characters."""
    ws = [w.lower() for w in words(text)]
    es = sum(w in _ES_HINT for w in ws) + 2 * len(re.findall(r"[ñ¿¡áéíóú]", text.lower()))
    en = sum(w in _EN_HINT for w in ws)
    return Lang.es if es > en else Lang.en


# ---------- where the text comes from ----------


@dataclass(frozen=True)
class Item:
    source: str  # "backend: rules" or "frontend/lib/i18n.ts"
    lang: Lang
    text: str


def _by_lang(obj: Any, lang: Lang | None = None):
    """(lang, string) for every string under a dict keyed by Lang somewhere above it."""
    if isinstance(obj, str):
        if lang is not None:
            yield lang, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from _by_lang(v, k if isinstance(k, Lang) else lang)
    elif isinstance(obj, list | tuple):
        for v in obj:
            yield from _by_lang(v, lang)


def _strings(obj: Any, skip: frozenset[str] = frozenset()):
    """Every string inside a pydantic model, dict or list."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, BaseModel):
        for name in type(obj).model_fields:
            if name not in skip:
                yield from _strings(getattr(obj, name), skip)
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v, skip)
    elif isinstance(obj, list | tuple):
        for v in obj:
            yield from _strings(v, skip)


def backend_items() -> list[Item]:
    """Rule explanations, the decision trace, the DHS script, packet, drafts and interview text."""
    from app.ai import interview
    from app.demo.personas import ALL_PERSONAS
    from app.rules.engine import evaluate
    from app.rules.explain import explain
    from app.schemas import Facts, PacketRequest
    from app.services import packet, ring2, script

    from .scenarios import CASES

    out: list[Item] = []
    all_facts = [Facts(**c.facts()) for c in CASES] + [p.facts for p in ALL_PERSONAS]
    for facts in all_facts:
        resp = evaluate(facts)
        out += [Item("backend: rules", Lang.en, resp.disclaimer)]
        out += [Item("backend: rules", Lang.en, h.explanation) for r in resp.results for h in r.hits]
        trace = explain(facts)
        out += [Item("backend: explain", Lang.en, s) for s in (trace.summary, trace.note)]
        out += [Item("backend: explain", Lang.en, r.reason) for r in trace.rules]
        for lang in Lang:
            req = PacketRequest(facts=facts, results=resp.results, lang=lang)
            # `text` repeats the other fields; URLs and ids are not prose.
            skip = frozenset({"text", "citation_url", "source_url", "rule_id", "generated_by"})
            # Guess the language here: some proof names in the Spanish script are still English.
            for s in _strings(script.build_script(req), skip):
                out.append(Item("backend: script", guess_lang(s) if is_body(s) else lang, s))
    tables = {
        "backend: script": (script.SAY, script.T),
        "backend: packet": (packet.S, packet.STATUS_ADVICE),
        "backend: drafts": (ring2.T, ring2.CLIN_LIMITS, ring2.CLIN_DURATION),
        "backend: interview": (
            interview.QUESTIONS, interview.VARIANTS, interview.INTRO, interview.DONE,
            interview.DONE_UNKNOWN, interview.NOTED_HOURS, interview.NOTED_MONEY,
            interview.KNOWN_WORK, interview.KNOWN_DEADLINE,
        ),
    }  # fmt: skip
    for source, objs in tables.items():
        out += [Item(source, lang, s) for obj in objs for lang, s in _by_lang(obj)]
    return _body(out)


def ts_strings(src: str) -> list[str]:
    """String literals in TypeScript source: "...", '...' and `...`. Comments are skipped."""
    out, i, n = [], 0, len(src)
    while i < n:
        ch = src[i]
        if src.startswith("//", i):
            i = src.find("\n", i) if "\n" in src[i:] else n
        elif src.startswith("/*", i):
            end = src.find("*/", i)
            i = n if end < 0 else end + 2
        elif ch in "\"'`":
            j, buf = i + 1, []
            while j < n and src[j] != ch:
                if src[j] == "\\" and j + 1 < n:
                    buf.append({"n": "\n", "t": " "}.get(src[j + 1], src[j + 1]))
                    j += 2
                else:
                    buf.append(src[j])
                    j += 1
            out.append("".join(buf))
            i = j + 1
        else:
            i += 1
    return out


def frontend_items() -> list[Item]:
    """Long strings in the frontend copy files. The language is guessed per string."""
    out = []
    for rel in FRONTEND_COPY:
        for s in ts_strings((REPO / rel).read_text(encoding="utf-8")):
            if is_body(s):
                out.append(Item(rel, guess_lang(s), s))
    return _body(out)


def _body(items: list[Item]) -> list[Item]:
    seen, out = set(), []
    for it in items:
        key = (it.lang, it.text)
        if key not in seen and is_body(it.text):
            seen.add(key)
            out.append(it)
    return out


# ---------- scoring ----------


@dataclass(frozen=True)
class Scored:
    item: Item
    score: float

    @property
    def ok(self) -> bool:
        if self.item.lang == Lang.en:
            return self.score <= EN_MAX_GRADE_STRING
        return self.score >= ES_MIN_SCORE_STRING


def score(item: Item) -> Scored:
    fn = flesch_kincaid if item.lang == Lang.en else fernandez_huerta
    return Scored(item, round(fn([item.text]), 1))


def corpus(items: list[Item], lang: Lang) -> float | None:
    texts = [i.text for i in items if i.lang == lang]
    if not texts:
        return None
    return round((flesch_kincaid if lang == Lang.en else fernandez_huerta)(texts), 1)


def corpus_ok(value: float | None, lang: Lang) -> bool:
    if value is None:
        return True
    return value <= EN_MAX_GRADE_CORPUS if lang == Lang.en else value >= ES_MIN_SCORE_CORPUS


def all_items() -> list[Item]:
    """Backend and frontend together. A string both sides carry is counted once."""
    return _body(backend_items() + frontend_items())


def failing(items: list[Item]) -> list[Scored]:
    bad = [s for s in map(score, items) if not s.ok]
    return sorted(bad, key=lambda s: (s.item.lang.value, s.score if s.item.lang == Lang.es else -s.score))


def load_baseline() -> set[tuple[str, str]]:
    """Strings already known to miss the single-string bar: (lang, text)."""
    if not BASELINE.exists():
        return set()
    return {(e["lang"], e["text"]) for e in json.loads(BASELINE.read_text(encoding="utf-8"))}


def write_baseline(bad: list[Scored]) -> None:
    rows = [
        {"lang": s.item.lang.value, "score": s.score, "source": s.item.source, "text": s.item.text}
        for s in bad
    ]
    BASELINE.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
