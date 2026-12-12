# CoverageKeeper: prototype video script

**Official requirements** ([Phase 2 page](https://nittanyai.psu.edu/programs/challenge/challenge-phases/phase-2-prototype-design-and-presentation)): **no more than 5 minutes**; posted as a **YouTube link** reviewers can open (use *Unlisted*, not *Private*); must "explain the intent, goals, and potential impact" and "demonstrate the basic, working functionality of the prototype"; must "clearly and accurately represent the prototype functionality." Production value isn't scored.

**Target length: about 4:44, narration done by about 4:39.** That leaves about 16 seconds under the 5:00 cap if the demo runs slow. Narration is about 130 words a minute.

**Accuracy rule for this video:** only show what the prototype actually does on recording day. Every number on screen comes from [facts.md](../product/facts.md). If something below isn't built yet (SMS, navigator view, and possibly the guard and per-field confidence from issue #26), say "planned for the MVP" on camera or use the fallback line given. If the demo runs in DEMO_MODE, say so on the "How the AI works" slide (wording below). What's real and what isn't is listed in the [model card](../product/model-card.md#9-whats-real-vs-demo).

---

## Shot list

### 1. Hook (0:00 – 0:19)

**On screen:** Black background, white text, one line at a time.
> Pennsylvania expects about 310,000 people to lose Medicaid under H.R. 1's changes.
> Some of them are still eligible.

Source line at the bottom of the frame: *State estimate for H.R. 1's Medicaid changes as a whole, reported by WPSU, Aug 10 2026.*

**Narration:**
> "Pennsylvania expects about three hundred ten thousand people to lose Medicaid under the new federal law, some of them still eligible. Starting January first, adults on Medicaid expansion have to show they work, study, volunteer or qualify for an exemption."

(Say "show," not "prove with documents." In 2027 DHS checks its own data first and then lets people self-attest; only paid work must always be verified. Documents for everything start in 2028. See facts.md F14–F16.)

### 2. The person behind it (0:19 – 0:49)

**On screen:** Still illustration of a kitchen table with a DHS envelope and a phone. Then the persona card for James. Small label: *Fictional example.*

**Narration:**
> "Most people won't lose coverage because they fail the rule, but over paperwork. Think of James, fifty-one, in Lock Haven. He cares for his mother, who has dementia, so he's exempt. If DHS can't confirm that from its records, he gets a letter and thirty days to answer. In 2027 he can just say so, if he knows to. In 2028 he'll need documents."

### 3. Title card (0:49 – 0:56)

**On screen:** CoverageKeeper logo + "Know where you stand. Answer on time. Keep your proof."

**Narration:**
> "We built CoverageKeeper so people like James know where they stand and what to say."

### 4. Demo: Maria, upload → what the AI read (0:56 – 1:29)

**On screen:** Browser, app home page. Click the **Maria** persona. Her two sample paystubs load. Each document card shows the type, a one-line summary, the extracted fields (pay period, hours, gross pay), the monthly math ("period amount x 26 / 12") and a confidence bar.

**Narration:**
> "Here's Maria, from Altoona. She cleans houses through an app, about sixty-two hours a month. Paid work must always be verified, so she photographs her paystubs. The AI shows exactly what it read: pay period, hours, gross pay, and how sure it is. The monthly math is plain code, with the formula shown."

(Maria is a valid 2027 case: PA DHS says "Paid work must always be verified," for example with a pay stub, even while other activities can be self-attested. facts.md F15.)

**(b) Per-field confidence and confirming a field. Use this if issue #26 is merged and working by recording time:** zoom on one field with its own confidence, then click to confirm it (or correct it).

> "Each number has its own confidence score. Maria checks the gross pay and confirms it before anything is decided."

**Fallback if #26 isn't in the build:** keep the shot on the document's confidence bar and say:

> "If a photo is blurry, the confidence drops, and she can answer a few questions instead."

(That's true of the current build: unreadable documents come back with low confidence and the interview can fill in any fact.)

### 5. Demo: Maria, interview → verdict → rule-by-rule trail (1:29 – 2:02)

**On screen:** The interview panel asks one or two short questions (e.g. "Do you take care of someone who has a disability or a serious illness?"). Answer with the quick-reply buttons. Click through to results. Verdict: **Compliant**. Expand the rule-by-rule list: each rule with met / not met / need info, its explanation and its source link. Hover the income rule's link so the eCFR address shows. Point at the rules version line.

**Narration:**
> "Then it asks only what it still needs. Maria works about sixty-two hours, short of eighty. But the rule has a second path: earning at least five hundred eighty dollars a month. She makes about eleven fifty. So she's compliant. And here's how that was decided: rule by rule, each one linked to the federal regulation or state page it comes from, with the rules version printed. No AI made this call."

### 6. The guard (2:02 – 2:22)

**(c) Use this if issue #26's guard and tamper flag are merged by recording time.** Turn on the tamper switch: start the API with `GUARD_TAMPER=true` (a server-side setting that corrupts one number in the model's reply, e.g. $580 becomes $850). It is an environment variable on the server only. There is no `?tamper=1` URL switch and no request field, so nobody using the site can turn it on. Never set it on the public deployment. Ask the interviewer something that makes it mention the threshold. On screen, show the guard flagging the number that doesn't match the facts or the rules, and the reply that replaces it. Caption: *Demo setting: we corrupted this number on purpose.*

> "What if the AI gets a number wrong? Here we've corrupted one on purpose. Every number the AI writes has to match the documents, Maria's answers or the rules engine. This one doesn't, so it's caught and replaced before Maria sees it."

**Fallback if the guard isn't built:** cut the tamper shot, show the architecture diagram from segment 10 early, and say:

> "The AI is never allowed to tell Maria whether she qualifies. If it tries, its reply is thrown out and replaced with a scripted one. Checking every number it writes is what we're building next."

(The eligibility-claim filter is in the current build, in `backend/app/ai/interview.py`. Don't say numbers are checked unless #26 is merged.)

### 7. Demo: Jordan, a student wrongly denied SNAP (2:22 – 2:59)

**Jordan is the first demo card on the landing page** and also works offline (the frontend mock mirrors the backend persona). Use the backend anyway so the packet PDF is real.

**On screen:** Click **Jordan** (label: *Fictional example*). Two documents load: the financial aid offer (zoom on "Federal Work-Study $2,500.00" and "Half-time (9 credits)") and the SNAP notice (zoom on "College students are not eligible for SNAP." and the Dec 1 2026 date). Results: the SNAP card says **Exempt**; expand the rule list and point at **Student exemption: approved Work-Study (any hours or earnings)** marked met, with its 7 CFR 273.5 link, and the 20-hour rule marked not met just below it. The Medicaid card says **Compliant** (half-time school). Download the packet and scroll to **"What to do: reapply or request a fair hearing"**: the "denial may be wrong" line and **Ask for a fair hearing by Mar 1, 2027**.

**Narration** (about 75 words):
> "Jordan's a Penn State Altoona sophomore with a work-study job, eight hours a week. Jordan's SNAP denial says college students aren't eligible. But work-study is a student exemption, no matter the hours. CoverageKeeper reads the work-study award off the aid offer, and the rules engine marks the exemption met, with the regulation linked. So this denial may be wrong. The packet explains how to reapply or ask for a fair hearing, and the last day to ask: March first."

(The packet's own wording is "the denial may be wrong." Don't say "the denial is wrong" or "Jordan will win." Jordan is a current case, not a 2028 one: SNAP student rules, denials and fair hearings apply today and aren't affected by the Medicaid self-attestation phase-in.)

**Fallback if Jordan doesn't load:** use Priya instead, cut the first sentence of segment 8, and drop "like Jordan's" in segment 9.

> "Priya's a Penn State Altoona student with a ten-hour-a-month campus job. Ten hours doesn't come close. But half-time enrollment counts for the whole requirement, as long as she reports it. CoverageKeeper tells her which letter to get from the Registrar, and checks her against SNAP's student rules too."

### 8. How many Jordans: the PA map (2:59 – 3:15)

**On screen:** The app's "Why this matters in Pennsylvania" panel on the landing page (below "What's changing"): map, region numbers, then open "How we know". A compact version also appears on SNAP results. Overlay text:
> ≈50,900 PA college students (±6,000) look SNAP-eligible but live in households not receiving SNAP.

Small type at the bottom: *Our analysis of Census ACS 2023 PUMS. A proxy: no work-study data; household SNAP flag, which the survey under-reports. Model AUC 0.76 (baseline 0.50). For outreach planning, not scoring people.*

**Narration** (about 35 words, about 15 seconds):
> "Jordan isn't alone. In Census survey data, about fifty thousand nine hundred Pennsylvania college students, give or take six thousand, look SNAP-eligible but aren't in SNAP households. That's for planning outreach, never for scoring people."

(Say "look eligible," never "are eligible." The number is a proxy; see [student-snap-gap.md](../evaluation/student-snap-gap.md#caveats).)

### 9. The packet, in English and Spanish (3:15 – 3:31)

**On screen:** Click **Download packet**. The PDF opens: summary, rule by rule with sources, documents to submit, key dates, how to submit (COMPASS, phone, County Assistance Office), PHLP helpline. Then switch the app to **Español**, download again and scroll past the Spanish headings.

**Narration:**
> "Everyone leaves with a packet like Jordan's: the verdict, the rule behind it, the documents that back it up, the deadline, and where to send it, in English or Spanish. CoverageKeeper never submits anything for you."

(Don't say the Spanish has been reviewed. It hasn't.)

### 10. How the AI works, and what we haven't proven (3:31 – 3:56)

**On screen:** Architecture slide.

```
Photos ─► AI reads documents ─┐
                              ├─► Facts ─► Rules engine (Python, cited) ─► Verdict ─► Packet
Chat ───► AI asks questions ──┘
```

Label on the rules box: **No AI here. Every rule cites its source.**

Under the diagram: *Rules engine: 68/68 of our own regression tests. Blind check: an independent reading of the policy agreed on 28 of 30 cases, and we publish the 2 it didn't. Document reading: 23 of 24 fields correct on our 9 sample documents (live, Claude). Real letters: not yet measured. Next: review by legal aid.*

**Narration:**
> "The AI reads documents and asks questions; it never decides eligibility. Plain code does, and every rule links to its source. It passes our own sixty-eight tests, and a blind second reading of the policy agreed on twenty-eight of thirty cases; legal aid review is next. On our sample documents the AI read twenty-three of twenty-four fields correctly. Real letters and phone photos are the next test."

If recording in DEMO_MODE, add on screen: *"Recorded with saved AI responses for reliability; the same pipeline runs live with an API key."* Only use this if it's true.

### 11. Privacy (3:56 – 4:16)

**On screen:** Four short lines.
> Our server keeps nothing.
> Documents go to the AI provider only to be read.
> Nothing is submitted for you.
> Information, not legal advice.

**Narration:**
> "Our server keeps nothing. Documents go to the AI provider only to be read, under terms that bar training on them. We file nothing for you, and when it's uncertain, we point you to a real person at DHS or legal aid."

(The "terms that bar training" line is true for the Anthropic API. If the demo runs on the free Gemini tier, cut that clause.)

### 12. Close (4:16 – 4:39)

**On screen:** Timeline: Jan 1 2027 rules start → Mar 16 MVP → Apr 15 pitch → **Jul 1 2027 coverage can be lost** → **2028 documents required**. Then the closing line as text. Then team names.

**Narration:**
> "Coverage can be lost starting July first. Before then we'll test on real letters, have legal aid check our rules, and add renewal reminders. CoverageKeeper helps people know if they're exempt, answer DHS on time, prove paid work, fight a wrong SNAP denial, and be ready for 2028."

**End card (4:39 – 4:44):** Team names, repo URL, contact email.

---

## Timing summary

| # | Segment | Start | Length | Words spoken |
|---|---|---|---|---|
| 1 | Hook | 0:00 | 19 s | 41 |
| 2 | Person behind it (James) | 0:19 | 30 s | 65 |
| 3 | Title | 0:49 | 7 s | 16 |
| 4 | Maria: what the AI read | 0:56 | 33 s | 74 |
| 5 | Maria: verdict and rule trail | 1:29 | 33 s | 73 |
| 6 | Guard | 2:02 | 20 s | 43 |
| 7 | Jordan: work-study exemption, "denial may be wrong", fair-hearing date Mar 1 2027 | 2:22 | 37 s | 80 |
| 8 | PA map: ≈50,900 students (±6,000), outreach planning only | 2:59 | 16 s | 36 |
| 9 | Packet, EN + ES | 3:15 | 16 s | 37 |
| 10 | How the AI works (68/68 regression tests) | 3:31 | 25 s | 55 |
| 11 | Privacy | 3:56 | 20 s | 43 |
| 12 | Close | 4:16 | 23 s | 49 |
| | End card | 4:39 | 5 s | 0 |

About 612 spoken words, which at 130 words a minute is about 4:42.

Narration ends about 4:39; total about 4:44. Segment lengths are set from the word counts, so keep the clicking brisk. If the dry run goes past 4:45, first cut the tamper shot in segment 6 and use its shorter fallback, then shorten segment 2. Don't cut segments 7 or 8; they're the student story.

---

## Recording checklist

- [ ] Do a full dry run first and time it. Trim segment 6, then segment 2, before touching anything else.
- [ ] Decide segments 4(b) and 6 based on whether issue #26 is merged. Use the fallback lines if it isn't.
- [ ] Set `DEMO_MODE=true` as the fallback. Try live first; if extraction is slow or flaky, switch and re-record. Don't splice live and demo footage in a way that misrepresents what ran.
- [ ] If recording live on the **free Gemini tier**, use only the synthetic persona documents. Google may use free-tier inputs to improve its products.
- [ ] Browser: fresh profile or guest window, **bookmarks bar hidden** (Cmd+Shift+B), no extensions visible, notifications off (macOS Focus mode on).
- [ ] **Browser zoom 125–150%** so text is readable on a laptop screen in YouTube.
- [ ] Window at 1920×1080. Close Slack, email and anything with personal data.
- [ ] Use only the synthetic persona documents in `frontend/public/demo-docs/`. Never show a real person's document.
- [ ] Record narration separately in a quiet room if the live voice-over is shaky; a phone in a closet works.
- [ ] Check every number on screen against [facts.md](../product/facts.md): 310,000, scoped to H.R. 1's Medicaid changes as a whole (F1); self-attestation in 2027, paid work always verified, documents in 2028 (F14–F16); 80 hours (F8); $580 (F9); 30 days (F11); Jan 1 and Jul 1 2027 (D5, D7); **68/68** regression tests against our reading of the rules, and 37 of 37 rules (E1); Jordan's $2,500 work-study, 90 days and **Mar 1 2027** (E10, F12); **≈50,900 (±6,000)** students in households not receiving SNAP (E8); model **AUC 0.76** vs 0.50 (E9); blind check **28 of 30** (E12).
- [ ] Start the backend before recording and confirm the **Jordan** card appears and the packet shows the fair-hearing section. Jordan's document cards read "Financial aid offer" and "SNAP notice".
- [ ] Don't show partner logos or say anyone has partnered with us unless it's true on recording day.
- [ ] Add captions (YouTube auto-captions, then fix them). This counts toward accessibility in the rubric.
- [ ] Upload to YouTube as **Unlisted**, open the link in a logged-out window to confirm it plays, then paste it into the Challenge Portal.
- [ ] Final length under 5:00 (target about 4:44).
