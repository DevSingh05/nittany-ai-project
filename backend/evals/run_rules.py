"""Score the rules engine against the labeled scenarios.

    uv run python -m evals.run_rules            # markdown report to stdout
    uv run python -m evals.run_rules --strict   # exit 1 on any mismatch
"""

import sys
from collections import Counter

from app.rules.engine import RULES, RULES_VERSION, evaluate
from app.schemas import Facts, Program

from .false_ok import is_false_ok
from .scenarios import CASES, Case


def run_case(case: Case) -> tuple[str, list[str]]:
    resp = evaluate(Facts(**case.facts()))
    result = next(r for r in resp.results if r.program == case.program)
    fired = [h.rule_id for h in result.hits if h.met is True]
    return result.status.value, fired


def false_ok() -> int:
    """Cases where the engine says exempt or compliant and our label says at_risk or needs_info."""
    return sum(is_false_ok(run_case(c)[0], c.expected.value) for c in CASES)


def report() -> tuple[str, int, int]:
    rows, wrong = [], 0
    fired_all: Counter[str] = Counter()
    for case in CASES:
        got, fired = run_case(case)
        fired_all.update(fired)
        ok = got == case.expected.value
        wrong += not ok
        rows.append(
            f"| {'✅' if ok else '❌'} | `{case.id}` | {case.expected.value} | {got} | "
            f"{', '.join(fired) or '-'} | {case.why} |"
        )

    total = len(CASES)
    all_rules = [r.rule_id for p in Program for r in RULES[p]]
    never = [r for r in all_rules if fired_all[r] == 0]
    lines = [
        f"## Rules engine: {total - wrong}/{total} scenarios correct",
        "",
        (
            f"Rules version `{RULES_VERSION}`. {len(all_rules) - len(never)} of "
            f"{len(all_rules)} rules fired at least once. The labels are our own (self-graded)."
        ),
        "",
        f"False OK (engine says exempt or compliant, label says otherwise): **{false_ok()}**",
        "",
        "| | Case | Expected | Engine | Rules met | Policy reason |",
        "|---|---|---|---|---|---|",
        *rows,
    ]
    if never:
        lines += ["", "Rules never met in this set: " + ", ".join(f"`{r}`" for r in never)]
    return "\n".join(lines), total, wrong


def main() -> None:
    text, _, wrong = report()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    print(text)
    if "--strict" in sys.argv and wrong:
        sys.exit(1)


if __name__ == "__main__":
    main()
