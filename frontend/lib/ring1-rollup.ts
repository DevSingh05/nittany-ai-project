// Request and response shapes for POST /api/rollup (backend/app/services/rollup.py), plus the limits the form checks.
// The monthly sums, the rule (80 hours OR $580 of household income for a month) and the months that count for a
// renewal are computed by the server. The offline twin used by the offline demo build lives in lib/ring1-rollup-mock.ts.

import type { BestMonth, HoldHarmless, TimeWindow, WorkRuleRenewal } from "./types";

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
  // The time model's inputs (issue #85). Without them the server cannot say which months count.
  renewal_month?: string | null; // YYYY-MM, next Medicaid renewal due
  last_renewal_month?: string | null;
  applying_month?: string | null; // new applicants
  other_household_income?: number | null; // monthly, before taxes. null = unknown
}

export interface RollupHit {
  rule_id: string;
  title: string;
  met: boolean | null;
  explanation: string;
  citation_url: string;
  evidence_needed: string[];
}

// "below" is not a failure: a renewing enrollee needs one month that meets the rule, not every month.
export type MonthStatus = "met" | "below" | "unknown" | "in_progress";

export interface MonthRow {
  month: string;
  work_hours: number;
  school_hours: number;
  volunteer_hours: number;
  training_hours: number;
  total_hours: number;
  income: number; // the person's own pay
  household_income: number | null; // own pay plus the rest of the household. null = unknown
  in_window: boolean; // one of the months that count
  edge: boolean; // DHS has not said whether this month counts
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

export type RollupSummary = "met" | "not_yet" | "edge_only" | "no_window" | "old_rules" | "before_start" | "empty";

export interface RollupResponse {
  months: MonthRow[];
  hours_threshold: number;
  income_threshold: number;
  months_met: string[];
  months_below: string[];
  months_unknown: string[];
  months_in_progress: string[];
  summary: RollupSummary;
  window: TimeWindow | null;
  best_month: BestMonth | null;
  best_month_proof: "paystub" | "letter" | null;
  open_months: string[];
  hold_harmless: HoldHarmless | null;
  work_rule_renewal: WorkRuleRenewal | null;
  as_of: string;
  note: string;
  rules_version: string;
  decided_by: string;
}

export const MAX_MONTHS = 36;
export const MAX_SEASONAL_MONTHS = 12;
