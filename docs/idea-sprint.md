# Idea sprint: problems that land with this panel

Issue #20. Research done Dec 10–11 2026 by agent:research. **This doesn't change tomorrow's submission: CoverageKeeper ships.** It's input for the MVP round (pivots are allowed: AdvIsor lost the prototype round and won; Surge pivoted twice and placed) and for how we tell the CoverageKeeper story.

## The brief
Start from a **documented problem with a real person behind it**, never from a solution. Then ask what the 2026 CrashAI team did well: give judges a concrete scene they can picture happening to someone they know. ("Imagine planning school bus routes with this.") The panel is PSU faculty and staff, domain experts, AI experts and industry people, so the scene works best when it's local and could plausibly be their own family.

## How ideas are scored (reproducible)
`python ml/idea_scoring/score.py` prints the table below. Total is **70**:
- **Official rubric, 50 points:** innovation, impact, UX & accessibility, ethics, feasibility; 10 each.
- **Winner pattern, 10 points:** 2 each for PA/PSU institutional data with a big number; a model judges can see working; a named partner we can reach; a problem judges have lived; an accuracy number against ground truth.
- **"Imagine if" moment, 10 points:** how vivid and *true* the scene is.

The scores are one reviewer's judgment, so treat 3–4 point gaps as ties. To disagree with a score, change the number in `score.py` and rerun.

| # | Idea | Innov | Impact | UX | Ethics | Feas | Rubric /50 | Pattern /10 | Imagine /10 | **Total /70** | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Flash-flood road crossings (small streams) | 9 | 8 | 7 | 7 | 5 | 36 | 10 | 10 | **56** | No PA tool; labels are the hard part |
| 2 | CoverageKeeper (built) | 6 | 9 | 7 | 8 | 8 | 38 | 6 | 8 | **52** | Built; 51/51 rules eval |
| 3 | TransferLens | 7 | 7 | 7 | 7 | 8 | 36 | 10 | 6 | **52** | Strong pattern fit, weaker emotion |
| 4 | Lead service line predictor, small PA systems | 6 | 8 | 6 | 7 | 8 | 35 | 8 | 8 | **51** | BlueConduit already offers a free estimator |
| 5 | Accessible routing around campus construction | 6 | 5 | 9 | 7 | 8 | 35 | 8 | 8 | **51** | Thin public evidence of the problem |
| 6 | School bus routing under driver shortage | 4 | 7 | 6 | 7 | 7 | 31 | 8 | 8 | **47** | Crowded: Edulog, Transfinder, Zum |
| 7 | Maternity-desert labor planning | 5 | 8 | 6 | 6 | 6 | 31 | 4 | 9 | **44** | Real crisis, weak AI fit |
| 8 | Rural EMS coverage planner | 6 | 8 | 6 | 6 | 4 | 30 | 4 | 9 | **43** | EMS call data hard to get |

## #1 Flash-flood risk at road crossings over small streams

**The problem.** In July 2023, a flash flood in Upper Makefield, Bucks County killed seven people, including two small children, on a road near a small creek ([WHYY](https://whyy.org/articles/bucks-county-pennsylvania-deadly-flash-flooding-one-year-anniversary/)). The NWS warning went out at 5:18 p.m. with 2–3 in. of rain already down, and victims were swept away around 5:30 ([Inquirer](https://www.inquirer.com/news/pennsylvania/bucks-county-flooding-missing-children-victims-climate-change-20230717.html)). A hydrologist noted that narrow streams overtop far faster than big rivers. Pennsylvania had **10 flood deaths in 2023, the most since 2011** (NWS, via [WHYY](https://whyy.org/articles/bucks-county-pennsylvania-deadly-flash-flooding-one-year-anniversary/)). Warnings cover counties and river gauges, but people die at a specific culvert or low road.

**The gap.** We found ML research on road flooding at Missouri DOT (Jan 2026 report trained on closure records; [ROSA P](https://rosap.ntl.bts.gov/view/dot/89400/dot_89400_DS1.pdf)) and in Dallas (Waze alerts plus a flood model). A PennDOT-funded Villanova study covers flood risk in District 6. **We found no live, crossing-level tool for Pennsylvania drivers or dispatchers.**

**AI core (the model you can see).** Join every PennDOT road segment to the streams it crosses. For each crossing, compute features: upstream drainage area and slope (USGS StreamStats), imperviousness (NLCD) and culvert/bridge data. Then, from the live NOAA MRMS radar rainfall, a model scores each crossing every few minutes. Claude turns the top-risk crossings into plain-language messages for a dispatcher or a driver, along the lines of "[Road] where it crosses [creek] is likely to flood in the next hour; use [detour]" (illustrative; the real crossings come from the backtest). **The model decides the risk; Claude only explains it.** That's the same split that makes CoverageKeeper auditable.

**Accuracy number (the CrashAI move).** Backtest on past storms. Score every crossing using only the rainfall that had fallen by 5:00 p.m. on July 15 2023, then compare with where roads actually flooded and closed. Report the hit rate and how many minutes ahead of the NWS warning it flagged them. **The hard part is labels:** historical closures are sparse and recorded by the day, as the MoDOT report also found. The MVP needs PennDOT closure logs, 511PA history, county 911 water-rescue calls, or a partner to provide them.

**Partners.** The **NWS State College forecast office** is on Penn State's campus. Penn State hydrology and civil engineering faculty. PEMA and county emergency management (Bucks, Centre). PennDOT District 2.

**Imagine if (true, and handled carefully):** *"On a July evening in 2023, a family on their way to a barbecue in Bucks County was caught by floodwater on a road beside a small creek. (Accounts differ on whether their car was driving through or trapped; don't say more than that.) The flood warning had gone out twelve minutes earlier, for the whole area. Imagine if the county dispatcher had seen that this exact crossing would flood first, an hour before the rain peaked."* **Don't use the victims' names or photos without the family's consent.** Tell the event, not the people.

**Risks.**
- A missed flood ("it said I was safe") is the worst failure. Frame the tool as a supplement to NWS warnings, with every alert ending in "Turn around, don't drown".
- Getting the data for the MVP is real work.
- The 12-hour build would be a single-county backtest, not live alerts.

## #2–#3 What we already have

- **CoverageKeeper** has the highest rubric score (38/50) and is built. It loses pattern points because there's no institutional dataset and judges haven't lived the problem. **Its "imagine" scene can get stronger for free:** the panel is faculty, so open with *their* student. *"Imagine one of your TAs, a part-time grad student, losing health coverage in July because nobody told her that half-time enrollment counts, and that she still has to report it."* That's true under PA's rules (see Priya in the submission doc). **Cheap edit to tomorrow's video script hook.**
- **TransferLens** is a perfect pattern fit, but the human scene ("a community college student loses a semester of credits") moves people less than floods or losing health coverage.

## The rest, briefly
- **Lead service lines.** Philadelphia had **436,341 lines of unknown material** in Oct 2024 ([PWD](https://water.phila.gov/drops/water-department-launches-new-map-of-service-line-materials-to-meet-new-federal-regulations/)). The LCRI rule needs replacement plans by **Nov 1 2027** and all lead lines out within 10 years. PA's version covers **2,911 water systems serving ~11M people** ([DEP proposed rule, Jun 2026](https://files.dep.state.pa.us/PublicParticipation/Public%20Participation%20Center/PubPartCenterPortalFiles/Environmental%20Quality%20Board/2026/Jun_9_2026/04a_7-576_Proposed_LCRI_RAF.pdf)). There's good ground truth from verified inventories. But **BlueConduit already ships a free ML estimator** ([WaterWorld](https://www.waterworld.com/drinking-water-treatment/distribution/press-release/14296225/blueconduit-launches-free-lead-service-line-count-replacement-cost-estimator)), and an earlier research agent rejected "LeadLine" for the same reason.
- **Campus accessibility during construction.** Judges see the construction every day, and it fits the Physical Plant award if that award returns. But the only public evidence we found is a report that ADA parking at football games moved more than two miles away ([New Mobility](https://newmobility.com/penn-state-parking-kerfuffle)). It needs customer discovery with Student Disability Resources first.
- **School buses.** Shortages are real: State College Area **consolidated five routes**, Baldwin-Whitehall cancelled classes, and 26% of administrators cut service ([School Bus Fleet](https://www.schoolbusfleet.com/articles/whats-driving-the-driver-shortage-in-2026)). But routing software is a mature market.
- **Maternity deserts.** **23 of 67 PA counties have no labor and delivery unit** ([WVIA / Center for Rural PA](https://www.wvia.org/news/local/2026-03-08/center-for-rural-pa-finds-states-maternity-health-desert-growing-as-23-counties-are-without-labor-and-delivery-hospital-units)), and Penn State's Office of Rural Health studies it. But AI doesn't fix a closed hospital, and the fit is weak.
- **Rural EMS.** 54 agencies lost from 2021 to 2024, and rural response times reach an hour ([CBS Pittsburgh](https://www.cbsnews.com/pittsburgh/news/pennsylvania-ems-operations-crisis-response-times)). The call data we'd need isn't public.

## Using sentiment honestly
Judges reward a story they feel, and they also include people who'll check it. The rules we follow:
1. **The scene must be true.** If it's a composite, say so ("someone like James").
2. **No real victims' names, faces or families** without consent.
3. **The number backs the feeling.** Every emotional beat is followed by a measured one: 51/51, the backtest hit rate, minutes ahead of the warning.
4. **Don't overclaim.** "Could have flagged this crossing 40 minutes earlier in a backtest" is a claim we can defend. "Would have saved them" isn't.

## Recommendation
1. **Tomorrow:** ship CoverageKeeper. Swap the video hook to the faculty's-own-student scene above. It's a 10-minute edit and it raises the "imagine" score.
2. **After Jan 6:** if the team wants a second idea or a pivot, **the flash-flood idea is the strongest candidate.** It has the best judge resonance and novelty, and the NWS office on campus. First step: email the NWS State College office and Bucks/Centre County EMA about closure and water-rescue records. Their answer decides whether it's feasible. Without labels it's a demo, not an MVP.
