// Request and response shapes for POST /api/rollup (backend/app/services/rollup.py), plus the limits the form checks.
// The monthly sums and the rule (80 hours OR $580 for a month) are computed by the server. The offline twin
// used by the offline demo build lives in lib/ring1-rollup-mock.ts.

export type ActivityKind = "shift" | "seasonal" | "school" | "volunteer" | "training";

export interface RollupEntry {
  kind: ActivityKind;
  date?: string | null; // YYYY-MM-DD, one day
  start_month?: string | null; // YYYY-MM
  end_month?: string | null;
  hours?: number | null; // null or missing = unknown, never zero
  pay?: number | null;
  credit_hours?: number | null;
}

export interface RollupRequest {
  entries: RollupEntry[];
  as_of?: string | null;
}

export interface RollupHit {
  rule_id: string;
  title: string;
  met: boolean | null;
  explanation: string;
  citation_url: string;
  evidence_needed: string[];
}

export type MonthStatus = "met" | "short" | "unknown" | "in_progress";

export interface MonthRow {
  month: string;
  work_hours: number;
  school_hours: number;
  volunteer_hours: number;
  training_hours: number;
  total_hours: number;
  income: number;
  hours_complete: boolean;
  income_complete: boolean;
  no_entries: boolean;
  partial: boolean;
  status: MonthStatus;
  counts_via: ("hours" | "income")[];
  shortfall_hours: number | null;
  shortfall_income: number | null;
  hits: RollupHit[];
}

export interface RollupResponse {
  months: MonthRow[];
  hours_threshold: number;
  income_threshold: number;
  months_met: string[];
  months_short: string[];
  months_unknown: string[];
  months_in_progress: string[];
  note: string;
  rules_version: string;
  decided_by: string;
}

export const MAX_MONTHS = 36;
export const MAX_SEASONAL_MONTHS = 12;
