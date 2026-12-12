// Shapes for POST /api/explain and POST /api/whatif (see backend/app/rules/explain.py).
import type { Program, SourceStatus, Status } from "./types";

export type TraceResult = "met" | "not_met" | "unknown";
export type TraceRole = "decided" | "supporting" | "needs_fact" | "not_applicable";

export interface TraceRule {
  rule_id: string;
  title: string;
  program: Program;
  kind: string;
  result: TraceResult;
  fired: boolean; // helped decide the program's verdict
  role: TraceRole;
  facts_used: Record<string, unknown>;
  facts_missing: string[]; // unknown facts that would change the program's status
  citation_url: string;
  source_url: string;
  reason: string;
  source_status?: SourceStatus; // how settled the rule's source is. Missing means "current".
}

export interface TraceProgram {
  program: Program;
  status: Status;
  deciding_rule_ids: string[];
  missing_facts: string[];
  caveats?: SourceStatus[]; // see ProgramResult.caveats
}

export interface ExplainResponse {
  verdict: Status;
  summary: string;
  programs: TraceProgram[];
  rules: TraceRule[]; // deciding rules first
  rules_version: string;
  decided_by: string;
  note: string;
}

export interface ChangedRule {
  rule_id: string;
  title: string;
  program: Program;
  before: TraceResult | "not_shown";
  after: TraceResult | "not_shown";
  fired_before: boolean;
  fired_after: boolean;
}

export interface WhatIfResponse {
  before: ExplainResponse;
  after: ExplainResponse;
  changed_rules: ChangedRule[];
  verdict_changed: boolean;
  explanation: string;
  applied_changes: Record<string, unknown>;
  decided_by: string;
}
