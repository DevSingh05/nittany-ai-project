# CoverageKeeper

**Photograph your DHS letter and paystubs. Find out whether you're exempt, compliant or at risk under Pennsylvania's new Medicaid and SNAP work rules, and leave with the proof.**

Nittany AI Challenge 2026-27 · Team: Dev Singh, Rishit [last name], Deekshith [last name], Devaj [last name] · Contact: [email]

---

**The problem.** Starting Jan 1 2027, Pennsylvania Medicaid expansion adults aged 19–64 must show 80 hours a month of work, school, volunteering or training, or $580 a month in income, or prove an exemption ([PA DHS](https://www.pa.gov/agencies/dhs/resources/medicaid/medicaid-changes)). They'll also renew every six months instead of yearly. The state expects about 310,000 Pennsylvanians to lose Medicaid, including some who are still eligible, and a DHS deputy secretary says people lose benefits "more often than not for failure to work through the administrative processes" ([WPSU, Aug 10 2026](https://radio.wpsu.org/2026-08-10/with-monumental-medicaid-changes-looming-pennsylvania-braces-for-healthcare-coverage-losses)). SNAP's expanded work rules have already cost roughly 98,000 Pennsylvanians their food benefits, by DHS's estimate ([Capital-Star, Jul 12 2026](https://www.phillyvoice.com/year-later-one-big-beautiful-bill-act-pennsylvanians-snap/)). Sources and dates for every number: [facts.md](../facts.md).

**Why now.** PA opted into a six-month hold-harmless period, so nobody loses coverage over the work rule alone until **July 1 2027**. That window is when people need to learn where they stand.

**The gap.** State verification pilots in Louisiana and Arizona "can verify only income"; they can't confirm exemptions ([KFF Health News](https://kffhealthnews.org/health-care-costs/medicaid-eligibility-tool-pilot-test-work-requirements-ai-louisiana-arizona-georgia/)). Exemptions like caring for a disabled parent, medical frailty or half-time school enrollment are exactly where eligible people get lost. When DHS can't confirm one, the person gets a letter and 30 days to send proof.

**What it does.**
1. You upload photos of your DHS notice, paystubs, enrollment letter or doctor's note.
2. An AI model (Claude by default) reads them and asks short follow-up questions to find exemptions you didn't know about.
3. A rules engine written in plain code, with a DHS or federal citation on every rule, gives the verdict. **The AI never decides eligibility.**
4. You download a proof packet: verdict, the rule behind it, the documents that prove it, the deadline and where to submit.

**Who it's for.** Medicaid expansion adults with irregular work or unrecognized exemptions; SNAP adults under the new rules; Penn State students, whose half-time enrollment counts but has to be reported, and of whom many miss SNAP (59% of potentially eligible college students nationally didn't get it, [GAO-24-107074](https://www.gao.gov/products/gao-24-107074)); and the legal aid, health center and campus staff who help them.

**Example: Jordan** (fictional), a Penn State Altoona sophomore with a $2,500 Federal Work-Study job at 8 hours a week, was denied SNAP because "college students are not eligible." Work-study is a student exemption regardless of hours, so CoverageKeeper finds Jordan SNAP-exempt (citing [7 CFR 273.5](https://www.ecfr.gov/current/title-7/section-273.5) and [PA DHS](https://www.pa.gov/agencies/dhs/resources/snap/snap-college-students.html)), flags that the denial may be wrong, and puts the fair-hearing deadline (Mar 1 2027, 90 days from the notice) in the packet.

**The student gap in PA.** From Census ACS 2023 survey data, we estimate about 50,900 Pennsylvania college students (±6,000) look SNAP-eligible under the student rules but live in households not receiving SNAP. It's a proxy (no work-study data; the survey under-reports SNAP), and our model on it (AUC 0.76) is for planning outreach, never for scoring individuals ([write-up](../student-snap-gap.md)).

**Trust by design.** Our server doesn't store documents; each one is sent to the AI provider to be read, and Anthropic's terms bar training on it. Nothing is submitted for you. Every result is labeled information, not legal advice, and uncertain cases go to a human navigator. Limits and what we haven't measured yet: [model card](../model-card.md).

**Different from what exists.** COMPASS takes documents but doesn't tell you which ones you need. State vendor tools verify income for the agency. Propel and generic screeners explain the rules but don't check your case. CoverageKeeper works for the enrollee, on exemptions and proof.

**Organizations we are reaching out to (no partner has signed on yet).** Pennsylvania Health Law Project, MidPenn Legal Services, Centre County Assistance Office partners, Penn State Student Affairs and the Lion's Pantry, Penn State Office of Rural Health, and FQHCs.

**Roadmap.** Prototype (Dec 11): four personas, end to end, English and Spanish (Spanish not yet reviewed by a native speaker). MVP (Mar 16 2027): reviewed Spanish, SMS renewal reminders, a navigator view, and accuracy measured on a 50-case set reviewed by legal aid. Pitch: Apr 15 2027, eleven weeks before enforcement.
