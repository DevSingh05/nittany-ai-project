"""Score the rules engine on the blind held-out scenarios.

The 30 cases in blind_scenarios.json were written on Dec 11 2026 from the primary policy
sources by a reader that was not allowed to see the rules code, the other scenarios or
the tests. Nothing in the engine was changed to fit them before the first run.

    uv run python -m evals.run_blind
"""

import json
from pathlib import Path

from app.rules.engine import evaluate
from app.schemas import Facts

from .false_ok import count_false_ok, is_false_ok

CASES = json.loads((Path(__file__).parent / "blind_scenarios.json").read_text())

# Facts added to the engine after the blind set was written (issue #84). The blind reader could
# not set them, so they are unknown in every blind case. The labels and facts in
# blind_scenarios.json are never edited. `run(fill_new_facts=True)` is a second, clearly
# separate reading: it answers "no" to each new question, which is what the reader's reasons
# describe (a person with no other exemption), and takes household income to be the person's
# own earnings (the cases describe one adult).
NEW_FACTS_NO = (
    "domestic_violence_survivor",
    "receives_disability_benefits",
    "meeting_tanf_work_rules",
    "expects_return_to_work_60_days",
    "receives_snap",
    "snap_time_limited",
)


def _filled(facts: dict) -> dict:
    out = {**facts, **{k: False for k in NEW_FACTS_NO if k not in facts}}
    if "household_monthly_income" not in out and "monthly_earned_income" in out:
        out["household_monthly_income"] = out["monthly_earned_income"]
    return out


def run(fill_new_facts: bool = False) -> list[dict]:
    rows = []
    for c in CASES:
        resp = evaluate(Facts(**(_filled(c["facts"]) if fill_new_facts else c["facts"])))
        result = next(r for r in resp.results if r.program.value == c["program"])
        fired = [h.rule_id for h in result.hits if h.met is True]
        rows.append({**c, "got": result.status.value, "fired": fired})
    return rows


def false_ok(rows: list[dict]) -> int:
    return count_false_ok([(r["got"], r["expected"]) for r in rows])


def main() -> None:
    rows = run()
    filled = run(fill_new_facts=True)
    ok = sum(r["got"] == r["expected"] for r in rows)
    ok_filled = sum(r["got"] == r["expected"] for r in filled)
    print(f"## Blind held-out set: {ok}/{len(rows)} agree with the independent reader\n")
    print(
        f"False OK (engine says exempt or compliant, reader says otherwise): "
        f"**{false_ok(rows)}**\n"
    )
    print(
        f"With the facts added after the set was written answered \"no\" (see NEW_FACTS_NO): "
        f"{ok_filled}/{len(filled)} agree, false OK **{false_ok(filled)}**. The labels and the "
        "stored facts are unchanged.\n"
    )
    print(
        "| | Case | Program | Blind label | Engine | Engine, new facts \"no\" | Rules met | "
        "Reader's reason |"
    )
    print("|---|---|---|---|---|---|---|---|")
    for r, f in zip(rows, filled, strict=True):
        mark = "✅" if r["got"] == r["expected"] else "❌"
        flag = " **(false OK)**" if is_false_ok(r["got"], r["expected"]) else ""
        print(
            f"| {mark} | `{r['id']}` | {r['program']} | {r['expected']} | {r['got']}{flag} | "
            f"{f['got']} | {', '.join(r['fired']) or '-'} | {r['reason']} |"
        )


if __name__ == "__main__":
    main()
