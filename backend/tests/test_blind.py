"""Pin the blind held-out result so a rules change that moves it is noticed."""

from evals.run_blind import run

# Disagreements on the first, untuned run (Dec 11 2026). Both are documented in
# docs/evaluation/blind-eval.md. Do not edit the engine to make these pass without a policy source.
KNOWN_DISAGREEMENTS = {"blind-14", "blind-26"}


def test_blind_set_matches_first_run():
    rows = run()
    assert len(rows) == 30
    wrong = {r["id"] for r in rows if r["got"] != r["expected"]}
    assert wrong == KNOWN_DISAGREEMENTS


def test_blind_disagreements_never_put_someone_at_risk_wrongly():
    for r in run():
        if r["got"] != r["expected"]:
            assert "at_risk" not in (r["got"], r["expected"])
