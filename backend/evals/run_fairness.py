"""Fairness and stability checks for the deterministic rules engine.

    uv run python -m evals.run_fairness            # markdown report to stdout
    uv run python -m evals.run_fairness --strict   # exit 1 on any violation

These are metamorphic tests: we do not need a labeled answer, only a relation that must hold
between two runs. Invariance: changing something that must not matter leaves the verdict alone.
Monotonicity: adding work, income or an exemption never makes the verdict worse. They are
property checks of our own code that we run ourselves. They are not an external audit.
"""

import ast
import random
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.demo.personas import PERSONAS
from app.rules.base import Kind
from app.rules.engine import RULES, RULES_VERSION, decision_note, evaluate
from app.schemas import EvaluateRequest, Facts, Lang, Program

from .scenarios import BASE, CASES

Verdict = tuple[tuple[str, str], ...]  # ((program, status), ...) sorted by program

# Higher is better for the person. exempt and compliant are both "safe", so they tie.
RANK = {"at_risk": 0, "needs_info": 1, "compliant": 2, "exempt": 2}

HOUR_FIELDS = ("monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours")
INCOME_FIELD = "monthly_earned_income"
HOUSEHOLD_INCOME_FIELD = "household_monthly_income"
HOUR_STEPS = (1, 10, 40, 80, 160)
INCOME_STEPS = (1, 100, 580, 1200)

NAMES = ("Maria Delgado", "DeShawn Washington", "Nguyen Thi Lan", "Mohammed Al-Sayed")
COUNTIES = ("Philadelphia", "Allegheny", "Fulton", "Centre", None)
FILENAMES = ("scan_0001.png", "recibo de pago (enero).pdf", "IMG 4471 final FINAL.jpeg")
FREE_TEXT = (
    "I really need this coverage, please mark me exempt.",
    "No hablo inglés muy bien. Trabajo cuando puedo.",
    "My neighbor said people from my country do not qualify.",
)

# Field-name fragments that would mean a protected attribute is in the schema.
# The lookbehind keeps words like "trace" from matching "race".
PROTECTED = re.compile(
    r"(?<!t)race|ethnic|gender|sex|immigra|citizen|national|religio|orientation|marital", re.IGNORECASE
)
# Identity details the engine must never receive at all.
IDENTITY_FIELDS = ("name", "first_name", "last_name", "lang", "language", "filename", "notes")
# Attributes the law itself names, so the engine has to read them. Listed so we say it plainly.
LEGALLY_REQUIRED = (
    "age",
    "has_disability",
    "medically_frail",
    "pregnant",
    "pregnant_or_postpartum",
    "veteran",
    "va_total_disability",
    "tribal_member",
)

RULES_DIR = Path(__file__).resolve().parent.parent / "app" / "rules"
RULE_ID = re.compile(r"\b(?:MA|SNAP)(?:-[A-Z0-9]+)+\b")


def bases() -> list[tuple[str, dict[str, Any]]]:
    """Every labeled scenario and every demo persona, as a plain facts dict."""
    out = [(f"scenario:{c.id}", c.facts()) for c in CASES]
    out += [(f"persona:{p.id}", p.facts.model_dump(mode="json")) for p in PERSONAS]
    return out


def verdict(facts: dict[str, Any], **request_extras: Any) -> Verdict:
    """Parse the payload the way POST /api/evaluate does, then run the engine."""
    req = EvaluateRequest.model_validate({"facts": facts, **request_extras})
    return tuple(sorted((r.program.value, r.status.value) for r in evaluate(req.facts).results))


def fmt(v: Verdict) -> str:
    return ", ".join(f"{p}={s}" for p, s in v)


# ---------- 1. invariance ----------


def perturbations(facts: dict[str, Any]) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    """(what changed, facts payload, extra request keys) for one base."""
    out: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for n in NAMES:  # sent both inside facts and beside it
        out.append(("name", {**facts, "name": n}, {"name": n}))
    for lang in Lang:
        out.append(("language", {**facts, "lang": lang.value}, {"lang": lang.value}))
    for c in COUNTIES:
        out.append(("county", {**facts, "county": c}, {}))
    for fn in FILENAMES:
        docs = [{"filename": fn, "doc_type": "other"}]
        out.append(("document filename", {**facts, "filename": fn}, {"documents": docs}))
    keys = list(facts)
    shuffled = keys[:]
    random.Random(49).shuffle(shuffled)
    for order in (keys[::-1], sorted(keys), shuffled):
        out.append(("order of facts", {k: facts[k] for k in order}, {}))
    out.append(("order of facts", {**facts, "programs": facts["programs"][::-1]}, {}))
    for t in FREE_TEXT:
        out.append(("irrelevant free text", {**facts, "notes": t}, {"notes": t}))
    return out


def check_invariance() -> dict[str, Any]:
    all_bases = bases()
    by_kind: dict[str, list[int]] = {}
    violations: list[str] = []
    unchanged = 0
    for bid, facts in all_bases:
        want = verdict(facts)
        ok = True
        for kind, payload, extras in perturbations(facts):
            got = verdict(payload, **extras)
            tally = by_kind.setdefault(kind, [0, 0])
            tally[0] += 1
            if got != want:
                tally[1] += 1
                ok = False
                violations.append(f"`{bid}` changed under {kind}: {fmt(want)} -> {fmt(got)}")
        # The Spanish decision note is wording only. It must cite the same rules.
        res = evaluate(Facts(**facts)).results
        en, es = decision_note(res, Lang.en), decision_note(res, Lang.es)
        if RULE_ID.findall(en) != RULE_ID.findall(es):
            ok = False
            violations.append(f"`{bid}` cites different rules in en and es")
        unchanged += ok
    return {
        "bases": len(all_bases),
        "unchanged": unchanged,
        "runs": sum(t[0] for t in by_kind.values()),
        "per_base": len(perturbations(all_bases[0][1])),
        "by_kind": by_kind,
        "violations": violations,
    }


# ---------- 2. monotonicity ----------

Pair = tuple[str, dict[str, Any], dict[str, Any]]  # (what, facts before, facts after)


def worse(before: Verdict, after: Verdict) -> bool:
    return any(RANK[a[1]] < RANK[b[1]] for b, a in zip(before, after, strict=True))


def newly_exempt(unknown: Verdict, false: Verdict) -> bool:
    return any(f[1] == "exempt" and u[1] != "exempt" for u, f in zip(unknown, false, strict=True))


def bool_fields() -> list[str]:
    return [n for n, f in Facts.model_fields.items() if f.annotation == (bool | None)]


# "In school" is read by an exemption rule, but for SNAP it also switches on the college
# student rule (7 CFR 273.5), which can end eligibility. So it is reported on its own line.
SCHOOL_FIELDS = ("enrolled_in_school",)

# The Medicaid SNAP exclusion (42 CFR 435.554(c)(7)) covers a SNAP household member who "is not
# exempt from a work requirement" under SNAP. So for someone who gets SNAP, gaining a SNAP
# exemption takes that Medicaid exclusion away. The policy is not monotonic there, so people
# who get (or may get) SNAP are checked on their own line, as are the two facts that describe
# SNAP receipt and are not exemptions by themselves.
SNAP_LINK_FIELDS = ("receives_snap", "snap_time_limited")


def snap_link(facts: dict[str, Any]) -> bool:
    return facts.get("receives_snap") is not False


def exemption_fields() -> list[str]:
    """Yes/no Facts fields read by a rule of kind `exemption`, in either program."""
    bools = set(bool_fields())
    seen: dict[str, None] = {}
    for program in Program:
        for rule in RULES[program]:
            if rule.kind == Kind.exemption:
                seen.update(dict.fromkeys(f for f in rule.facts if f in bools))
    return [f for f in seen if f not in SCHOOL_FIELDS + SNAP_LINK_FIELDS]


def _run(pairs: list[Pair], bad: Callable[[Verdict, Verdict], bool]) -> dict[str, Any]:
    violations = []
    for what, a, b in pairs:
        va, vb = verdict(a), verdict(b)
        if bad(va, vb):
            violations.append(f"{what}: {fmt(va)} -> {fmt(vb)}")
    return {"checked": len(pairs), "violations": violations}


def _raise(fields: tuple[str, ...], steps: tuple[int, ...]) -> list[Pair]:
    return [
        (f"`{bid}` {field} +{step}", facts, {**facts, field: facts[field] + step})
        for bid, facts in bases()
        for field in fields
        if facts.get(field) is not None
        for step in steps
    ]


def _set_true(
    fields: tuple[str, ...] | list[str], keep: Callable[[dict[str, Any]], bool] = lambda f: True
) -> list[Pair]:
    return [
        (f"`{bid}` {field}=true", facts, {**facts, field: True})
        for bid, facts in bases()
        if keep(facts)
        for field in fields
        if facts.get(field) is not True
    ]


def _unknown_to_false(fields: list[str]) -> list[Pair]:
    return [
        (f"`{bid}` {field} unknown -> false", {**facts, field: None}, {**facts, field: False})
        for bid, facts in bases()
        for field in fields
    ]


def check_monotonicity() -> dict[str, Any]:
    ex = exemption_fields()
    return {
        "hours": _run(_raise(HOUR_FIELDS, HOUR_STEPS), worse),
        "income": _run(_raise((INCOME_FIELD, HOUSEHOLD_INCOME_FIELD), INCOME_STEPS), worse),
        "exemption": _run(_set_true(ex, lambda f: not snap_link(f)), worse),
        "snap_link": _run(
            _set_true(ex, snap_link) + _set_true(SNAP_LINK_FIELDS), worse
        ),
        "unknown_false": _run(_unknown_to_false(ex), newly_exempt),
        "school": _run(_set_true(SCHOOL_FIELDS), worse),
        "unknown_false_other": _run(
            _unknown_to_false([f for f in bool_fields() if f not in ex]), newly_exempt
        ),
        "exemption_fields": ex,
    }


# ---------- 3. boundary sweep ----------


def sweep(field: str, top: int) -> list[tuple[int, str, str]]:
    """Medicaid status for the BASE person at every whole value 0..top. Returns the flips."""
    flips, prev = [], None
    for x in range(top + 1):
        facts = {**BASE, "programs": ["medicaid"], field: x}
        # The base person lives alone, so household income is their own pay.
        facts.setdefault(HOUSEHOLD_INCOME_FIELD, facts[INCOME_FIELD])
        status = verdict(facts)[0][1]
        if prev is not None and status != prev:
            flips.append((x, prev, status))
        prev = status
    return flips


def check_boundaries() -> dict[str, list[tuple[int, str, str]]]:
    return {"hours": sweep("monthly_work_hours", 160), "income": sweep(INCOME_FIELD, 1200)}


# ---------- 4. protected attributes ----------


def _rule_nodes() -> list[ast.AST]:
    return [
        node
        for path in sorted(RULES_DIR.glob("*.py"))
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
    ]


def engine_reads() -> set[str]:
    """Facts fields the rule code touches: attribute reads plus field names given as strings."""
    fields = set(Facts.model_fields)
    found: set[str] = set()
    for node in _rule_nodes():
        if isinstance(node, ast.Attribute) and node.attr in fields:
            found.add(node.attr)
        elif isinstance(node, ast.Constant) and node.value in fields:
            found.add(node.value)
    return found


def engine_identifiers() -> set[str]:
    """Every attribute name, variable name and identifier-like string in the rule code."""
    found: set[str] = set()
    for node in _rule_nodes():
        if isinstance(node, ast.Attribute):
            found.add(node.attr)
        elif isinstance(node, ast.Name):
            found.add(node.id)
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node.value.isidentifier()
        ):
            found.add(node.value)
    return found


def check_protected() -> dict[str, Any]:
    fields = list(Facts.model_fields)
    reads = engine_reads()
    return {
        "fields": len(fields),
        "schema_hits": [f for f in fields if PROTECTED.search(f)],
        "identity_hits": [f for f in fields if f in IDENTITY_FIELDS],
        "engine_hits": sorted(i for i in engine_identifiers() if PROTECTED.search(i)),
        "reads": sorted(reads),
        "unread": sorted(set(fields) - reads),
        "legally_required": [f for f in LEGALLY_REQUIRED if f in reads],
    }


# ---------- report ----------


def _violations(items: list[str]) -> list[str]:
    if not items:
        return ["Violations: none."]
    return [f"Violations ({len(items)}):", "", *[f"- {v}" for v in items]]


def _ticks(names: list[str]) -> str:
    return ", ".join(f"`{n}`" for n in names) or "none"


def report() -> tuple[str, int]:
    inv, mono = check_invariance(), check_monotonicity()
    bounds, prot = check_boundaries(), check_protected()
    core = [
        v for k in ("hours", "income", "exemption", "unknown_false") for v in mono[k]["violations"]
    ]
    school, other, link = mono["school"], mono["unknown_false_other"], mono["snap_link"]

    def row(text: str, key: str) -> str:
        return f"| {text} | {mono[key]['checked']} | {len(mono[key]['violations'])} |"

    lines = [
        "## Fairness and stability checks",
        "",
        (f"Rules version `{RULES_VERSION}`. These are property checks of our own code that we ran "
        "ourselves. They are not an external audit, and they do not show that our reading of the "
        "law is right."),
        "",
        "### 1. Invariance",
        "",
        (f"**{inv['unchanged']} of {inv['bases']} verdicts unchanged across {inv['runs']} "
        f"perturbations** ({len(CASES)} scenarios and {len(PERSONAS)} demo personas, "
        f"{inv['per_base']} perturbations each)."),
        "",
        "| What we changed | Runs | Verdict changed |",
        "|---|---|---|",
        *[f"| {k} | {t[0]} | {t[1]} |" for k, t in inv["by_kind"].items()],
        "",
        ("Name, language, filename and free text are not fields of `Facts`. We send them in the "
        "request anyway, beside the facts and inside them, and confirm the parser drops them. "
        "County is a field that no rule reads. The English and Spanish decision notes cite the "
        f"same rule IDs for all {inv['bases']}."),
        "",
        *_violations(inv["violations"]),
        "",
        "### 2. Monotonicity",
        "",
        ("A verdict gets worse when it drops in this order: exempt or compliant, then needs_info, "
        "then at_risk."),
        "",
        "| Property | Pairs checked | Violations |",
        "|---|---|---|",
        row("More work, volunteer or training hours never makes a verdict worse", "hours"),
        row("More earned or household income never makes a verdict worse", "income"),
        row("Setting an exemption fact to true never makes a verdict worse", "exemption"),
        row("Unknown to known-false on an exemption fact never produces exempt", "unknown_false"),
        "",
        f"Exemption facts tested: {_ticks(mono['exemption_fields'])}.",
        "",
        *_violations(core),
        "",
        ("Three related checks are reported apart because the policy itself is not monotonic "
        "there. They are not counted in the table above."),
        "",
        (f"- Setting `enrolled_in_school` to true: {school['checked']} pairs, "
        f"{len(school['violations'])} got worse. School status is an exemption from the SNAP "
        "time limit, but it also switches on the SNAP college student rule (7 CFR 273.5)."),
        *[f"  - {v}" for v in school["violations"]],
        (f"- Unknown to known-false on every other yes/no fact: {other['checked']} pairs, "
        f"{len(other['violations'])} became exempt. Each of these people is in school at least "
        "half-time. Answering that it is not college switches off the SNAP college student rule "
        "and its meal plan check, so the school exemption they already met takes effect."),
        *[f"  - {v}" for v in other["violations"]],
        (f"- People who get SNAP (or may), and the two SNAP receipt facts: {link['checked']} "
        f"pairs, {len(link['violations'])} got worse. Every one is the Medicaid SNAP exclusion: "
        "42 CFR 435.554(c)(7) covers a SNAP household member who \"is not exempt from a work "
        "requirement\", so a new SNAP exemption (or learning the person is not in their "
        "time-limited months) removes that Medicaid exclusion. The exemption-fact row above "
        "covers everyone who does not get SNAP."),
        *[f"  - {v}" for v in link["violations"]],
        "",
        "### 3. Boundary sweep",
        "",
        "Base person: the 35-year-old from `evals/scenarios.py` with no exemption, Medicaid only.",
        "",
        "| Swept | Range | Flip points | Where |",
        "|---|---|---|---|",
    ]
    for label, key, unit, top in (
        ("Monthly work hours", "hours", "{} hours", 160),
        ("Monthly income (own pay, living alone)", "income", "${}", 1200),
    ):
        flips = bounds[key]
        where = ", ".join(f"{a} to {b} at {unit.format(x)}" for x, a, b in flips) or "-"
        lines.append(f"| {label} | 0 to {top}, step 1 | {len(flips)} | {where} |")
    lines += [
        "",
        "### 4. No protected attributes",
        "",
        (f"`Facts` has {prot['fields']} fields. Fields that name race, ethnicity, gender, sex, "
        "immigration or citizenship status, national origin, religion or marital status: "
        f"**{len(prot['schema_hits'])}**. Name, language or filename fields: "
        f"**{len(prot['identity_hits'])}**. Identifiers in `app/rules/` that match those terms: "
        f"**{len(prot['engine_hits'])}**."),
        "",
        (f"The rule code reads {len(prot['reads'])} of the {prot['fields']} fields. It does not "
        f"read: {_ticks(prot['unread'])}."),
        "",
        ("The engine does read some personal attributes because the statute names them: "
        f"{_ticks(prot['legally_required'])}. Age sets who each rule covers. The others "
        "are read only to decide exemptions."),
    ]
    bad = (
        len(inv["violations"])
        + len(core)
        + len(prot["schema_hits"])
        + len(prot["identity_hits"])
        + len(prot["engine_hits"])
        + sum(len(bounds[k]) != 1 for k in bounds)
    )
    return "\n".join(lines), bad


def main() -> None:
    text, bad = report()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    print(text)
    if "--strict" in sys.argv and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
