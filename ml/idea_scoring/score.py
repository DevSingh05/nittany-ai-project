"""Score project ideas the way the Nittany AI judges do, plus the winner pattern.

    python ml/idea_scoring/score.py            # prints the ranked markdown table

Total = 80 points:
  * Official 2026-27 prototype rubric, 5 x 10 = 50 (Phase 2 page, read Dec 10 2026):
    innovation, impact, ux (UX & accessibility), ethics, feasibility.
  * Winner pattern, 5 checks x 2 = 10 (docs/research/winners-benchmark.md): real PA/PSU institutional
    data with a big number; a model judges can see working (not a chat box); a named partner we
    can reach; a problem judges have lived; an accuracy number against ground truth.
  * "Imagine if" moment, 0-10: how concrete a scene a judge can picture happening to someone they
    know (e.g. CrashAI's "imagine planning school bus routes with this"). The scene must be true.
  * Consumer pull, 0-10 (added Dec 11 after team feedback): would a person use it themselves,
    how often (weekly beats once in years), would they tell a friend, and can they get it without
    an institution buying it first. Consumer winners so far: PooPal, SlideSmart, SignLink.

Scores are one reviewer's judgment (agent:research) from the evidence in docs/research/idea-sprint.md.
Change a number here and rerun; the table in the doc should be regenerated, not hand-edited.
"""

from dataclasses import dataclass

PATTERN = ("pa_data", "visible_model", "partner", "judges_lived", "accuracy")


@dataclass(frozen=True)
class Idea:
    key: str
    name: str
    innovation: int
    impact: int
    ux: int
    ethics: int
    feasibility: int
    pattern: frozenset[str]
    imagine: int
    consumer: int
    note: str

    @property
    def rubric(self) -> int:
        return self.innovation + self.impact + self.ux + self.ethics + self.feasibility

    @property
    def total(self) -> int:
        return self.rubric + 2 * len(self.pattern) + self.imagine + self.consumer


def P(*checks: str) -> frozenset[str]:
    assert all(c in PATTERN for c in checks), checks
    return frozenset(checks)


IDEAS = [
    Idea("flood", "Flash-flood road crossings (small streams)", 9, 8, 7, 7, 5,
         P("pa_data", "visible_model", "partner", "judges_lived", "accuracy"), 10, 2,
         "Government buys it; a person needs it once in years"),
    Idea("coveragekeeper", "CoverageKeeper (built)", 6, 9, 7, 8, 8,
         P("visible_model", "partner", "accuracy"), 8, 5,
         "Built; 51/51 rules eval; used at each 6-month renewal"),
    Idea("transferlens", "TransferLens", 7, 7, 7, 7, 8,
         P("pa_data", "visible_model", "partner", "judges_lived", "accuracy"), 6, 6,
         "Strong pattern fit, weaker emotion"),
    Idea("lead", "Lead service line predictor, small PA systems", 6, 8, 6, 7, 8,
         P("pa_data", "visible_model", "partner", "accuracy"), 8, 3,
         "BlueConduit already offers a free estimator"),
    Idea("campus_access", "Accessible routing around campus construction", 6, 5, 9, 7, 8,
         P("pa_data", "visible_model", "partner", "judges_lived"), 8, 7,
         "Thin public evidence of the problem"),
    Idea("bus", "School bus routing under driver shortage", 4, 7, 6, 7, 7,
         P("visible_model", "partner", "judges_lived", "accuracy"), 8, 3,
         "Crowded: Edulog, Transfinder, Zum"),
    Idea("maternity", "Maternity-desert labor planning", 5, 8, 6, 6, 6,
         P("pa_data", "partner"), 9, 3,
         "Real crisis, weak AI fit"),
    Idea("ems", "Rural EMS coverage planner", 6, 8, 6, 6, 4,
         P("visible_model", "partner"), 9, 1,
         "EMS call data hard to get"),
    Idea("caregiver", "Paperwork co-pilot for adult children of aging parents", 5, 8, 7, 6, 8,
         P("visible_model", "judges_lived", "accuracy"), 9, 7,
         "Crowded: TendTo, CareCoordinate, Carefull, Helpful"),
    Idea("scam", "Family scam second-opinion for older parents", 4, 8, 7, 7, 8,
         P("visible_model", "judges_lived", "accuracy"), 9, 6,
         "Norton Genie does it free"),
    Idea("iep", "IEP / special-ed navigator for parents", 4, 7, 7, 6, 8,
         P("visible_model", "partner"), 9, 6,
         "Crowded: Expert IEP, IEP Compass, AiEP"),
]


def table() -> str:
    head = (
        "| # | Idea | Innov | Impact | UX | Ethics | Feas | Rubric /50 | Pattern /10 "
        "| Imagine /10 | Consumer /10 | **Total /80** | Note |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|"
    )
    rows = [
        f"| {i} | {d.name} | {d.innovation} | {d.impact} | {d.ux} | {d.ethics} | "
        f"{d.feasibility} | {d.rubric} | {2 * len(d.pattern)} | {d.imagine} | {d.consumer} | "
        f"**{d.total}** | {d.note} |"
        for i, d in enumerate(sorted(IDEAS, key=lambda d: -d.total), 1)
    ]
    return "\n".join([head, *rows])


if __name__ == "__main__":
    print(table())
