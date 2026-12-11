# CoverageKeeper: prototype video script

**Official requirements** ([Phase 2 page](https://nittanyai.psu.edu/programs/challenge/challenge-phases/phase-2-prototype-design-and-presentation)): **no more than 5 minutes**; posted as a **YouTube link** reviewers can open (use *Unlisted*, not *Private*); must "explain the intent, goals, and potential impact" and "demonstrate the basic, working functionality of the prototype"; must "clearly and accurately represent the prototype functionality." Production value isn't scored.

**Target length: 3:45.** That leaves room under the 5:00 cap if the demo runs slow. Narration is about 130 words a minute.

**Accuracy rule for this video:** only show what the prototype actually does on recording day. If something below isn't built yet (Spanish, SMS, navigator view), say "planned for the MVP" on camera or cut the line. If the demo runs in DEMO_MODE, say so on the "How it works" slide (wording below).

---

## Shot list

### 1. Hook (0:00 – 0:15)

**On screen:** Black background, white text, one line at a time.
> 700,000 Pennsylvanians. New Medicaid work rules start January 1.
> The state expects about 310,000 to lose coverage.

**Narration:**
> "On January 1st, about seven hundred thousand Pennsylvanians on Medicaid have to start proving they work, study or qualify for an exemption. The state expects around three hundred ten thousand people to lose coverage, many of them still eligible."

Small source line at the bottom of the frame: *PA DHS; WPSU, Aug 2026.*

### 2. The person behind it (0:15 – 0:40)

**On screen:** Still illustration or stock photo of a kitchen table with a DHS envelope and a phone. Then the persona card for James.

**Narration:**
> "Most of them won't lose coverage because they fail the rule. They'll lose it because they couldn't prove they pass. Think of someone like James, fifty-one, in Lock Haven. He doesn't have a job, because he takes care of his mother, who has dementia. That makes him exempt. But nobody's told him that, and if DHS can't confirm it from its own records, he gets a letter and thirty days to send proof."

### 3. Title card (0:40 – 0:48)

**On screen:** CoverageKeeper logo + "Know where you stand. Build your proof."

**Narration:**
> "We built CoverageKeeper so people like James find out where they stand, and walk in with the proof."

### 4. Demo: Maria, upload → extraction (0:48 – 1:25)

**On screen:** Browser, app home page. Click the **Maria** persona. Drag in her paystubs and DoorDash earnings screenshot. Extraction cards appear: pay period, hours, gross pay, confidence.

**Narration:**
> "Here's Maria, from Altoona. She drives DoorDash and cleans houses. She snaps photos of her paystubs and her earnings screen. Claude reads each one and pulls out the pay period, the hours and the gross pay, and shows her what it found so she can fix anything it got wrong."

**Action:** Hover over one extracted field to show the confirm/edit control (if built).

### 5. Demo: Maria, interview → verdict (1:25 – 2:00)

**On screen:** The interview panel asks one or two short questions (e.g. "Do you take care of a child under 14 or anyone with a disability?"). Answer them. Click **Check my status**. Verdict: **Compliant**. Expand the rule card to show the income rule, the $580 threshold and the DHS citation link.

**Narration:**
> "Then it asks only what it still needs to know. Maria works about sixty-two hours a month, which is short of eighty. But the rule has a second path: earning at least five hundred eighty dollars a month. She makes about eleven fifty. So she's compliant, and every verdict shows the exact rule and a link to the DHS source."

### 6. Demo: Priya or James, quick pass (2:00 – 2:35)

Pick **one**, whichever is more reliable on recording day. Priya is the default because judges are at Penn State.

**Priya option. On screen:** Click **Priya**. Upload her enrollment letter. Verdict: **Compliant through school enrollment**, with the "you still need to submit this" flag, then the SNAP student card.

**Narration:**
> "Priya's a Penn State Altoona student with a ten-hour-a-month campus job. Ten hours doesn't come close. But half-time enrollment counts for the whole requirement, as long as she reports it. CoverageKeeper tells her exactly which letter to get from the Registrar, and flags that she may also qualify for SNAP."

**James option. On screen:** Click **James**. Upload DHS notice. Interview asks about caregiving. Verdict: **Exempt**, with the drafted doctor's-statement request.

**Narration:**
> "James answers a couple of questions about caregiving. He's exempt, and CoverageKeeper drafts the letter he can take to his mom's doctor to prove it."

### 7. The packet (2:35 – 2:55)

**On screen:** Click **Download packet**. PDF opens: verdict, rule and citation, evidence checklist, deadline, how to submit (COMPASS, phone, County Assistance Office).

**Narration:**
> "Everyone leaves with a packet: the verdict, the rule behind it, the documents that prove it, the deadline, and where to send it. CoverageKeeper never submits anything for you. You stay in control."

### 8. How the AI works (2:55 – 3:20)

**On screen:** Architecture slide.

```
Photos ─► Claude reads documents ─┐
                                  ├─► Facts ─► Rules engine (Python, cited) ─► Verdict ─► Packet
Chat ───► Claude asks questions ──┘
```

Label on the rules box: **No AI here. Every rule cites DHS.**

**Narration:**
> "Here's the design choice that matters most. Claude does two things: it reads documents and it asks questions. It never decides eligibility. That's done by a rules engine in plain code, where every rule links to its DHS or federal source. We tested it on fifty-one policy scenarios covering every exemption, and it got all fifty-one right. If the state changes a number, we change one line."

**On screen, under the diagram:** *Rules engine: 51/51 labeled policy scenarios correct, all 27 rules covered.* If the extraction eval has been run with a key, add its line too (e.g. *Extraction: N/16 fields on sample documents*), using the real number only.

> **Why this segment matters for scoring.** The Phase 2 page says teams "will score higher if you demonstrate how [the LLM] is being used". Segments 4 and 5 should therefore show Claude's raw output on screen, meaning the extracted fields with their confidence and the interview question it chose, not just the final verdict.

If recording in DEMO_MODE, add on screen: *"Demo recorded with cached AI responses for reliability; the same pipeline runs live."* (Only use this wording if it's true.)

### 9. Why you can trust it (3:20 – 3:35)

**On screen:** Four short lines appear.
> Documents aren't stored.
> Nothing is submitted for you.
> Information, not legal advice.
> One tap to a real person.

**Narration:**
> "We don't keep your documents. We don't file anything. We tell you it's information, not legal advice, and when it's uncertain we send you to a real person at DHS or legal aid."

### 10. Next steps and the ask (3:35 – 3:50)

**On screen:** Timeline: Jan 1 rules start → Mar 16 MVP → Apr 15 pitch → **Jul 1 enforcement**. Then partner names: PHLP, MidPenn Legal Services, Centre County Assistance Office, Penn State Lion's Pantry, Penn State Office of Rural Health. Then team names.

**Narration:**
> "Pennsylvania starts enforcing on July first. By March we'll add Spanish, renewal reminders and a view for legal aid and health center navigators, tested on cases reviewed by legal aid. If you work with people on Medicaid or SNAP, we'd like to talk. We're CoverageKeeper."

**End card (3:50 – 3:55):** Team names, repo URL, contact email.

---

## Timing summary

| # | Segment | Start | Length |
|---|---|---|---|
| 1 | Hook | 0:00 | 15 s |
| 2 | Person behind it | 0:15 | 25 s |
| 3 | Title | 0:40 | 8 s |
| 4 | Maria upload | 0:48 | 37 s |
| 5 | Maria verdict | 1:25 | 35 s |
| 6 | Priya or James | 2:00 | 35 s |
| 7 | Packet | 2:35 | 20 s |
| 8 | How the AI works | 2:55 | 25 s |
| 9 | Trust | 3:20 | 15 s |
| 10 | Next steps | 3:35 | 20 s |

---

## Recording checklist

- [ ] Do a full dry run first and time it. Cut segment 6 down before cutting anything else.
- [ ] Set `DEMO_MODE=true` as the fallback. Try live first; if extraction is slow or flaky, switch and re-record. Don't splice live and demo footage in a way that misrepresents what ran.
- [ ] Browser: fresh profile or guest window, **bookmarks bar hidden** (Cmd+Shift+B), no extensions visible, notifications off (macOS Focus mode on).
- [ ] **Browser zoom 125–150%** so text is readable on a laptop screen in YouTube.
- [ ] Window at 1920×1080. Close Slack, email and anything with personal data.
- [ ] Use only the synthetic persona documents in `frontend/public/demo-docs/`. Never show a real person's document.
- [ ] Record narration separately in a quiet room if the live voice-over is shaky; a phone in a closet works.
- [ ] Check every number on screen against `prototype-documentation.md` (700,000; 310,000; 80 hours; $580; Jan 1 and Jul 1 2027).
- [ ] Add captions (YouTube auto-captions, then fix them). This counts toward accessibility in the rubric.
- [ ] Upload to YouTube as **Unlisted**, open the link in a logged-out window to confirm it plays, then paste it into the Challenge Portal.
- [ ] Final length under 5:00 (target 3:45–4:00).
