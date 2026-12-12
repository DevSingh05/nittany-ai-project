"""Builds a snapshot of every rule result for every demo persona plus boundary probes.

tests/golden/engine_snapshot.json pins the engine's answers so that a refactor (such as moving
constants into the state policy pack) cannot change one unnoticed. test_policy_pack.py compares
the engine against it.

A deliberate rules change has to regenerate the file and say why in the commit:

    uv run python -m tests.engine_snapshot

History: first taken before the policy pack existed. Regenerated Dec 12 2026 for rules version
2026-12-12 (issue #84: SNAP Handbook exemptions, household income, SNAP link, TANF, medically
frail). No demo persona's status changed. Two probes moved from Medicaid `exempt` to
`compliant` (80 and 128 hours with both programs selected): choosing to check SNAP no longer
counts as getting SNAP. Regenerated again for issue #86, which changed wording only:
`disclaimer`, `decision_note` (it now says "Checked by", and that DHS decides) and shorter
sentences in some rule explanations. No rule result changed: with the old `disclaimer` and
`decision_note` put back the engine reproduced all 29 old hashes, and after the explanation
edits only the `sha256` lines of the golden file moved. Regenerated once more for the definite
verdict wording: `decision_note` text, one veteran explanation sentence, and two additive fields
(`source_status` on each hit, `caveats` on each result). With the fields dropped and the old
text put back the engine reproduced all 29 old hashes. Only the `sha256` lines moved.
Issue #85 (time model) did not regenerate it: the new `timeline` field is left out of the hash,
and every status, deadline, missing fact, rule result and hash matched unchanged.
"""

import hashlib
import json
from datetime import date
from typing import Any

from app.demo.personas import PERSONAS
from app.rules.engine import evaluate
from app.schemas import Facts, Program

BOTH = [Program.medicaid, Program.snap]


def _merged(persona) -> Facts:
    data = persona.facts.model_dump()
    for doc in persona.documents:
        for key, value in doc.facts_update.model_dump(exclude_unset=True).items():
            if value is not None:
                data[key] = value
    data["programs"] = BOTH
    return Facts.model_validate(data)


def _probes() -> dict[str, Facts]:
    out: dict[str, Facts] = {}
    for age in (17, 18, 19, 49, 50, 64, 65):
        out[f"age-{age}"] = Facts(age=age, programs=BOTH, higher_education_student=True)
    for hours in (0, 79, 80, 128, 129, 130):
        out[f"hours-{hours}"] = Facts(
            age=30,
            programs=BOTH,
            monthly_work_hours=hours,
            monthly_volunteer_hours=0,
            monthly_job_training_hours=0,
            monthly_earned_income=0,
            enrolled_in_school=False,
        )
    for income in (579, 580, 935, 935.25, 936):
        out[f"income-{income}"] = Facts(
            age=30,
            programs=BOTH,
            monthly_work_hours=10,
            monthly_earned_income=income,
            enrolled_in_school=False,
        )
    for meals in (10, 11):
        out[f"meals-{meals}"] = Facts(
            age=20,
            programs=BOTH,
            higher_education_student=True,
            school_enrollment_level="full_time",
            meal_plan_meals_per_week=meals,
        )
    out["dates"] = Facts(
        age=30,
        programs=BOTH,
        notice_date=date(2027, 3, 1),
        renewal_date=date(2027, 9, 1),
        snap_denied=True,
        snap_denial_date=date(2027, 2, 1),
    )
    return out


def _summary(dump: dict[str, Any]) -> dict[str, Any]:
    """Readable per-rule view plus a hash of the whole response (text, citations, everything)."""
    digest = hashlib.sha256(json.dumps(dump, sort_keys=True).encode()).hexdigest()
    programs = {
        r["program"]: {
            "status": r["status"],
            "deadline": r["deadline"],
            "missing_facts": r["missing_facts"],
            "rules": {h["rule_id"]: h["met"] for h in r["hits"]},
        }
        for r in dump["results"]
    }
    return {"sha256": digest, "programs": programs}


def snapshot() -> dict[str, Any]:
    cases: dict[str, Facts] = {}
    for p in PERSONAS:
        cases[f"persona:{p.id}:base"] = p.facts
        cases[f"persona:{p.id}:merged"] = _merged(p)
    cases |= {f"probe:{k}": v for k, v in _probes().items()}
    out = {}
    for name, facts in cases.items():
        # `timeline` (issue #85) is left out of the hash on purpose: it adds dates and changes
        # no status, so the hashes taken before it still hold. tests/test_time_model.py pins it.
        dump = evaluate(facts).model_dump(
            mode="json", exclude={"unverified_fields": True, "results": {"__all__": {"timeline"}}}
        )
        out[name] = _summary(dump)
    return out


if __name__ == "__main__":
    from pathlib import Path

    target = Path(__file__).parent / "golden" / "engine_snapshot.json"
    target.write_text(json.dumps(snapshot(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {target}")
