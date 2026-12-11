# CoverageKeeper

**Photograph your DHS letter and paystubs. Find out whether you're exempt, compliant or at risk under Pennsylvania's new Medicaid and SNAP work rules, and leave with the proof.**

Nittany AI Challenge 2026-27 · Team: Dev Singh, Rishit [last name], Deekshith [last name], Devaj [last name] · Contact: [email]

---

**The problem.** Starting Jan 1 2027, about 700,000 Pennsylvania Medicaid expansion adults aged 19–64 must show 80 hours a month of work, school, volunteering or training, or $580 a month in income, or prove an exemption ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). They'll also renew every six months instead of yearly. The state expects about 310,000 people to lose Medicaid, including some who are still eligible, and DHS itself says most losses come from paperwork rather than from failing the rule ([WPSU](https://radio.wpsu.org/2026-08-10/with-monumental-medicaid-changes-looming-pennsylvania-braces-for-healthcare-coverage-losses)). SNAP's expanded work rules have already cost roughly 98,000 Pennsylvanians their food benefits, by DHS's estimate ([Capital-Star](https://www.phillyvoice.com/year-later-one-big-beautiful-bill-act-pennsylvanians-snap/)).

**Why now.** PA opted into a six-month hold-harmless period, so nobody loses coverage over the work rule alone until **July 1 2027**. That window is when people need to learn where they stand.

**The gap.** State verification pilots in Louisiana and Arizona "can verify only income"; they can't confirm exemptions ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)). Exemptions like caring for a disabled parent, medical frailty or half-time school enrollment are exactly where eligible people get lost. When DHS can't confirm one, the person gets a letter and 30 days to send proof.

**What it does.**
1. You upload photos of your DHS notice, paystubs, enrollment letter or doctor's note.
2. Claude reads them and asks short follow-up questions to find exemptions you didn't know about.
3. A rules engine written in plain code, with a DHS or federal citation on every rule, gives the verdict. **The AI never decides eligibility.**
4. You download a proof packet: verdict, the rule behind it, the documents that prove it, the deadline and where to submit.

**Who it's for.** Medicaid expansion adults with irregular work or unrecognized exemptions; SNAP adults under the new rules; Penn State students, whose half-time enrollment counts but has to be reported, and of whom many miss SNAP (59% of potentially eligible college students nationally didn't get it, [GAO-24-107074](https://www.gao.gov/products/gao-24-107074)); and the legal aid, health center and campus staff who help them.

**Trust by design.** Documents aren't stored. Nothing is submitted for you. Every result is labeled information, not legal advice, and uncertain cases go to a human navigator.

**Different from what exists.** COMPASS takes documents but doesn't tell you which ones you need. State vendor tools verify income for the agency. Propel and generic screeners explain the rules but don't check your case. CoverageKeeper works for the enrollee, on exemptions and proof.

**Partners we're contacting.** Pennsylvania Health Law Project, MidPenn Legal Services, Centre County Assistance Office partners, Penn State Student Affairs and the Lion's Pantry, Penn State Office of Rural Health, and FQHCs.

**Roadmap.** Prototype (Dec 11): three personas, end to end. MVP (Mar 16 2027): Spanish, SMS renewal reminders, a navigator view, and accuracy measured on a 50-case set reviewed by legal aid. Pitch: Apr 15 2027, eleven weeks before enforcement.
