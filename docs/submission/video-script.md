# CoverageKeeper: prototype video script

**Official requirements** ([Phase 2 page](https://nittanyai.psu.edu/programs/challenge/challenge-phases/phase-2-prototype-design-and-presentation)): **no more than 5 minutes**; posted as a **YouTube link** reviewers can open (use *Unlisted*, not *Private*); must "explain the intent, goals, and potential impact" and "demonstrate the basic, working functionality of the prototype"; must "clearly and accurately represent the prototype functionality." Production value isn't scored.

**Target length: about 4:30.** That leaves 30 seconds under the 5:00 cap if the demo runs slow. Narration is about 130 words a minute.

**Accuracy rule for this video:** only show what the prototype actually does on recording day. Every number on screen comes from [facts.md](../facts.md). If something below isn't built yet (SMS, navigator view, and possibly the guard and per-field confidence from issue #26), say "planned for the MVP" on camera or use the fallback line given. If the demo runs in DEMO_MODE, say so on the "How the AI works" slide (wording below). What's real and what isn't is listed in the [model card](../model-card.md#9-whats-real-vs-demo).

---

## Shot list

### 1. Hook (0:00 – 0:15)

**On screen:** Black background, white text, one line at a time.
> Pennsylvania expects about 310,000 people to lose Medicaid.
> Some of them are still eligible.

Source line at the bottom of the frame: *State estimate, reported by WPSU, Aug 10 2026.*

**Narration:**
> "Pennsylvania expects about three hundred ten thousand people to lose Medicaid under the new federal rules, and some of them are still eligible. Starting January first, adults on Medicaid expansion have to prove they work, study, volunteer or qualify for an exemption."

### 2. The person behind it (0:15 – 0:40)

**On screen:** Still illustration of a kitchen table with a DHS envelope and a phone. Then the persona card for James. Small label: *Fictional example.*

**Narration:**
> "Most people won't lose coverage because they fail the rule. They'll lose it because they couldn't prove they pass. Think of someone like James, fifty-one, in Lock Haven. He doesn't have a job, because he takes care of his mother, who has dementia. That makes him exempt. But if DHS can't confirm it from its own records, he gets a letter and thirty days to send proof."

### 3. Title card (0:40 – 0:48)

**On screen:** CoverageKeeper logo + "Know where you stand. Build your proof."

**Narration:**
> "We built CoverageKeeper so people like James find out where they stand, and walk in with the proof."

### 4. Demo: Maria, upload → what the AI read (0:48 – 1:30)

**On screen:** Browser, app home page. Click the **Maria** persona. Her two sample paystubs load. Each document card shows the type, a one-line summary, the extracted fields (pay period, hours, gross pay), the monthly math ("period amount x 26 / 12") and a confidence bar.

**Narration:**
> "Here's Maria, from Altoona. She cleans houses through an app and works about sixty-two hours a month. She takes photos of her paystubs. The AI reads each one and shows exactly what it found: the pay period, the hours, the gross pay, and how sure it is. The math that turns two weeks of pay into a monthly figure is done in plain code, and you can see the formula."

**(b) Per-field confidence and confirming a field. Use this if issue #26 is merged and working by recording time:** zoom on one field with its own confidence, then click to confirm it (or correct it).

> "Each number has its own confidence score. Maria checks the gross pay and confirms it before anything is decided."

**Fallback if #26 isn't in the build:** keep the shot on the document's confidence bar and say:

> "If a photo is blurry, the confidence drops, and she can answer a few questions instead."

(That's true of the current build: unreadable documents come back with low confidence and the interview can fill in any fact.)

### 5. Demo: Maria, interview → verdict → rule-by-rule trail (1:30 – 2:15)

**On screen:** The interview panel asks one or two short questions (e.g. "Do you take care of someone who has a disability or a serious illness?"). Answer with the quick-reply buttons. Click through to results. Verdict: **Compliant**. Expand the rule-by-rule list: each rule with met / not met / need info, its explanation and its source link. Hover the income rule's link so the eCFR address shows. Point at the rules version line.

**Narration:**
> "Then it asks only what it still needs. Maria works about sixty-two hours, short of eighty. But the rule has a second path: earning at least five hundred eighty dollars a month. She makes about eleven fifty. So she's compliant. And here's how that was decided: rule by rule, each one linked to the federal regulation or state page it comes from, with the rules version printed. No AI made this call."

### 6. The guard (2:15 – 2:40)

**(c) Use this if issue #26's guard and tamper flag are merged by recording time.** Turn on the tamper flag (a developer setting that corrupts one number in the model's reply, e.g. $580 becomes $850). Ask the interviewer something that makes it mention the threshold. On screen, show the guard flagging the number that doesn't match the facts or the rules, and the reply that replaces it. Caption: *Demo setting: we corrupted this number on purpose.*

> "What if the AI gets a number wrong? Here we've corrupted one on purpose. Every number the AI writes has to match the documents, Maria's answers or the rules engine. This one doesn't, so it's caught and replaced before Maria sees it."

**Fallback if the guard isn't built:** cut the tamper shot, show the architecture diagram from segment 9 early, and say:

> "The AI is never allowed to tell Maria whether she qualifies. If it tries, its reply is thrown out and replaced with a scripted one. Checking every number it writes is what we're building next."

(The eligibility-claim filter is in the current build, in `backend/app/interview.py`. Don't say numbers are checked unless #26 is merged.)

### 7. Demo: Priya or James, quick pass (2:40 – 3:10)

Pick **one**, whichever is more reliable on recording day. Priya is the default because judges are at Penn State.

**Priya option. On screen:** Click **Priya**. Her enrollment letter loads. Verdict: **Compliant through school enrollment**, with the "you still need to submit this" flag, then the SNAP card.

> "Priya's a Penn State Altoona student with a ten-hour-a-month campus job. Ten hours doesn't come close. But half-time enrollment counts for the whole requirement, as long as she reports it. CoverageKeeper tells her which letter to get from the Registrar, and checks her against SNAP's student rules too."

**James option. On screen:** Click **James**. His DHS notice loads. The interview asks about caregiving. Verdict: **Exempt**. In the packet, scroll to "Letter for your clinician to sign".

> "James answers a question about caregiving. He's exempt, and his packet includes a letter his mom's doctor can fill in and sign to prove it."

### 8. The packet, in English and Spanish (3:10 – 3:30)

**On screen:** Click **Download packet**. The PDF opens: summary, rule by rule with sources, documents to submit, key dates, how to submit (COMPASS, phone, County Assistance Office), PHLP helpline. Then switch the app to **Español**, download again and scroll past the Spanish headings.

**Narration:**
> "Everyone leaves with a packet: the verdict, the rule behind it, the documents that prove it, the deadline, and where to send it, in English or Spanish. CoverageKeeper never submits anything for you."

(Don't say the Spanish has been reviewed. It hasn't.)

### 9. How the AI works, and what we haven't proven (3:30 – 3:55)

**On screen:** Architecture slide.

```
Photos ─► AI reads documents ─┐
                              ├─► Facts ─► Rules engine (Python, cited) ─► Verdict ─► Packet
Chat ───► AI asks questions ──┘
```

Label on the rules box: **No AI here. Every rule cites its source.**

Under the diagram: *Rules engine: 51/51 policy scenarios, written by our team. Next: independent review by legal aid. Extraction accuracy on real documents: not yet measured.* If the extraction eval has been run by recording time, add the real line from eval-results.md (e.g. *Extraction: N/16 fields on 7 synthetic documents*).

**Narration:**
> "The AI does two things: it reads documents and it asks questions. It never decides eligibility. A rules engine in plain code does that, and every rule links to its source. It passes all fifty-one policy scenarios we wrote. But we wrote them, so next we want legal aid to check our reading. We also haven't measured how well the AI reads real, messy letters yet. That's the first thing we'll test."

If recording in DEMO_MODE, add on screen: *"Recorded with saved AI responses for reliability; the same pipeline runs live with an API key."* Only use this if it's true.

### 10. Privacy (3:55 – 4:10)

**On screen:** Four short lines.
> Our server keeps nothing.
> Documents go to the AI provider only to be read.
> Nothing is submitted for you.
> Information, not legal advice.

**Narration:**
> "Our server doesn't keep your documents. They're sent to the AI provider to be read, under terms that bar training on them. We don't file anything for you, and when it's uncertain, we point you to a real person at DHS or legal aid."

(The "terms that bar training" line is true for the Anthropic API. If the demo runs on the free Gemini tier, cut that clause.)

### 11. Close (4:10 – 4:30)

**On screen:** Timeline: Jan 1 2027 rules start → Mar 16 MVP → Apr 15 pitch → **Jul 1 2027 enforcement**. Then the closing line as text. Then team names.

**Narration:**
> "Pennsylvania starts enforcing on July first. Before then we'll test on real letters, have legal aid check our rules, and add renewal reminders and a view for navigators. If you work with people on Medicaid or SNAP, we'd like to talk. CoverageKeeper is the only tool that turns a confusing government letter into a cited, bilingual proof packet in the person's hands."

**End card (4:30 – 4:35):** Team names, repo URL, contact email.

---

## Timing summary

| # | Segment | Start | Length |
|---|---|---|---|
| 1 | Hook | 0:00 | 15 s |
| 2 | Person behind it | 0:15 | 25 s |
| 3 | Title | 0:40 | 8 s |
| 4 | Maria: what the AI read | 0:48 | 42 s |
| 5 | Maria: verdict and rule trail | 1:30 | 45 s |
| 6 | Guard | 2:15 | 25 s |
| 7 | Priya or James | 2:40 | 30 s |
| 8 | Packet, EN + ES | 3:10 | 20 s |
| 9 | How the AI works | 3:30 | 25 s |
| 10 | Privacy | 3:55 | 15 s |
| 11 | Close | 4:10 | 20 s |
| | End card | 4:30 | 5 s |

Total about 4:35. If the dry run goes past 4:45, cut segment 7 first, then shorten segment 2.

---

## Recording checklist

- [ ] Do a full dry run first and time it. Cut segment 7 before cutting anything else.
- [ ] Decide segments 4(b) and 6 based on whether issue #26 is merged. Use the fallback lines if it isn't.
- [ ] Set `DEMO_MODE=true` as the fallback. Try live first; if extraction is slow or flaky, switch and re-record. Don't splice live and demo footage in a way that misrepresents what ran.
- [ ] If recording live on the **free Gemini tier**, use only the synthetic persona documents. Google may use free-tier inputs to improve its products.
- [ ] Browser: fresh profile or guest window, **bookmarks bar hidden** (Cmd+Shift+B), no extensions visible, notifications off (macOS Focus mode on).
- [ ] **Browser zoom 125–150%** so text is readable on a laptop screen in YouTube.
- [ ] Window at 1920×1080. Close Slack, email and anything with personal data.
- [ ] Use only the synthetic persona documents in `frontend/public/demo-docs/`. Never show a real person's document.
- [ ] Record narration separately in a quiet room if the live voice-over is shaky; a phone in a closet works.
- [ ] Check every number on screen against [facts.md](../facts.md) (310,000; 80 hours; $580; 30 days; Jan 1 and Jul 1 2027; 51/51).
- [ ] Don't show partner logos or say anyone has partnered with us unless it's true on recording day.
- [ ] Add captions (YouTube auto-captions, then fix them). This counts toward accessibility in the rubric.
- [ ] Upload to YouTube as **Unlisted**, open the link in a logged-out window to confirm it plays, then paste it into the Challenge Portal.
- [ ] Final length under 5:00 (target about 4:30).
