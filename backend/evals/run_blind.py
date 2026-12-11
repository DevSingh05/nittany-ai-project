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

CASES = json.loads((Path(__file__).parent / "blind_scenarios.json").read_text())


def run() -> list[dict]:
    rows = []
    for c in CASES:
        resp = evaluate(Facts(**c["facts"]))
        result = next(r for r in resp.results if r.program.value == c["program"])
        fired = [h.rule_id for h in result.hits if h.met is True]
        rows.append({**c, "got": result.status.value, "fired": fired})
    return rows


def main() -> None:
    rows = run()
    ok = sum(r["got"] == r["expected"] for r in rows)
    print(f"## Blind held-out set: {ok}/{len(rows)} agree with the independent reader\n")
    print("| | Case | Program | Blind label | Engine | Rules met | Reader's reason |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        mark = "✅" if r["got"] == r["expected"] else "❌"
        print(
            f"| {mark} | `{r['id']}` | {r['program']} | {r['expected']} | {r['got']} | "
            f"{', '.join(r['fired']) or '-'} | {r['reason']} |"
        )


if __name__ == "__main__":
    main()
