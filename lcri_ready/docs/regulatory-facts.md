# Regulatory facts used by the engine

Date checked: 2026-12-11 (all rows). "Verified" means the text was read in a primary source (eCFR or an EPA fact sheet) in this session. eCFR text was read through a fetch tool that summarizes pages, so quotes are paraphrases except where quoted; re-read the eCFR before any real use. This is a planning aid, not legal advice.

The engine encodes these in `lcri_ready/engine/rules.py`. A rule marked unverified there returns `unverified_rule` and never produces MET, DUE or OVERDUE.

## Verified facts

| Fact | Citation | Source URL | Verified |
|---|---|---|---|
| Compliance date is Nov 1, 2027 (effective Dec 30, 2024; earlier rule applies in between) | 40 CFR 141.80(a)(2)-(4) | https://www.ecfr.gov/current/title-40/part-141/section-141.80 | Yes |
| Initial inventory was due Oct 16, 2024 (retained from LCRR). Engine does not evaluate it (no submission data) | 40 CFR 141.84(a)(1) | https://www.ecfr.gov/current/title-40/part-141/section-141.84 | Yes |
| Baseline inventory due Nov 1, 2027; must cover all lines regardless of ownership | 141.84(a)(2); 141.80(a)(3) | EPA service line fact sheet: https://www.epa.gov/system/files/documents/2024-10/final_lcri_fact-sheet_service-line-inventory.pdf | Yes |
| Categories: lead, GRR, non-lead, lead status unknown | 141.84(a)(3) | eCFR 141.84 | Yes |
| Unknown = material not known to be lead, GRR or non-lead | 141.84(a)(3)(iv); 141.2 | eCFR 141.84, 141.2 | Yes |
| Lead service line = made of lead or any portion lead; lead-lined galvanized counts as lead | 141.2 | https://www.ecfr.gov/current/title-40/part-141/section-141.2 | Yes |
| GRR = galvanized line that is or ever was downstream of a lead line, or is downstream of an unknown line; if the system cannot show it never was, it is GRR | 141.2 | eCFR 141.2; EPA fact sheet | Yes |
| Replacement plan due Nov 1, 2027 for systems with any lead, GRR or unknown line | 141.84(c) | eCFR 141.84; EPA fact sheet | Yes |
| Annual inventory update: first by Jan 30, 2029, then every Jan 30; not required for all-non-lead systems | 141.84(b)(1); 141.90(e)(4) | EPA service line fact sheet | Yes (Jan 30 date from the fact sheet, not from 141.90 text) |
| Identify all unknown lines by the mandatory replacement deadline | 141.84(b)(1)(i) | eCFR 141.84; EPA fact sheet | Yes |
| Replace all lead and GRR lines under system control within 10 program years of the compliance date, unless State sets sooner or a deferred deadline applies | 141.84(d)(1), (d)(4) | eCFR 141.84; EPA fact sheet | Yes |
| Program year 1 = Nov 1, 2027 to Dec 31, 2028; later program years are calendar years | EPA fact sheet Table 1 | EPA service line fact sheet | Yes |
| The Dec 31, 2037 replacement deadline used by the engine | Derived: end of program year 10 | Computed from the two rows above | Derived, not quoted. Confirm with the State |
| Cumulative average replacement rate 10 percent, first assessed end of program year 3 (Dec 31, 2030) | 141.84(d)(5)(i), (iv) | eCFR 141.84; EPA fact sheet | Yes |
| Replacement pool = lead + GRR + unknown lines in baseline inventory; annual required = pool / remaining years | 141.84(d)(6) | eCFR 141.84 | Yes |
| A line counts as replaced only if the full line (both sides) is non-lead; partial replacements do not count | 141.84(d)(6)(iii); fact sheet | eCFR 141.84; EPA fact sheet | Yes |
| Non-lead validation: random sample, two-point visual inspection; pool excludes lines installed after the federal lead ban (June 19, 1988), lines with two-point inspection, and previously replaced lines | 141.84(b)(5) | EPA validation fact sheet: https://www.epa.gov/system/files/documents/2024-10/final_lcri_fact-sheet_validation.pdf | Yes |
| Validation sample sizes: pool under 1,500 = 20 percent; 1,500-2,000 = 322; 2,001-3,000 = 341; 3,001-4,000 = 351; 4,001-6,000 = 361; 6,001-10,000 = 371; 10,001-50,000 = 381; over 50,000 = 384 | 141.84(b)(5), Table 1 | eCFR 141.84 and EPA validation fact sheet (agree) | Yes |
| Validation deadline Dec 31, 2034 (results to State Jan 30, 2035) for systems on the 10-year schedule | 141.84(b)(5)(iv)(A) | EPA validation fact sheet | Yes |
| Elementary schools and child care facilities: community water systems sample at least 20 percent of each per year within five years of the compliance date (so by Nov 1, 2032), or on a State-approved schedule; on-request sampling from year 6 | 141.92(d)(1)-(2) | https://www.ecfr.gov/current/title-40/part-141/section-141.92 | Yes |
| Deferred deadline: allowed if 10 percent of known lead + GRR lines exceeds 39 replacements per 1,000 connections (unknowns excluded). Not modelled | 141.84(d)(5)(vi) | EPA service line fact sheet | Yes (not encoded) |
| Small systems (3,300 or fewer, CWS): LCRI flexibilities are for corrosion control alternatives, tap sampling schedules and public education. Service line replacement is NOT relaxed | LCRI small systems fact sheet | https://www.epa.gov/system/files/documents/2024-10/final_lcri_fact-sheet_small-systems.pdf | Yes |
| Under LCRI, "small water system" for subpart I means 10,000 or fewer persons | 141.2 | eCFR 141.2 | Yes |
| Other time limits seen, not encoded: 180 days to replace a newly found line; 45 days to finish a partial replacement; 60 days to notify State if an all-non-lead system finds a lead line; 30 days to answer a customer's miscategorization claim | 141.84(b)(1)(ii), (b)(4), (d)(4)(ii)(B), (f) | eCFR 141.84 | Yes (not encoded: needs event data) |

## Litigation status (found, not a rule)

- American Water Works Association v. EPA, D.C. Cir. No. 24-1376, challenges the Oct 2024 LCRI.
- Per NRDC's case page (last updated Sep 30, 2026): briefing finished Apr 17, 2026; oral argument held Sep 30, 2026; no decision yet; NRDC expects a ruling roughly 6 to 12 months after argument. A second source (Policy Innovation Center, July 2026) said argument was scheduled for Sep 30. I did not read the court docket.
- I found no sign that the Nov 1, 2027 dates have been stayed or changed. I did not confirm this on the docket. Treat the engine's dates as current law as written, and re-check before relying on them.

## Unverified or not checked (the engine does not decide on these)

| Item | Why unverified | Engine behaviour |
|---|---|---|
| Pennsylvania Ch. 109 LCRI rulemaking (25 Pa. Code Ch. 109; 56 Pa.B. 39). A search snippet said it is a proposal and may be stricter than the federal rule (for example on validation pool wording) | I did not read the bulletin text, and I do not know if it was finalized | `PA-CH109-LCRI` returns `unverified_rule` |
| State-set shorter replacement deadlines or State-approved alternative schedules | Depend on PA DEP decisions; none read | Findings state the federal 10-year default and say a State deadline may differ |
| Which systems qualify for a deferred deadline | Needs known-lead counts vs connections and State approval | Not modelled |
| Whether PA DEP requires inventory forms or deadlines beyond federal (DEP's 2025 inventory template and instructions exist; I did not read them in full) | Not read | Not modelled |
| 141.92(b) (how facilities are identified) and (c) (sampling protocol) | Only (d)(1)-(2) read | Queue is based on the `is_school_or_childcare` flag, which does not distinguish elementary schools from other schools |
| Control of lines (which lines are "under the system's control") | Needs ownership and access data | Engine counts all lines |
| Jan 30 date in 141.90(e)(4) itself | Read only in the EPA fact sheet | Treated as verified via the fact sheet |
| Whether the 2024 initial inventory and baseline were already submitted | The inventory has no submission records | Date-bound findings are DUE or OVERDUE by date and say completion is not tracked |

## Modelling assumptions to flag

- A due date is inclusive: DUE on the date, OVERDUE the next day.
- Validation pool uses install_year > 1988 as "installed after the lead ban" (1988 itself stays in the pool). Two-point inspection status is not in the schema, so no lines are excluded for it.
- `percent_unknown` is 0 to 100.
- After Dec 31, 2030 the replacement-rate finding is `needs_info` because the schema has no replacement history.
