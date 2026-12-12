"""Pin the blind held-out result so a rules change that moves it is noticed.

The labels and facts in evals/blind_scenarios.json are never edited. When the engine changes,
the numbers here change, with the reason written in docs/evaluation/blind-eval.md.
"""

from evals.run_blind import false_ok, run

# Rules 2026-12-12 (issue #84). The engine now reads facts that did not exist when the set was
# written, so they are unknown in every blind case and the engine asks instead of saying at_risk.
ASKS_ABOUT_NEW_FACTS = {
    # Medicaid: household income is unknown (42 CFR 435.552(f)(2)), as are TANF and SNAP receipt.
    "blind-02", "blind-03", "blind-05", "blind-07", "blind-10", "blind-12", "blind-13",
    # SNAP: the Handbook 536.2 exemptions (domestic violence, disability benefits, TANF work
    # rules, back at work in 60 days) have not been asked about.
    "blind-25", "blind-27", "blind-29",
}  # fmt: skip
# The reader called earning $217.50 a week "meeting the requirement"; the engine files it as an
# exemption (7 CFR 273.7(b)(1)(vii); SNAP Handbook 536.2 agrees: Qual Code 3). Same outcome.
LABELING_DIFFERENCE = {"blind-26"}


def test_blind_set_first_reading():
    rows = run()
    assert len(rows) == 30
    wrong = {r["id"] for r in rows if r["got"] != r["expected"]}
    assert wrong == ASKS_ABOUT_NEW_FACTS | LABELING_DIFFERENCE
    for r in rows:
        if r["id"] in ASKS_ABOUT_NEW_FACTS:
            assert (r["expected"], r["got"]) == ("at_risk", "needs_info")


def test_blind_set_with_new_facts_answered_no():
    rows = run(fill_new_facts=True)
    wrong = {r["id"] for r in rows if r["got"] != r["expected"]}
    assert wrong == LABELING_DIFFERENCE


def test_blind_14_now_agrees():
    # A disability is reported, nothing more: the reader said needs_info. The engine used to
    # say exempt (a false OK). It now asks which medically frail category fits.
    row = next(r for r in run() if r["id"] == "blind-14")
    assert row["expected"] == row["got"] == "needs_info"


def test_blind_set_has_no_false_ok():
    assert false_ok(run()) == 0
    assert false_ok(run(fill_new_facts=True)) == 0
