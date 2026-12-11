"""Homeowner address lookup and request letter. Nothing is stored and nothing typed is logged.

    GET  /api/lcri/lookup?dataset=norfolk&q=<street address>&lang=en|es
    POST /api/lcri/letter   body {address, utility_name?, requester_role: "owner"|"renter", lang}

The lookup reads the real City of Norfolk inventory with a server-side SoQL query (data/lookup.py). It is not cached
on disk. This module makes no logging calls. The classification is the engine's worst-of-two-sides rule. For a line
that classifies as unknown the trained risk model adds an inspection tier and top factors (never a finding).
"""
from __future__ import annotations

import re
from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from ..data import lookup as data_lookup
from ..data import systems
from ..data.http import SourceUnreachable
from ..engine import classify_line
from ..engine import rules as engine_rules
from ..schemas import Inventory, Material, Provenance, WaterSystem
from . import adapters
from . import lookup_text as T

router = APIRouter()
Lang = Literal["en", "es"]
LETTER_RULE_IDS = ("LCRI-INV-BASELINE", "LCRI-INV-UNKNOWN")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


def _sides_basis(row: dict[str, Any]) -> list[str]:
    return [str(row.get(k) or "not stated") for k in ("utilsource", "custsource")]


def _plain_language(pub: Material, priv: Material, cls: Material, row: dict[str, Any], lang: str) -> str:
    predicted = any("predict" in s.lower() for s in _sides_basis(row))
    first = T.FIRST[lang].format(pub=T.SIDE[lang][pub.value], priv=T.SIDE[lang][priv.value],
                                 cls=T.CLASS_PHRASE[lang][cls.value])
    second = T.SECOND[lang][cls.value].format(basis=T.PREDICTED[lang] if predicted else "")
    return f"{first} {second}"


def _next_steps(cls: Material, dataset: dict[str, Any], lang: str) -> list[dict[str, str]]:
    urls = {**T.EPA_SOURCES, "dataset": dataset["portal_url"]}
    return [{"text": T.NEXT_STEPS[k][lang], "source_url": urls[T.NEXT_STEPS[k]["source"]]}
            for k in T.STEPS_BY_CLASS[cls.value]]


def _risk(line, dataset: dict[str, Any], lang: str) -> dict[str, Any] | None:
    inv = Inventory(system=WaterSystem(pws_id=dataset["pws_id"], name=dataset["publisher"], population_served=0,
                                       provenance=Provenance.PUBLIC_RECORD), lines=[line])
    scores = adapters.run_score(inv)
    if not scores:
        return None
    s = scores[0]
    return {"tier": s.tier.value, "tier_label": T.TIER_LABEL[lang][s.tier.value],
            "p_lead": round(s.p_lead, 3), "p_low": round(s.p_low, 3), "p_high": round(s.p_high, 3),
            "top_factors": [f.model_dump(mode="json") for f in s.top_factors],
            "caveat": s.caveat,
            "basis": "A ranking for inspection from a model trained on synthetic data only. It is not a finding "
                     "about this line, and only a physical inspection can establish the material."}


def _result(item: dict[str, Any], dataset: dict[str, Any], lang: str) -> dict[str, Any]:
    line, row = item["line"], item["row"]
    cls = classify_line(line)
    return {
        "line_id": line.line_id,
        "address": line.address,
        "public_side_material": line.utility_side.value,
        "private_side_material": line.customer_side.value,
        "classification": cls.value,
        "classification_label": T.LABEL[lang][cls.value],
        "lat": line.lat, "lon": line.lon,
        "risk": _risk(line, dataset, lang) if cls == Material.UNKNOWN else None,
        "plain_language": _plain_language(line.utility_side, line.customer_side, cls, row, lang),
        "next_steps": _next_steps(cls, dataset, lang),
        "basis": {"public_side": row.get("utilsource") or "not stated", "private_side": row.get("custsource") or "not stated",
                  "verified": line.verified},
    }


@router.get("/api/lcri/lookup")
def lookup(q: str | None = Query(None, min_length=3, max_length=data_lookup.MAX_QUERY_CHARS),
           dataset: str = Query("norfolk", max_length=60), lang: Lang = "en",
           line_id: str | None = Query(None, max_length=40)) -> dict:
    """Find service line records by street address in a real public inventory. Up to 10 matches.
    `line_id` instead of `q` returns the one record with that number (used by shared links)."""
    if q is None and line_id is None:
        raise HTTPException(422, "Give q (a street address) or line_id.")
    try:
        found = data_lookup.search_id(dataset, line_id) if line_id else data_lookup.search(dataset, q or "")
    except KeyError:
        raise HTTPException(404, "Unknown dataset. Use one listed at /api/lcri/datasets.") from None
    except data_lookup.BadQuery as e:
        raise HTTPException(422, str(e)) from None
    except SourceUnreachable:
        raise HTTPException(502, "The city's public inventory could not be reached, so nothing is shown. "
                                 "Nothing was substituted. Try again later.") from None
    ds = found["dataset"]
    results = [_result(i, ds, lang) for i in found["found"]]
    out: dict[str, Any] = {
        "dataset": ds["id"], "lang": lang, "count": len(results), "max_results": data_lookup.MAX_RESULTS,
        "results": results,
        "provenance": {
            "kind": Provenance.PUBLIC_RECORD.value, "dataset_title": ds["title"], "publisher": ds["publisher"],
            "source_url": ds["portal_url"], "api_url": ds["api_url"], "license": ds["license"],
            "fetched_at": systems.iso(found["fetched_at"]), "from_cache": False,
            "how_classified": "Worst of the two sides: lead, then galvanized needing replacement, then not known, then not lead.",
            "dataset_note": ds["note"],
            "risk_scores": "Only for lines whose material is not known. From a model trained on synthetic data, so treat as untested.",
            "stored": "Nothing you typed is stored or written to a log.",
        },
        "translation": None,
    }
    if lang == "es":
        out["translation"] = {"machine_drafted": True, "needs_native_review": True, "notice": T.TRANSLATION_NOTICE["es"]}
    if not results:
        out["note"] = {"en": "No record matched. Try the house number and street name only, as the City writes it, "
                             "for example 125 West Belvedere. A missing record does not mean there is no lead pipe.",
                       "es": "No se encontró ningún registro. Pruebe solo el número y el nombre de la calle como los escribe la "
                             "ciudad. Que no haya registro no significa que no haya una tubería de plomo."}[lang]
    return out


class LetterRequest(BaseModel):
    address: str = Field(min_length=3, max_length=200)
    utility_name: str | None = Field(default=None, max_length=120)
    requester_role: Literal["owner", "renter"]
    lang: Lang = "en"


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", _CONTROL.sub(" ", text)).strip()


@router.post("/api/lcri/letter")
def letter(req: LetterRequest) -> dict:
    """A polite request letter as plain text. The address is used to fill the text and is not stored or logged."""
    address = _clean(req.address)
    utility = _clean(req.utility_name) if req.utility_name else ""
    if len(address) < 3:
        raise HTTPException(422, "Give a street address.")
    rules = engine_rules.load_rules()
    cited = [r for r in rules.rules if r.rule_id in LETTER_RULE_IDS and r.verified]
    cites = [{"rule_id": r.rule_id, "title": r.title, "citation": r.citation, "source_url": r.source_url,
              "date_checked": r.date_checked.isoformat()} for r in cited]
    L = T.LETTER[req.lang]
    paras = [L["greeting_named"].format(utility=utility) if utility else L["greeting"],
             (L["intro_owner"] if req.requester_role == "owner" else L["intro_renter"]).format(address=address),
             L["ask"]]
    if cites:
        paras.append(L["cite"].format(cites=" and ".join(dict.fromkeys(c["citation"] for c in cites))))
    paras.append(L["record"])
    if req.requester_role == "renter":
        paras.append(L["renter_extra"])
    paras += [L["next"], L["thanks"], f"{L['closing']}\n{L['signature']}\n{L['contact']}"]
    out: dict[str, Any] = {"subject": L["subject"], "body": "\n\n".join(paras), "cites": cites, "lang": req.lang,
                           "translation": None}
    if req.lang == "es":
        out["translation"] = {"machine_drafted": True, "needs_native_review": True, "notice": T.TRANSLATION_NOTICE["es"]}
    return out
