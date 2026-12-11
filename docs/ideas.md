# Ideas

Three research agents looked into every domain on the [ideas page](https://nittanyai.psu.edu/programs/challenge/ideas-and-inspiration) on 2026-12-10. Each one checked the evidence, the data sources, the competition and the past winners. Together they produced 22 candidates. Scores run from 1 to 10 in this order: Impact / Novelty / 1-day build feasibility / MVP feasibility / Demo wow / Judge appeal.

## Shortlist

### 1. CoverageKeeper: a Medicaid and SNAP work-requirement navigator for Pennsylvania ⭐ recommended
**Pitch:** Photograph your DHS letter and your paystubs. CoverageKeeper tells you whether you're exempt or already compliant, then builds your proof packet before the renewal deadline.

- **Users:** About 700k PA Medicaid expansion adults and SNAP adults now under work rules. Penn State students are included: part-time enrollment counts, but students still have to report it. Navigators are the second user group: legal aid, FQHCs and Student Affairs.
- **Why now:** Up to 310,000 Pennsylvanians could lose coverage ([PHLP](https://www.phlp.org/en/news/historic-medicaid-cuts-coming-to-pennsylvania-310-000-could-lose-coverage)). The requirement starts Jan 1 2027 and PA enforces it from **July 1 2027**, so the April 15 pitch lands 11 weeks before people start losing coverage. Most losses are expected to come from paperwork. State AI pilots in LA, AZ and GA could verify income but **not exemptions** ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)), and that is the gap we fill. About 89k Pennsylvanians have already lost SNAP. GAO found that 59% of potentially eligible students don't receive SNAP ([GAO-24-107074](https://www.gao.gov/products/gao-24-107074)).
- **AI core:** Claude vision reads the documents. A **deterministic rules engine** covers PA's exemption categories, the 80 hr/month test and the $580/month income test. Claude interviews the user to find exemptions they don't know they have, explains the result in their language, and drafts the checklist, deadline calendar and evidence packet. The LLM never decides eligibility, so the logic is auditable, which holds up well in the March code review.
- **Prototype (12h):** Three personas go through upload → extract → finding → packet PDF: a gig worker, a caregiver and a PSU student. Add a Spanish toggle.
- **MVP:** Full versioned rules with citations, SMS renewal reminders, a navigator dashboard, and a 50-case evaluation set reviewed by legal aid. Pilot partners: PHLP, the Centre County CAO, Penn State Student Affairs and Lion's Pantry.
- **Risks:** Wrong advice can cost coverage. Mitigate with rules in code, citations and "confirm with DHS" framing. The documents are sensitive, so keep minimal retention and never auto-submit. The rules may still change.
- **Scores:** 9 / 7 / 8 / 8 / 7 / 9

### 2. TransferLens: predict how a course will transfer to Penn State from its syllabus
**Pitch:** Upload a syllabus from another school. TransferLens predicts the PSU code it will get (a direct equivalent or XFR elective credit), shows the evidence one learning outcome at a time, and builds the review packet.

- **Users:** Students transferring in from PA community colleges, PSU students taking summer courses at home, and later transfer evaluators.
- **Why:** Transfer students lose 37–43% of their credits ([GAO-17-574](https://www.gao.gov/products/gao-17-574)). At PSU, courses that aren't already listed go to department review as XFRPEN, and many come back as XFRGEN, which counts as credit but not toward the degree. PSU's own rule is that a course needs about **80% content overlap** to be a direct equivalent ([PSU](https://www.psu.edu/news/office-undergraduate-education/story/three-professors-combined-review-more-19000-transfer-courses)). That gives us an explainable rubric.
- **AI core:** Claude extracts learning outcomes from both courses, aligns them topic by topic, estimates the overlap against the 80% bar, predicts a code and explains the gaps.
- **Ground truth:** PSU's Transfer Credit Tool and PA TRAC hold thousands of courses that have already been evaluated. We can **report real accuracy numbers**, which few student AI projects can do.
- **Prototype (12h):** Three gateway courses (MATH 140, CHEM 110, CMPSC 131) and about 10 external syllabi with known outcomes. Show predicted vs. actual in the video.
- **MVP:** 50+ courses, about 5 community colleges, a published evaluation, and a "which summer course should I take" mode. Pilot with the transfer and change-of-campus offices.
- **Risks:** Scraping the TCT may be fragile. PSU may be wary of students seeing "predictions". Present it as packet prep that saves evaluators time.
- **Scores:** 8 / 7 / 8 / 8 / 7 / 9

### 3. SpreadSmart: a Manure Management Plan copilot and weekly "can I spread?" advisor
**Pitch:** A small livestock farmer clicks their fields on a map. SpreadSmart drafts the DEP Manure Management Plan with the required setbacks drawn in, then gives a weekly go/no-go on spreading.

- **Users:** Small PA dairy and livestock farms that aren't regulated as concentrated operations. That's most of the roughly 4,360 dairy farms. Conservation district technicians are the channel.
- **Why:** Every PA farm that applies manure must keep a Manure Management Plan, and farmers write it themselves from a long workbook that changed in 2024. PA missed its 2025 Chesapeake Bay nitrogen target ([EPA](https://www.epa.gov/newsreleases/epa-releases-evaluation-pennsylvanias-chesapeake-bay-restoration-plan)), and agriculture has to deliver 84–90% of the remaining cuts. Wisconsin and Minnesota run runoff-risk forecasts. PA's Penn State/NOAA forecaster was a research project, and we found no live public tool.
- **AI core:** Claude interviews the farmer and maps the answers onto the workbook. It reads a photographed farm map with vision. Rules plus the NWS forecast, frozen-ground status and SSURGO soil drainage produce the weekly verdict, which Claude explains.
- **Prototype (12h):** A Leaflet map with field polygons, auto-drawn 100-ft setbacks, soil lookup, a Claude-drafted plan PDF, and a card like "Don't spread on Field 3: 1.2 in. of rain Thursday, poorly drained, 150 ft from stream". It's December, so the winter-spreading angle is live right now.
- **MVP:** Full workbook coverage, a technician review queue, and SMS for low-tech farmers. Pilot with the Lancaster, Centre and Franklin conservation districts and Penn State's Nutrient Management Program.
- **Risks:** Regulatory correctness, so all outputs are "draft for review". The GIS work eats build time.
- **Scores:** 8 / 7 / 7 / 8 / 7 / 9

## Runners-up

| Idea | Domain | Scores | Why it didn't make the cut |
|---|---|---|---|
| LionLease / DepositBack: lease and deposit auditor for State College renters | Humanitarian / campus | 7/6/9/8/9/8 | Two agents landed on this independently, and it has the best demo. But generic apps already exist, and it follows the same document-audit pattern as ClaimShield. **Safest fallback for a 12-hour build.** |
| BMP Spotter: finds unreported farm conservation practices in aerial imagery | Environment | 8/9/7/7/9/8 | The most novel idea. Penn State estimates about 80% of practices go unreported. Claude's accuracy on NAIP tiles is untested, so it's too risky for tomorrow. Strong candidate for a later year or a pivot. |
| FullPlate: SNAP navigator for students | Education | 9/7/8/7/6/8 | Folded into CoverageKeeper. |
| Tickwise: post-tick-bite doxycycline decision support | Health | 7/5/7/6/8/7 | Crowded app market, plus FDA software-as-medical-device questions. |
| WellWise PA: well-water report explainer | Environment | 7/5/9/9/7/7 | Penn State already has its own DWIT tool. |
| CountyPulse, VisaGuard, RecoverPA, EchoMind, AidLens, AccessSTEM, LabScout, ZeroCost, ScholarSweep, RiffleCount, AMD Sentinel, HostMap, LeadLine | various | ≤ 46 total | Low novelty, data-access problems, or too heavy for 12 hours. |

## Notes for whichever idea we pick
- Keep decisions in code and use the LLM for extraction, interviews and explanation. Reviewers trust that design, and it's testable.
- Show a real accuracy number or ground-truth comparison in the video, even a small one.
- Name the Penn State and PA partner we'll do customer discovery with. Judges care about that.
