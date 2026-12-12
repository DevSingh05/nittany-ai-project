"""Score the rules engine on worked examples printed in DHS's own policy documents.

Each case in handbook_examples.json is an example from the PA DHS SNAP Handbook (chapters 514
and 536) or a DHS Policy Clarification, with the outcome DHS states. The facts were entered
from the example's text on Dec 12 2026; where the example leaves a fact out, the case says
what we assumed. DHS wrote the outcomes, but we (an AI agent on the team) translated each
example into facts, so this is closer to an outside check than our own scenarios and still not
a review by a caseworker or a lawyer. The examples are SNAP only: DHS has not published
worked Medicaid examples yet.

    uv run python -m evals.run_handbook            # markdown report to stdout
    uv run python -m evals.run_handbook --strict   # exit 1 on a disagreement that is not known
"""

import json
import sys
from pathlib import Path

from app.rules.engine import evaluate
from app.schemas import Facts

from .false_ok import count_false_ok, is_false_ok

CASES = json.loads((Path(__file__).parent / "handbook_examples.json").read_text(encoding="utf-8"))

# Disagreements we know about and have not fixed. See docs/evaluation/eval-results.md.
KNOWN_DISAGREEMENTS = {"hb-536.2-father-shared-custody"}


def run() -> list[dict]:
    rows = []
    for c in CASES:
        resp = evaluate(Facts(**c["facts"]))
        result = next(r for r in resp.results if r.program.value == c["program"])
        met = {h.rule_id: h.met for h in result.hits}
        got = result.status.value
        if "expected" in c:
            ok, want = got == c["expected"], c["expected"]
        else:
            want = ", ".join(f"{k}={v}" for k, v in c["expected_rule_met"].items())
            ok = all(met.get(k) is v for k, v in c["expected_rule_met"].items())
        fired = [k for k, v in met.items() if v is True]
        rows.append({**c, "got": got, "want": want, "ok": ok, "fired": fired})
    return rows


def false_ok(rows: list[dict]) -> int:
    return count_false_ok([(r["got"], r["expected"]) for r in rows if "expected" in r])


def main() -> None:
    rows = run()
    ok = sum(r["ok"] for r in rows)
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"## DHS worked examples: {ok}/{len(rows)} agree with the outcome DHS states\n")
    print(
        f"False OK (engine says exempt or compliant, DHS says otherwise): **{false_ok(rows)}**\n"
    )
    print("| | Case | DHS outcome | Expected | Engine | Rules met | Source and example |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        mark = "✅" if r["ok"] else "❌"
        flag = " **(false OK)**" if "expected" in r and is_false_ok(r["got"], r["expected"]) else ""
        print(
            f"| {mark} | `{r['id']}` | {r['dhs_outcome']} | {r['want']} | {r['got']}{flag} | "
            f"{', '.join(r['fired']) or '-'} | {r['source']}. {r['example']} |"
        )
    unexpected = {r["id"] for r in rows if not r["ok"]} - KNOWN_DISAGREEMENTS
    if "--strict" in sys.argv and unexpected:
        sys.exit(1)


if __name__ == "__main__":
    main()
