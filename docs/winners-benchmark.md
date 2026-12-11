# Past winners and what the judges reward

Research done 2026-12-10. Sources: Penn State News, the College of Engineering, Schreyer and IST posts, team LinkedIn posts (self-reported), and the Alliance's public GitHub org ([github.com/NittanyAiAlliance](https://github.com/NittanyAiAlliance)). The rubric, the Phase 2 page, the Prizes page, the 2026 results page and the IST "More Than a Model" feature were read directly in a browser on Dec 10. The winners' Devpost entries are private; the 2026 gallery shows only 5 projects, none of which placed.

## Results, 2024–2026

| Year | Place | Team | What it is | Notes |
|---|---|---|---|---|
| 2026 | 1st $5.5k | **CrashAI** | Roadway safety platform. Predicts crash risk and recommends interventions. | **110,813 PA crash records across 8 PennDOT datasets.** Explainable ML for crash severity, plus an AI agent that answers from PennDOT manuals. Lets users compare fixes by cost and effectiveness. *Started with conversations with PennDOT.* Also won the Cocoziello award ($3.5k, real estate / built environment) and the Office of Physical Plant award ($3.5k), so **$12.5k total**. Team of 3 Schreyer CS/econ students. |
| 2026 | 2nd $3.5k | **SignLink** | Real-time ASL-to-text as a virtual camera for Zoom, or as a standalone app | **Solo team.** MediaPipe landmarks feed a **Temporal Vision Transformer trained on a custom dataset she recorded herself**. Framed around ER and doctor visits. [Repo](https://github.com/NittanyAiAlliance/2026-SignLink) |
| 2026 | 3rd $2.5k | **MatchMyLab** | Fair, conflict-free TA scheduling | A campus problem PSU staff live with. Also took Physical Plant 2nd ($1.5k). Two of its members were the 2025 SIGNUM team, so they came back for a second year. |
| 2026 | 4th $2k | **Surge** | Generates a website for a local business from Google Places data, using Claude | **Pivoted twice**: event calendars, then AI-search visibility, then site generator. Very polished product: Stripe, Supabase, pgvector, Vercel deploy, per-industry prompts. [Repo](https://github.com/NittanyAiAlliance/26-Surge-Web-Public) |
| 2026 | 5th $2k | **ClaimShield** | Audits clinical notes against Medicare standards, flags billing errors, drafts appeal letters | LLM document audit. Started as a hackathon project. 3 CSE grad students. |
| 2025 | 1st $5.5k | **PooPal** | Private, automated stool monitoring | Health plus hardware. Also got a PIT-UN grant ($3.75k). |
| 2025 | 2nd $3.5k | SlideSmart | Turns lecture slides and PDFs into study guides | PIT-UN grant + Invent Penn State award ($3k) |
| 2025 | 3rd $2.5k | Prognosis | Predicts dengue outbreaks from satellite, weather and cloud data | PIT-UN grant |
| 2025 | 4th/5th | EDUAI, AcademIc Compass | Personal learning assistant; helps undecided students pick a major | Campus / education |
| 2024 | 1st (tie) $5k | **AdvIsor** | Degree-completion planner to graduate on time and spend less | **Did not win the prototype round** and came back to win the final |
| 2024 | 1st (tie) $5k | **bioWatch** | Computer vision to track invasive insects, plus a pest LLM chatbot | Grew out of a Penn State research lab (INSECT NET, Ag & Bio Engineering) |
| 2024 | 3rd–5th | Kinderverse, TasteMate, CARL | Kids' stories, recipes, a TA bot | GeoEd geography award went to Project Green Thumb |

Funnel in 2026: **40 prototypes, 15 advanced (38%), 10 pitched, 5 placed.** 28 judges at the pitch: industry people (e.g. Microsoft's security CTO) and PSU faculty and staff. Keynote was a venture studio founder. Award sponsor: Cranium AI.

## What wins

1. **Real data from a Pennsylvania or Penn State institution, with a big number attached.** CrashAI had "110,813 records, 8 PennDOT datasets", bioWatch came out of a PSU lab, Prognosis used satellite data. Judges trust scale they can check.
2. **The AI is a model you can see, not just a chat box.** The top two in 2026 trained or ran real ML (explainable severity models; a temporal ViT on their own data). The pure LLM-wrapper products placed 4th and 5th. The rubric's first category is *Innovation & Technical Merit*: "novel use of AI", "underlying model robust, accurate, efficient".
3. **A named institutional customer you've actually spoken to.** The Alliance's own line about CrashAI was "a great AI project starts with a real problem, not just a model." It started with PennDOT conversations.
4. **Problems the judges have personally lived with.** PSU faculty and staff are on the panel. TA scheduling, degree planning, study tools and choosing a major all placed. Judges score what they recognize.
5. **Sponsor awards can be worth more than placing.** CrashAI won $7k of its $12.5k from sponsor awards. 2026's sponsor awards were Cocoziello (real estate / built environment) and Physical Plant (campus facilities and sustainability). 2025's were PIT-UN (public-interest tech), given to 4 teams, and Invent Penn State. **Frame the idea to qualify for at least one.**
6. **Health appears every year** (PooPal, Prognosis, SIGNUM, ClaimShield), and so do education and campus problems.
7. **Losing a round doesn't end you, and pivots are allowed.** AdvIsor lost the prototype round and won the final. Surge pivoted twice. MatchMyLab's team came back after a 2025 run.
8. **A live demo beats a description.** Real-time ASL captions and a statewide crash map both show something happening on screen.

## 2026–27 prototype rubric (verified in a browser, Dec 10, from the [Phase 2 page](https://nittanyai.psu.edu/programs/challenge/challenge-phases/phase-2-prototype-design-and-presentation))

Five categories, **10 points each, 50 total**. Judges are a mix of domain experts, AI/ML technical experts, industry representatives, and Penn State staff and decision makers.

| Category | What they ask |
|---|---|
| Innovation & Technical Merit | Is AI essential and used meaningfully? Is the approach creative and technically strong? Is the model a good fit? **Has the team identified limitations (errors, bias, gaps in data) and said how it would handle them?** |
| Impact & Relevance | Does it solve a real problem with a clear user need? **Is there evidence: user interviews, survey results, a small pilot, or published research?** Is it new or better than what exists? Could it reach more people or other settings? |
| User Experience & Accessibility | Is it easy to use? **Is it accessible, including to people with disabilities?** Does it account for cultural, economic and demographic differences? **Is there a plan to gather user feedback?** |
| Ethical Considerations | Does it protect privacy? Does it address fairness and transparency (how and why it produces results)? Is there a plan for misuse and unintended consequences? Does it consider broader effects on society? |
| Feasibility & Implementation | Could it work in the real world? Is there a path to use? ("does not have to mean starting a company") **What would it take to keep it running: cost, data, tools, people's time?** What obstacles exist: infrastructure, privacy rules, policies? |

Direct guidance from the page: *"if you are using a large language model, your team will score higher if you demonstrate how it is being used."* Production value of the video is **not** scored.

**Submission:** a YouTube link to a video **≤5 minutes** (intent, goals, impact, working functionality), plus five fields: Team info, Problem/Opportunity, MVP Use Case, Data availability, Technology. **No word limits are stated this year.** The 300/350-word limits were on last year's Devpost. No code is required.

**⚠️ After submission:** *"Panelists will review the video overviews and completed form information and provide teams the opportunity to answer in an online discussion group. Teams will be responsible for responding to all questions posed by reviewers within a set period."* Someone has to watch the portal between Dec 11 and Jan 6.

The older [Prototype & MVP rubric PDF](https://nittanyai.psu.edu/assets/uploads/documents/NAIC-prototype-MVP-rubric.pdf) has the same five categories, so the MVP round will likely score on them too.

## How CrashAI actually won ([IST iConnect, "More Than a Model"](https://ist.psu.edu/iconnect/summer-2026/more-than-a-model))
- Havre **competed in 2025 first**. For 2026 the team "took their time brainstorming and exploring multiple ideas."
- Their PennDOT access came from **Havre's internship**, and they were **"meeting regularly"** with PennDOT. That is customer discovery in practice: they showed up prepared with the latest features.
- The team crossed colleges: IST + Smeal (business), Engineering + Liberal Arts.
- Andy Tang's advice was not to focus only on the model, but to tie the technical work to a real problem and a clear use case.
- Propflow AI (didn't place) regretted starting customer discovery *after* building: "begin exploring your problem space as soon as possible."
- The Alliance says 30–40% of participants are non-technical, and the strongest teams mix both.

Sponsor awards (Cocoziello, Physical Plant, PIT-UN) are **not listed** on this year's Prizes page, so don't count on them. Prize money: 15 × $300 for the prototype, 10 × $500 for the MVP, and $5.5k/$3.5k/$2.5k/$2k/$2k at the pitch. Extra "continued MVP development" funding is possible with a partner organization such as a nonprofit.

## Our shortlist measured against this

| | Real institutional data + number | Visible model | Named customer | Judges have lived it | Sponsor fit | Past-winner match |
|---|---|---|---|---|---|---|
| **TransferLens** | ✅ PSU Transfer Credit Tool + PA TRAC, with a **real accuracy number** | ✅ outcome alignment + overlap score vs. the 80% bar | ✅ PSU transfer office / Undergrad Ed | ✅✅ faculty do these reviews by hand (3 professors reviewed 19,000+ courses) | Invent PSU, possibly PIT-UN | AdvIsor (1st), MatchMyLab (3rd) |
| **CoverageKeeper** | ⚠️ rules are public, but no dataset to report accuracy on | ⚠️ mostly LLM + rules | ✅ PHLP, CAO, Student Affairs | ❌ judges have never applied for Medicaid | ✅ PIT-UN (public interest) | ClaimShield (5th): same document-audit pattern |
| **SpreadSmart** | ✅ NWS, SSURGO, DEP | ✅ geospatial risk rules + map | ✅ conservation districts | ⚠️ ag faculty only | GeoEd-type award | bioWatch, CrashAI (state data + map) |
| LionLease | ⚠️ | ❌ LLM document audit | ⚠️ | ✅ every judge rented in State College once | ✅ **Cocoziello (real estate)** | ClaimShield pattern |

**Read:** TransferLens is the closest match to the winner pattern on paper. **But CoverageKeeper is already built** (branch `coveragekeeper/prototype`), and the prototype is due in under a day, so **we ship CoverageKeeper.** We then close its gaps against the pattern (below). TransferLens stays an option to pivot to after the prototype round; AdvIsor and Surge both show pivots are survivable. Avoid anything about transportation or crashes: CrashAI owns that ground.

### Gaps in `docs/submission/prototype-documentation.md` against the official rubric (checked Dec 10)
The doc is strong on problem, rules, ethics and the roadmap. What's missing:
1. **Impact evidence:** section 8 says "We haven't interviewed users yet." The rubric names interviews, surveys, pilots *or published research*. Fix: (a) relabel the cited research as evidence; (b) tonight, run 3–5 quick conversations or a 5-question survey with PSU students or pantry users, and email PHLP and Lion's Pantry. Then report "N conversations, contacted X on Dec 10."
2. **No accuracy number:** add a small eval. Extraction field accuracy on the 7 sample docs, plus N scenario cases across all 10 exemption categories → "N/N verdicts correct". Put it in the doc and the video.
3. **Cost to keep it running:** the doc doesn't mention it. Add Claude cost per session (≈ tokens × price), hosting, and who maintains the rules (staff hours per DHS update).
4. **User feedback plan:** add an in-app "was this right?" control plus pilot-session feedback, and say how it changes the rules and prompts.
5. **Fairness:** name the extraction-bias risk (handwritten or non-English documents, unusual payroll formats) and the test that would catch it.
Also: fill in the team table with each member's role and college to show the multidisciplinary mix, show the LLM working on screen in the video, and **assign someone to answer reviewer questions in the portal**.

### Making CoverageKeeper score like a winner
- **Hard number up front:** "310,000 Pennsylvanians could lose coverage. Enforcement starts July 1, 2027." Put it in the first 30 seconds of the video.
- **Accuracy number:** run the rules engine on N hand-labeled scenarios built from the DHS exemption list, and report "N/N correct, every decision with a citation." That's the CrashAI/SignLink-style proof that ClaimShield didn't show.
- **Make the model visible:** show the extracted fields with their source spans from the document, and show the rule that fired. Don't show only chat.
- **Make it a campus problem:** lead with the PSU-student persona, the part-time student who still has to report. Judges know students. Name Student Affairs and Lion's Pantry as customer discovery partners.
- **Sponsor awards:** name public-interest tech (PIT-UN-style) explicitly in the docs.
- **Explain why we beat what's out there:** state AI pilots verify income but not exemptions (KFF), and we cover exemptions.

## Prototype-round tactics (38% get through)
- Put one hard number in the first 30 seconds of the video, plus one accuracy number from a real comparison.
- Show the model working, not a chat box. Show the evidence for each output, which makes it explainable.
- Name the PSU or PA office we'll do customer discovery with, and give the date we contacted them, even if it was an email sent today.
- In the docs, give the sponsor award we qualify for, the data used now vs. needed for the MVP, and a roadmap.
- Use the five roles the Alliance recommends (lead, subject expert, presenter, tech, design) and list them in the docs.
