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

  // school
  enrolled_in_school?: boolean | null;
  school_enrollment_level?: SchoolEnrollmentLevel | string | null;
  // SNAP student rule (7 CFR 273.5): enrolled at least half-time in a college or university
  higher_education_student?: boolean | null;
  work_study?: boolean | null; // has a federal or state work-study job
  // SNAP student exemptions (7 CFR 273.5(b); PA DHS), all optional
  receiving_tanf?: boolean | null;
  in_approved_ce_program?: boolean | null; // Act 101, TRIO, Chafee ETG, ...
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

  // other statuses
  veteran?: boolean | null;
  va_total_disability?: boolean | null; // VA total (100%) disability rating
  tribal_member?: boolean | null;
  recently_incarcerated?: boolean | null;
  receiving_unemployment?: boolean | null;
  homeless?: boolean | null;
  former_foster_youth_under_26?: boolean | null;

  // dates (ISO "YYYY-MM-DD")
  renewal_date?: string | null;
  notice_date?: string | null;
  // SNAP denial notice: fair-hearing deadline is 90 days from this date
  snap_denied?: boolean | null;
  snap_denial_date?: string | null;
}

/** Facts added in #33. Kept out of FactKey until lib/i18n.ts has labels for them (factLabels is
 * a Record<FactKey, string>); fold them in when the labels land. */
export type StudentFactKey =
  | "receiving_tanf"
  | "in_approved_ce_program"
  | "child_under_6"
  | "child_6_to_11_without_care"
  | "single_parent_child_under_12"
  | "meal_plan_meals_per_week"
  | "snap_denied"
  | "snap_denial_date";

export type FactKey = Exclude<keyof Facts, StudentFactKey>;

// ---------- Document extraction ----------

export type DocType = "dhs_notice" | "paystub" | "school_enrollment" | "medical_note" | "other";

/** Doc types added in #33 (backend DocType has them). The API can return these in doc_type.
 * Not yet in DocType because lib/i18n.ts docTypeLabels is a Record<DocType, string>; UploadStep
 * falls back to the raw value. Merge into DocType when the labels land. */
export type StudentDocType = "financial_aid_offer" | "snap_notice";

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
}

export interface ProgramResult {
  program: Program;
  status: Status;
  hits: RuleHit[];
  missing_facts: string[]; // Facts field names to ask about
  deadline?: string | null; // ISO date
}

export interface EvaluateRequest {
  facts: Facts;
}

export interface EvaluateResponse {
  results: ProgramResult[];
  rules_version: string;
  disclaimer: string;
  decided_by?: string; // always "rules-engine"
  decision_note?: string; // "Decision made by CoverageKeeper rules engine vX (...), not by AI."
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
  tamper?: boolean; // demo: corrupt one number so the guard visibly catches it
}

export interface GuardReport {
  checked: number; // quantities checked, across every draft
  verified: number; // quantities in the delivered reply, all traced to a source
  rejected: string[]; // quantities with no source, as written
  repaired: boolean; // the model fixed it on the second try
  fallback_used: boolean; // both drafts failed, so a template question was sent
  tampered: boolean; // the demo tamper switch was on
}

export interface InterviewResponse {
  reply: string;
  facts: Facts; // updated facts
  done: boolean; // true when the rules engine has what it needs
  guard?: GuardReport | null; // provenance guard result
}

// ---------- Packet ----------

export interface PacketRequest {
  facts: Facts;
  results: ProgramResult[];
  documents: ExtractedDocument[];
  lang: Lang;
  name?: string | null;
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
