# Idea sprint: problems that land with this panel

Issue #20. Research done Dec 10–11 2026 by agent:research. **This doesn't change tomorrow's submission: CoverageKeeper ships.** It's input for the MVP round (pivots are allowed: AdvIsor lost the prototype round and won; Surge pivoted twice and placed) and for how we tell the CoverageKeeper story.

> **Dec 11 update, after team feedback: "it's not a good enough consumer product."** That's correct, and the first version of the scorer had no consumer criterion. Flash-flood warnings are something a county buys, and one person needs them once in years. With consumer pull added (out of 80 now), **nothing clearly wins**: four ideas tie at 57–58. The consumer ideas I checked are real problems in crowded markets: caregiver paperwork (TendTo, CareCoordinate, Carefull, Helpful), scam checking (Norton Genie, free) and IEP help (Expert IEP, IEP Compass, AiEP). **Status: no recommended pivot yet.** Next round needs a decision on *which consumer* to build for (see the board).

## The brief
Start from a **documented problem with a real person behind it**, never from a solution. Then ask what the 2026 CrashAI team did well: give judges a concrete scene they can picture happening to someone they know. ("Imagine planning school bus routes with this.") The panel is PSU faculty and staff, domain experts, AI experts and industry people, so the scene works best when it's local and could plausibly be their own family.

## How ideas are scored (reproducible)
`python ml/idea_scoring/score.py` prints the table below. Total is **80**:
- **Official rubric, 50 points:** innovation, impact, UX & accessibility, ethics, feasibility; 10 each.
- **Winner pattern, 10 points:** 2 each for PA/PSU institutional data with a big number; a model judges can see working; a named partner we can reach; a problem judges have lived; an accuracy number against ground truth.
- **"Imagine if" moment, 10 points:** how vivid and *true* the scene is.
- **Consumer pull, 10 points (added Dec 11):** would a person use it themselves, weekly or once in years, tell a friend, get it without an institution buying it first.

The scores are one reviewer's judgment, so treat 3–4 point gaps as ties. To disagree with a score, change the number in `score.py` and rerun.

| # | Idea | Innov | Impact | UX | Ethics | Feas | Rubric /50 | Pattern /10 | Imagine /10 | Consumer /10 | **Total /80** | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Flash-flood road crossings (small streams) | 9 | 8 | 7 | 7 | 5 | 36 | 10 | 10 | 2 | **58** | Government buys it; a person needs it once in years |
| 2 | TransferLens | 7 | 7 | 7 | 7 | 8 | 36 | 10 | 6 | 6 | **58** | Strong pattern fit, weaker emotion |
| 3 | Accessible routing around campus construction | 6 | 5 | 9 | 7 | 8 | 35 | 8 | 8 | 7 | **58** | Thin public evidence of the problem |
| 4 | CoverageKeeper (built) | 6 | 9 | 7 | 8 | 8 | 38 | 6 | 8 | 5 | **57** | Built; 51/51 rules eval; used at each 6-month renewal |
| 5 | Paperwork co-pilot for adult children of aging parents | 5 | 8 | 7 | 6 | 8 | 34 | 6 | 9 | 7 | **56** | Crowded: TendTo, CareCoordinate, Carefull, Helpful |
| 6 | Family scam second-opinion for older parents | 4 | 8 | 7 | 7 | 8 | 34 | 6 | 9 | 6 | **55** | Norton Genie does it free |
| 7 | Lead service line predictor, small PA systems | 6 | 8 | 6 | 7 | 8 | 35 | 8 | 8 | 3 | **54** | BlueConduit already offers a free estimator |
| 8 | IEP / special-ed navigator for parents | 4 | 7 | 7 | 6 | 8 | 32 | 4 | 9 | 6 | **51** | Crowded: Expert IEP, IEP Compass, AiEP |
| 9 | School bus routing under driver shortage | 4 | 7 | 6 | 7 | 7 | 31 | 8 | 8 | 3 | **50** | Crowded: Edulog, Transfinder, Zum |
| 10 | Maternity-desert labor planning | 5 | 8 | 6 | 6 | 6 | 31 | 4 | 9 | 3 | **47** | Real crisis, weak AI fit |
| 11 | Rural EMS coverage planner | 6 | 8 | 6 | 6 | 4 | 30 | 4 | 9 | 1 | **44** | EMS call data hard to get |
