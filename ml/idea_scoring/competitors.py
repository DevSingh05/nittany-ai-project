"""Grade the 2026-27 gallery entries on the official judge sheet (5 x 10 = 50).

    python ml/idea_scoring/competitors.py        # prints the ranked markdown table

Rubric: docs/reference/NAIC_New_Judge_Sheet_Prototype.v2.pdf (innovation, impact, UX &
accessibility, ethics, feasibility).

Evidence rules, so the grades stay honest:
  * "README"  = the repo README was read on Dec 11 2026 (public repos only; nothing cloned or run).
  * "tagline" = only the one-line gallery description was available (no repo, a private repo,
                or an empty README). Each category is capped at 5, because a tagline can't show
                limits, privacy handling, accuracy or a working demo.
  * Scores are one reviewer's judgment from the text, not from running the products. Treat gaps
    of 3-4 points as ties. Self-reported numbers (e.g. accuracy) are not independently checked.
  * Our own entries are in OURS and are ranked with the rest. The reviewer is on our team, so
    discount them. Gaps of 3-4 points are ties.
"""

from dataclasses import dataclass

BASIS = ("README", "tagline")


@dataclass(frozen=True)
class Entry:
    name: str
    status: str  # Submitted | Draft
    repo: str  # public | private/none
    basis: str
    innovation: int
    impact: int
    ux: int
    ethics: int
    feasibility: int
    why: str

    def __post_init__(self):
        assert self.basis in BASIS
        if self.basis == "tagline":
            assert max(self.innovation, self.impact, self.ux, self.ethics, self.feasibility) <= 5, \
                f"{self.name}: tagline-only grades are capped at 5 per category"

    @property
    def total(self) -> int:
        return self.innovation + self.impact + self.ux + self.ethics + self.feasibility


E = Entry
ENTRIES = [
    E("Structural Drawing Intelligence (SDI)", "Submitted", "private (showcase repo public)", "README", 8, 8, 7, 7, 7,
      "Checks that beam sizes on plans match the schedule. Reports measured results on real drawings (57/57 labels, 0 false findings on 117 pages, per Rishit's board post), a film and a one-page summary. Code is private and the user group is narrow."),
    E("MycoScan", "Submitted", "public", "README", 7, 8, 7, 7, 8,
      "Penn State Mushroom Research Center initiative. ResNet-50 runs in the browser (images never leave the device), plus an open dataset and pest-management advice. Reports 98.7% test accuracy, but that is self-reported and for one species and one imaging setup."),
    E("Pikalo", "Submitted", "public", "README", 7, 7, 7, 8, 8,
      "Tax and money tutor for international students, with an IRS source on every answer, calculators in code, and unverifiable answers withheld. Same cited-answers design as ours, in a different domain. Has a quality baseline doc."),
    E("Seated", "Submitted", "public (README only; code private)", "README", 8, 7, 8, 8, 6,
      "Phone-camera form coach for wheelchair users and older adults. On-device pose tracking, a personal baseline and a fatigue detector. Strong accessibility and privacy story. Code is private, so none of it can be checked."),
    E("OrphanWell", "Draft", "public", "README", 8, 8, 6, 7, 7,
      "Finds old oil and gas wells missing from PA records, ranks them by risk, plans crew visits. Warren County pilot, CI, and a limits and ethics section. Draft, so it may not be submitted."),
    E("SKYFORK", "Submitted", "public", "README", 9, 6, 7, 8, 5,
      "Agentic AI for air traffic control, with a physics simulator that checks every plan. AI only advises, never controls. 4:23 video, README follows the rubric. Hard to validate safely."),
    E("Scene Stories", "Submitted", "public", "README", 6, 8, 7, 8, 6,
      "Parent-approved picture stories that prepare an autistic child for a place. Nothing reaches the child until a parent approves every page. Strong emotional pitch; relies on two outside AI APIs."),
    E("Campaign Academy", "Submitted", "public", "README", 8, 7, 7, 6, 6,
      "Students run a real election campaign inside a sourced case record and compare their result to the real one. Multi-agent simulation. Education use; the claim that it teaches better is not evidenced."),
    E("Pantry That Listens", "Draft", "public", "README", 6, 6, 7, 8, 7,
      "Sorts food-pantry visitors' written answers (English/Spanish) into actionable reasons, with a human review queue and a check that rejects any number not in the counts. 30 answers held out; no accuracy number yet."),
    E("Lylith", "Draft", "public", "README", 7, 6, 7, 6, 7,
      "Finds money small businesses leave on the table, on synthetic data with a known answer so accuracy is measurable. Heavily tested, live demo. Real-world data not shown."),
    E("SeeSay", "Submitted", "public", "README", 5, 8, 8, 6, 5,
      "Live picture captions for hard-of-hearing calls. Emotional pitch, but the pictures for its three example sentences are chosen in advance, so the AI is mostly mocked."),
    E("Digital Twin Security", "Submitted", "public", "README", 8, 6, 5, 6, 7,
      "Simulation testing for robots and autonomous vehicles, with a published benchmark of robot controllers. Reads as a company product, with a B2B user and little user-facing design."),
    E("Campus Compass (CampusX)", "Draft", "public", "README", 5, 6, 8, 6, 7,
      "Builds a student schedule from course notices and calendars, showing the source text for each item. Polished, works offline, English and Chinese. Planners are a crowded space."),
    E("NUA", "Draft", "public", "README", 6, 6, 7, 5, 5,
      "iOS voice interpreter between Korean and English that tries to keep tone and emotion. Built at HackPSU; last pushed Oct 25, so it looks stale."),
    E("Wavelength", "Draft", "public", "README", 7, 7, 5, 5, 4,
      "Hearing-assistance hardware: STM32 audio chip, two microphones, noise reduction, companion app and a local LLM. README admits a known audio-framing error. Hardware is hard to demo and ship."),
    E("PatchLoop", "Submitted", "public", "README", 6, 5, 5, 5, 7,
      "LLM agent that triages a Python stack trace, writes a fix and tests, and retries up to 3 times in a sandbox. Course project with a desktop GUI. Developer tooling with a narrow user."),
    E("Air Buddy", "Submitted", "public", "README", 8, 6, 4, 5, 5,
      "Risk model for small-plane pilots, with physics-style constraints built into a neural network. The README is a GPU-training build guide, so users and ethics are barely addressed."),
    E("EMS Forecast", "Draft", "public", "README", 4, 6, 6, 5, 4,
      "Forecasts 911 call volume per 6-hour block for Lebanon County, PA, to staff shifts. Trained on synthetic dispatch data, so the numbers show how the tool works, not real demand."),
    E("Sprout", "Submitted", "public", "tagline", 5, 5, 5, 4, 5,
      "AI money coach comparing accounts across 7 banks. Repo README is only a team workflow, so the product isn't described."),
    E("WonderPath", "Submitted", "private", "tagline", 4, 5, 5, 4, 4,
      "Curriculum-grounded learning beyond the classroom. Repo not public."),
    E("BuyLow AI", "Submitted", "private", "tagline", 3, 4, 5, 4, 5,
      "Tells you which site pays most for your phone. Repo not public."),
    E("414", "Draft", "none", "tagline", 3, 5, 4, 4, 4,
      "Timelines for grad-student projects and degrees. A real need, but no repo."),
    E("Edge AI Rover Platform", "Submitted", "private", "tagline", 5, 4, 3, 3, 4,
      "Vision-language-action model on an edge-computing rover. Repo not public."),
    E("c=US Agentic Control Plane", "Submitted", "private", "tagline", 5, 4, 3, 4, 3,
      "Control plane and kill switch for AI agents. Repo not public; description too thin to judge."),
    E("Charticulum", "Draft", "none", "tagline", 4, 4, 4, 4, 3,
      "Curriculum mapping. No repo."),
    E("Roomfolk", "Draft", "none", "tagline", 4, 3, 4, 4, 4,
      "Photo-to-used-furniture finder. No repo."),
    E("Aerofuel", "Draft", "none", "tagline", 4, 3, 4, 4, 3,
      "Hourly fueling coach for runners. No repo."),
    E("PactPocket", "Draft", "public (README is one line)", "tagline", 3, 4, 3, 3, 3,
      "A personal contract companion. The README has one line, so the product can't be judged."),
    E("Rovion", "Draft", "none", "tagline", 4, 4, 2, 3, 3,
      "Autonomous greenhouse climate control. Hardware; no repo."),
    E("General Purpose Scientific Intelligence", "Draft", "none", "tagline", 5, 3, 2, 3, 2,
      "A coding agent for scientific discovery. Very broad, no repo."),
]


# Our own entries, graded with the same sheet on Dec 11 2026. The reviewer is on our team, so
# discount these. CrosswalkCheck is a pitch only, so it follows the tagline cap.
OURS = [
    E("CoverageKeeper (ours)", "Submitted", "public", "README", 6, 8, 7, 8, 6,
      "Checks PA Medicaid and SNAP work rules from a user's documents with cited rules. Independent review on the board found no users yet and that the proof packet mostly solves the 2028 version of the problem."),
    E("LCRI-Ready (ours)", "Prototype", "public", "README", 6, 7, 6, 8, 6,
      "Lead service line compliance and inspection ranking with real Norfolk and PA data, a sourced rules engine, address check and request letter. On real Norfolk lines the model does not beat the oldest-first baseline. No partner or users yet."),
    E("CrosswalkCheck (ours, pitch only)", "Idea", "none", "tagline", 5, 5, 4, 5, 3,
      "Sidewalk and crosswalk accessibility from aerial imagery. Nothing is built and open research overlaps it."),
]


def ranked(include_ours: bool = True) -> list[Entry]:
    pool = ENTRIES + (OURS if include_ours else [])
    return sorted(pool, key=lambda e: (-e.total, e.name))


def table(limit: int | None = None) -> str:
    head = (
        "| # | Project | Status | Repo | Basis | Innov | Impact | UX | Ethics | Feas | **/50** | Why |\n"
        "|---|---|---|---|---|---|---|---|---|---|---|---|"
    )
    rows = [
        f"| {i} | {e.name} | {e.status} | {e.repo} | {e.basis} | {e.innovation} | {e.impact} | "
        f"{e.ux} | {e.ethics} | {e.feasibility} | **{e.total}** | {e.why} |"
        for i, e in enumerate(ranked()[:limit], 1)
    ]
    return "\n".join([head, *rows])


if __name__ == "__main__":
    print(table())
