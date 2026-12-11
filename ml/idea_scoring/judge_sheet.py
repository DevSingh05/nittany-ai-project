"""Score every idea on the official judge sheet plus two extra metrics.

    python ml/idea_scoring/judge_sheet.py       # prints the ranked markdown table

Total = 70 points:
  * Judge sheet, 5 x 10 = 50 (docs/reference/NAIC_New_Judge_Sheet_Prototype.v2.pdf):
    innovation & technical merit, impact & relevance, UX & accessibility, ethics &
    responsibility, feasibility & implementation. For the 11 ideas already in score.py the five
    numbers are reused unchanged; the five newer ideas (from docs/ideas.md) are scored here.
  * Kids' emotional impact, 0-10 (added Dec 11): how strongly the problem touches children or
    young people, and how likely a judge is to feel it. 10 = a child is directly harmed or has
    something at stake; 5 = children are hurt indirectly (through a parent or family); 0 = none.
    This is judgment, not measured.
  * Novelty, 0-10, evidence-backed: scored from what we actually found, never from a feeling that
    "nobody does this". Anchors: 9-10 nothing comparable found and technically new; 7-8 only
    research prototypes or adjacent tools, with a documented gap; 4-6 several adjacent products;
    1-3 mature or free products already do it. `basis` says where the evidence came from:
      "searched"  = web search run Dec 11 2026 (sources in docs/idea-sprint-judge-sheet.md)
      "doc"       = a competitor named in docs/idea-sprint.md or docs/ideas.md, not re-checked
      "unchecked" = no evidence gathered; novelty is capped at 5 until someone searches.
"""

from dataclasses import dataclass, replace

from score import IDEAS as ORIGINAL

BASES = ("searched", "doc", "unchecked")


@dataclass(frozen=True)
class Scored:
    name: str
    innovation: int
    impact: int
    ux: int
    ethics: int
    feasibility: int
    kids: int
    novelty: int
    basis: str
    evidence: str
    description: str = ""

    def __post_init__(self):
        assert self.basis in BASES, self.basis
        if self.basis == "unchecked":
            assert self.novelty <= 5, f"{self.name}: unchecked novelty is capped at 5"

    @property
    def sheet(self) -> int:
        return self.innovation + self.impact + self.ux + self.ethics + self.feasibility

    @property
    def total(self) -> int:
        return self.sheet + self.kids + self.novelty


# One-line plain-English description of each idea, for the table.
DESCRIPTIONS = {
    "flood": "Warns drivers which small-stream road crossings are flooding or about to, using rain and stream data.",
    "coveragekeeper": "Photograph your DHS letter and paystubs; it says if you are exempt, compliant or at risk under PA Medicaid/SNAP work rules and builds your proof packet. Built.",
    "transferlens": "Upload another school's syllabus; it predicts the Penn State course code it will transfer as and shows the evidence.",
    "lead": "Predicts which homes in small PA water systems likely have lead service lines, to prioritize inspection and replacement.",
    "campus_access": "Wheelchair- and mobility-friendly walking routes around campus construction, kept current.",
    "bus": "Plans school bus routes that still work when drivers are short.",
    "maternity": "Helps plan labor and delivery staffing and transfers in rural areas with few maternity wards.",
    "ems": "Shows where rural ambulance coverage has gaps and how to reposition crews.",
    "caregiver": "Helps adult children handle the paperwork for an aging parent's care, benefits and bills.",
    "scam": "Lets a family check a suspicious call, text or email aimed at an older parent and get a second opinion.",
    "iep": "Helps parents understand and prepare for a child's special-education (IEP) process and rights.",
}

# key in score.py -> (kids, novelty, basis, evidence)
EXTRA = {
    "flood": (6, 5, "searched",
              "Real-time crossing-warning systems already run in Texas (BexarFlood, TranStar) and "
              "North Carolina; about a dozen states monitor roads. Small-stream coverage is thin in "
              "what we found, but we did not check Pennsylvania specifically."),
    "coveragekeeper": (5, 5, "searched",
                       "PA and Michigan already publish work-requirement screeners (not determinations); "
                       "six states plan AI for document handling, three for chat. We found none that "
                       "checks exemptions and builds a proof packet. Kids are affected through "
                       "parents' coverage; adults 19-64 are the ones regulated."),
    "transferlens": (2, 5, "searched",
                     "CourseWise (Berkeley + NASH) is piloting AI transfer equivalency on about 120 "
                     "campuses, aimed at institutions; a 2025 EDM paper does course-transfer "
                     "prediction. No student-facing syllabus predictor found."),
    "lead": (9, 4, "doc",
             "BlueConduit already offers a free estimator (docs/idea-sprint.md). Lead harms "
             "children's development, so the kids score is high."),
    "campus_access": (4, 3, "searched",
                      "Princeton, Berkeley, Virginia Tech, UMD, Duke and UW AccessMap already do "
                      "accessible or construction-aware routing; a UVA capstone adds user reports."),
    "bus": (7, 3, "doc", "Crowded: Edulog, Transfinder, Zum (docs/idea-sprint.md)."),
    "maternity": (8, 5, "unchecked", "No competitor search run. Capped at 5."),
    "ems": (5, 5, "unchecked", "No competitor search run. Capped at 5."),
    "caregiver": (3, 3, "doc", "Crowded: TendTo, CareCoordinate, Carefull, Helpful."),
    "scam": (1, 3, "doc", "Norton Genie does it free."),
    "iep": (10, 3, "doc", "Crowded: Expert IEP, IEP Compass, AiEP. A child's school support is "
                          "directly at stake."),
}

# Ideas from docs/ideas.md that score.py never covered. Judge-sheet numbers are one reviewer's
# reading of the 5 categories; change them here and rerun.
NEW = [
    Scored("SpreadSmart: manure plan + 'can I spread?' advisor", 6, 7, 6, 6, 5, 2, 4, "searched",
           "Wisconsin, Minnesota, Michigan and Ohio run runoff-risk forecasts and Wisconsin's "
           "SnapPlus plans for free. The docs claim PA has no live tool; we did not verify that."),
    Scored("LionLease / DepositBack: renter lease auditor", 4, 6, 8, 6, 8, 2, 3, "searched",
           "Many AI lease reviewers exist (LeaseLogic, RentGuard, Lease Decoder, LizWiz). No tool "
           "found that combines review, state deposit rules and recovery, but evidence is vendor "
           "listings."),
    Scored("BMP Spotter: unreported farm conservation practices from imagery", 8, 7, 5, 7, 3, 1, 7,
           "searched",
           "Research exists (Virginia Tech, Nov 2026, early stage; Illinois NAIP tillage CNN; "
           "Chesapeake Conservancy land cover). No product for unreported practices found. Ground "
           "truth is scarce, which is also the feasibility risk."),
    Scored("FullPlate: SNAP navigator for students", 4, 8, 7, 7, 8, 3, 4, "unchecked",
           "No competitor search run for student-specific SNAP help; capped at 5. docs/ideas.md "
           "says it was folded into CoverageKeeper. GAO found 59% of potentially eligible "
           "students don't receive SNAP (cited in docs/ideas.md, not re-checked).",
           "Helps college students find out if they qualify for SNAP (food assistance) and gathers what they need to apply."),
    Scored("Tickwise: post-tick-bite doxycycline decision aid", 4, 6, 7, 4, 6, 6, 3, "searched",
           "CDC and Ontario publish prescribing flowcharts; we found no app, but the docs call the "
           "app market crowded and note FDA software-as-a-medical-device risk."),
    Scored("WellWise PA: well-water report explainer", 4, 6, 7, 7, 8, 6, 3, "doc",
           "Penn State already has its own DWIT tool (docs/ideas.md)."),
]


NEW_DESC = {
    "SpreadSmart": "A small livestock farmer maps their fields; it drafts the state manure management plan with setbacks and gives a weekly go/no-go on spreading.",
    "LionLease": "Reads a State College renter's lease and move-out records, flags illegal terms and helps recover the security deposit.",
    "BMP Spotter": "Uses aerial imagery to find farm conservation practices that were installed but never reported.",
    "Tickwise": "Walks someone through a tick bite and says whether preventive doxycycline is worth discussing with a clinician.",
    "WellWise": "Explains a private well-water test report in plain language and what to do about it.",
}


# Names in the docs/ideas.md runner-up table with no description anywhere in the repo or its git
# history. Listed so nothing is dropped, but not scored: any number would be invented.
NAME_ONLY = ["CountyPulse", "VisaGuard", "RecoverPA", "EchoMind", "AidLens", "AccessSTEM",
             "LabScout", "ZeroCost", "ScholarSweep", "RiffleCount", "AMD Sentinel", "HostMap",
             "LeadLine"]


def all_scored() -> list[Scored]:
    out = []
    for d in ORIGINAL:
        kids, novelty, basis, evidence = EXTRA[d.key]
        out.append(Scored(d.name, d.innovation, d.impact, d.ux, d.ethics, d.feasibility,
                          kids, novelty, basis, evidence, DESCRIPTIONS[d.key]))
    for n in NEW:
        if not n.description:
            key = next(k for k in NEW_DESC if n.name.startswith(k))
            n = replace(n, description=NEW_DESC[key])
        out.append(n)
    return out


def table() -> str:
    head = (
        "| # | Idea | Description | Innov | Impact | UX | Ethics | Feas | Sheet /50 | Kids /10 | Novelty /10 "
        "| Novelty basis | **Total /70** |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|"
    )
    rows = [
        f"| {i} | {s.name} | {s.description} | {s.innovation} | {s.impact} | {s.ux} | {s.ethics} | {s.feasibility} "
        f"| {s.sheet} | {s.kids} | {s.novelty} | {s.basis} | **{s.total}** |"
        for i, s in enumerate(sorted(all_scored(), key=lambda s: (-s.total, s.name)), 1)
    ]
    start = len(rows)
    rows += [
        f"| {start + i} | {n} | _Name only. docs/ideas.md gives no description; total ≤46 of 60 on the original "
        f"six-score scale, not scored on this sheet._ | - | - | - | - | - | - | - | - | not scored | **-** |"
        for i, n in enumerate(NAME_ONLY, 1)
    ]
    return "\n".join([head, *rows])


if __name__ == "__main__":
    print(table())
