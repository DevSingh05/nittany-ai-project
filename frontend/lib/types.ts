// TypeScript mirror of backend/app/schemas.py (the API contract).
// Keep this file in sync with schemas.py. Field names and shapes must match exactly.
// Python `date` fields arrive as ISO strings ("YYYY-MM-DD").

export type Lang = "en" | "es";

export type Program = "medicaid" | "snap";

export type SchoolEnrollmentLevel = "full_time" | "half_time" | "less_than_half_time";

// ---------- Facts about the person (filled by extraction + interview) ----------

/** Everything the rules engine may look at. null means unknown, not false. */
export interface Facts {
  age?: number | null;
  programs?: Program[]; // default ["medicaid"]
  county?: string | null;

  // work / income (monthly)
  monthly_work_hours?: number | null;
  monthly_earned_income?: number | null;
  monthly_volunteer_hours?: number | null;
  monthly_job_training_hours?: number | null;
  // Medicaid income test: income of the whole household, before taxes (42 CFR 435.552(f)(2))
  household_monthly_income?: number | null;

  // school
  enrolled_in_school?: boolean | null;
  school_enrollment_level?: SchoolEnrollmentLevel | string | null;
  // SNAP student rule (7 CFR 273.5): enrolled at least half-time in a college or university
  higher_education_student?: boolean | null;
  work_study?: boolean | null; // has a federal or state work-study job
  // SNAP student exemptions (7 CFR 273.5(b); PA DHS), all optional
  receiving_tanf?: boolean | null;
  in_approved_ce_program?: boolean | null; // Act 101, TRIO, Chafee ETG, ...
  // Which DHS-approved program, and the school: some count only at named schools
  // (PA SNAP Handbook 514 Appendix A).
  ce_program?: CeProgram | string | null;
  school_name?: string | null;
  child_under_6?: boolean | null;
  child_6_to_11_without_care?: boolean | null;
  single_parent_child_under_12?: boolean | null; // counts only with full-time enrollment
  meal_plan_meals_per_week?: number | null; // 0 = no meal plan; more than 10 blocks SNAP in PA

  // household / caregiving
  parent_of_child_under_14?: boolean | null;
  parent_of_child_under_18?: boolean | null;
  caregiver_of_disabled_person?: boolean | null;
  pregnant_or_postpartum?: boolean | null; // Medicaid counts both
  pregnant?: boolean | null; // pregnant now (SNAP counts pregnancy only)

  // health
  medically_frail?: boolean | null;
  has_disability?: boolean | null;
  in_sud_treatment?: boolean | null;
  recent_hospital_or_inpatient?: boolean | null;
  // Medically frail categories (42 CFR 435.554(c)(5)(i)(A)-(E))
  blind_or_ssa_disabled?: boolean | null;
  substance_use_disorder?: boolean | null;
  disabling_mental_disorder?: boolean | null;
  adl_limiting_disability?: boolean | null;
  serious_complex_condition?: boolean | null;
  // SNAP Handbook 536.2 Qual Code 02
  receives_disability_benefits?: boolean | null;
  va_disability_rating_10_plus?: boolean | null;

  // other statuses
  veteran?: boolean | null;
  va_total_disability?: boolean | null; // VA total (100%) disability rating
  tribal_member?: boolean | null;
  recently_incarcerated?: boolean | null;
  receiving_unemployment?: boolean | null;
  homeless?: boolean | null;
  former_foster_youth_under_26?: boolean | null;
  domestic_violence_survivor?: boolean | null; // SNAP Handbook 536.2 Qual Code 10
  meeting_tanf_work_rules?: boolean | null; // 42 CFR 435.554(c)(6); SNAP ETP code 12
  expects_return_to_work_60_days?: boolean | null; // SNAP Handbook 536 Appendix B (ETP 15)
  receives_snap?: boolean | null; // gets SNAP now (Medicaid SNAP exclusion, DHS FAQ 2)
  snap_time_limited?: boolean | null; // in the three time-limited months of SNAP

  // dates (ISO "YYYY-MM-DD")
  renewal_date?: string | null;
  notice_date?: string | null;
  // SNAP denial notice: fair-hearing deadline is 90 days from this date
  snap_denied?: boolean | null;
  snap_denial_date?: string | null;

  // The time model (issue #85). All optional.
  renewal_month?: string | null; // "YYYY-MM": next Medicaid renewal, when only the month is known
  last_renewal_month?: string | null; // "YYYY-MM"
  application_date?: string | null; // new applicants
  monthly_history?: MonthRecord[] | null;
}

/** What the person did in one calendar month. null means unknown, not zero. */
export interface MonthRecord {
  month: string; // "YYYY-MM"
  work_hours?: number | null;
  volunteer_hours?: number | null;
  job_training_hours?: number | null;
  earned_income?: number | null;
  household_income?: number | null;
  school_half_time?: boolean | null;
}

// ---------- The time model (backend app/rules/time_model.py) ----------

/** Where a date rule comes from: the source, a short quote, and when it was last read. */
export interface Cite {
  rule: string;
  citation: string;
  url: string;
  quote: string;
  status: string; // current | contested | state-discretionary
  checked_on: string;
  valid_from?: string | null;
  valid_to?: string | null;
}

/** The months in which one qualifying month is enough. */
export interface TimeWindow {
  kind: "renewal" | "application";
  months: string[]; // "YYYY-MM", oldest first
  edge_months: string[]; // DHS has not said whether these count
  start: string | null;
  end: string | null;
  months_needed: number;
  source?: Cite | null;
  lookback_source?: Cite | null;
}

export type TimeStage = "old_rules" | "hold_harmless" | "enforced";

export interface HoldHarmless {
  protected: boolean | null;
  stage: TimeStage | null;
  basis: "renewal" | "application" | "none";
  until: string; // June 30 2027
  enforcement_starts: string; // July 1 2027
  over: boolean;
  source?: Cite | null;
}

/** The first renewal at which not meeting the work rule can end coverage. */
export interface WorkRuleRenewal {
  month: string;
  date: string | null;
  is_next_renewal: boolean;
  source?: Cite | null;
}

export type DateKind =
  | "answer_letter_by"
  | "renewal_due"
  | "hold_harmless_ends"
  | "first_loss_possible"
  | "work_rule_renewal"
  | "fair_hearing_by"
  | "snap_period_ends"
  | "snap_new_count";

export interface KeyDate {
  kind: DateKind;
  date: string;
  month_only?: boolean;
  source?: Cite | null;
}

export interface BestMonth {
  month: string;
  total_hours: number;
  household_income: number | null;
  qualifies: boolean;
  in_window: boolean;
  via: string[];
}

export interface Timeline {
  as_of: string;
  window?: TimeWindow | null;
  hold_harmless?: HoldHarmless | null;
  work_rule_renewal?: WorkRuleRenewal | null;
  dates: KeyDate[];
  next_date?: KeyDate | null;
  best_month?: BestMonth | null;
  open_months?: string[];
  // SNAP: Pennsylvania's fixed three-year period, the same for everyone.
  snap_period?: { start: string; end: string; next_start: string; time_limit_months: number; source?: Cite | null } | null;
}

/** Keys of the DHS-approved programs list (backend app/rules/snap.py CE_PROGRAMS), or "other". */
export type CeProgram =
  | "trio_upward_bound"
  | "gear_up"
  | "elect"
  | "title_ii_adult_basic_education"
  | "chafee_etg"
  | "act_101"
  | "fostered"
  | "trio_sss"
  | "trio_mcnair"
  | "kessler_scholars"
  | "other";

export type FactKey = keyof Facts;

// ---------- Document extraction ----------

export type DocType =
  | "dhs_notice"
  | "paystub"
  | "school_enrollment"
  | "medical_note"
  | "financial_aid_offer"
  | "snap_notice"
  | "other";


export type FieldValue = string | number | boolean | null;

export interface ExtractedDocument {
  doc_type: DocType;
  summary: string; // one plain-language sentence
  fields: Record<string, FieldValue>;
  facts_update: Facts; // facts this document supports (merge into session facts)
  confidence: number; // 0..1
  filename?: string | null;
  field_confidence?: Record<string, number>; // per-field confidence, 0..1
  field_quotes?: Record<string, string>; // exact text on the document behind each field
  needs_confirmation?: string[]; // field names under 0.8 confidence: ask the person to confirm
  // true when the server is in demo mode, so no model read the file: the result is a bundled
  // sample document recognized by its bytes, or a "not read" fallback
  demo?: boolean;
}

// ---------- Eligibility (deterministic rules engine; no LLM) ----------

export type Status = "exempt" | "compliant" | "at_risk" | "needs_info";

export interface RuleHit {
  rule_id: string; // e.g. "MA-EX-CAREGIVER"
  title: string;
  met: boolean | null; // null = can't tell yet
  explanation: string;
  citation_url: string;
  evidence_needed: string[];
  source_status?: SourceStatus; // how settled the rule's source is (policy pack). Missing means "current".
}

// "contested": in court, can still change. "state-discretionary": Pennsylvania chose it and can change it.
export type SourceStatus = "current" | "contested" | "state-discretionary";

export interface ProgramResult {
  program: Program;
  status: Status;
  hits: RuleHit[];
  missing_facts: string[]; // Facts field names to ask about
  deadline?: string | null; // ISO date
  timeline?: Timeline | null; // dates and the months that count, each with its source
  // Set only when an exempt or compliant status rests entirely on rules with an unsettled source.
  caveats?: SourceStatus[];
}

export interface EvaluateRequest {
  facts: Facts;
}

export interface EvaluateResponse {
  results: ProgramResult[];
  rules_version: string;
  disclaimer: string;
  decided_by?: string; // always "rules-engine": what produced the result. DHS makes the final decision.
  decision_note?: string; // "Decided by the CoverageKeeper rules engine vX (...), not by AI. DHS makes the final decision."
  unverified_fields?: string[]; // policy-pack fields not verified yet; the verdict is held at needs_info
}

// ---------- Interview (Claude) ----------

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
}

export interface InterviewRequest {
  messages: ChatMessage[];
  facts: Facts;
  lang: Lang;
  missing_facts?: string[]; // Facts field names (from ProgramResult.missing_facts) to ask first
  documents?: ExtractedDocument[]; // lets the provenance guard accept numbers from documents
}

export interface GuardReport {
  checked: number; // quantities checked, across every draft
  verified: number; // quantities in the delivered reply, all traced to a source
  rejected: string[]; // quantities with no source, as written
  repaired: boolean; // the model fixed it on the second try
  fallback_used: boolean; // both drafts failed, so a template question was sent
  tampered: boolean; // the server-side demo switch (GUARD_TAMPER) was on
  // Facts the live model proposed this turn. Always 0 for the scripted interviewer.
  facts_accepted?: number; // traced to the person's words or a confirmed value, so applied
  facts_held?: number; // no trace: not applied, sent back in pending_facts to confirm
  facts_rejected?: number; // not a usable value
}

/** A fact the model proposed that does not trace to the person. Not in `facts` until they confirm it. */
export interface PendingFact {
  field: string; // Facts field name
  value: boolean | number | string; // dates as YYYY-MM-DD
  reason: string; // "not_in_messages" | "answer_unclear" | "differs_from_answer"
}

export interface InterviewResponse {
  reply: string;
  facts: Facts; // updated facts
  done: boolean; // true when the rules engine has what it needs
  guard?: GuardReport | null; // provenance guard result
  // Set by the scripted (demo and offline) interviewer. The live model leaves them out.
  field?: string | null; // the Facts field this reply asks about
  choices?: string[]; // quick replies, in the reply's language
  progress?: { asked: number; total: number } | null; // question `asked` of about `total`
  demo?: boolean; // true when the server is in demo mode: the reply came from the script, not a model
  pending_facts?: PendingFact[]; // live interviewer only: proposed facts waiting for the person's yes or no
}

// ---------- Packet ----------

export interface PacketRequest {
  facts: Facts;
  results: ProgramResult[];
  documents: ExtractedDocument[];
  lang: Lang;
  name?: string | null;
  // null or omitted = include only when relevant, true = always, false = never
  include_appeal?: boolean | null;
  include_clinician?: boolean | null;
}

// ---------- Server setup (GET /health, backend/app/main.py) ----------

export interface ServerInfo {
  status: string;
  /** The AI company the server is configured for: "anthropic" or "gemini". */
  provider: string;
  key_set: boolean;
  /** True when the server calls no model: documents and chat are not sent to any AI company. */
  demo_mode: boolean;
  rules_version: string;
  rate_limit?: boolean;
}

// ---------- Demo personas ----------

export interface Persona {
  id: string;
  name: string;
  tagline: string;
  facts: Facts;
  documents: ExtractedDocument[];
  sample_files: string[]; // paths under /demo-docs/ in frontend public/
}

// ---------- Insights (GET /api/insights, backend/app/insights.py) ----------
// Precomputed from ACS 2023 PUMS by ml/student_snap_gap. For outreach planning, never for scoring people.

/** A survey-weighted estimate with 90% margins of error from replicate weights. */
export interface GapEstimate {
  n_unweighted: number;
  eligible: number | null;
  eligible_moe90: number | null;
  not_snap: number | null; // students in households not receiving SNAP
  not_snap_moe90: number | null;
  pct_not_snap: number | null; // 0..1
  pct_not_snap_moe90: number | null; // 0..1
}

export interface InsightsCoefficient {
  feature: string; // e.g. "school_type=Private"
  coef: number;
  odds_ratio: number; // > 1 means more likely to be missing SNAP
}

export interface InsightsModel {
  type: string;
  target: string;
  n_train: number;
  n_test: number;
  holdout_auc: number;
  baseline_auc: number;
  cv_auc_mean?: number;
  cv_auc_min?: number;
  cv_auc_max?: number;
  holdout_accuracy: number;
  baseline_accuracy: number;
  baseline_rule?: string;
  holdout_brier?: number;
  baseline_brier?: number;
  calibration?: { bin: number; n_unweighted: number; mean_predicted: number; observed: number }[];
  reference_levels?: string;
  coefficients: InsightsCoefficient[];
}

export interface InsightsPuma extends GapEstimate {
  puma: string;
  name: string;
  region: string;
  status: string; // "suppressed", "unreliable", ...
}

export interface InsightsResponse {
  title: string;
  as_of: string; // ISO date
  issue?: number;
  headline: string;
  estimate: GapEstimate;
  context_all_low_income_students?: GapEstimate;
  by_exemption_proxy?: Record<string, GapEstimate>;
  definition?: string[];
  method?: string;
  caveats?: string[];
  use: string;
  model: InsightsModel;
  regions: Record<string, GapEstimate>;
  pumas?: InsightsPuma[];
  suppression?: { suppress_below_n: number; unreliable_below_n: number };
  sources?: Record<string, string>;
}

// ---------- "What to tell DHS" script (backend/app/script.py: templates, no model) ----------

export interface ScriptLine {
  rule_id: string;
  say: string;
  citation_url: string;
  templated: boolean;
  detail: string;
}

export interface ProgramScript {
  program: Program;
  status: Status;
  ready: boolean;
  intro: string;
  lines: ScriptLine[];
  attach_now: string[];
  attach_note: string;
  keep_for_later: string[];
  keep_note: string;
  deadline?: string | null;
  deadline_text: string;
  next_date?: string | null;
  next_date_kind?: string;
  source_url: string;
  text: string;
}

export interface ScriptResponse {
  scripts: ProgramScript[];
  disclaimer: string;
  lang: Lang;
  generated_by: string;
}
