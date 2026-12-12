// OFFLINE DEMO ONLY (see lib/mock.ts). Reached only through lib/offline-demo.ts when NEXT_PUBLIC_USE_MOCKS=true.
// Offline stand-ins for POST /api/explain and POST /api/whatif.
// They read the same demo rules that power mockEvaluate (lib/mock.ts), so the trace always agrees with the
// result cards. The logic mirrors backend/app/rules/explain.py: deciding rules first, facts read per rule,
// and "missing" facts found by trying sample values through the rules.
import type { ExplainResponse, TraceProgram, TraceRole, TraceRule, WhatIfResponse, ChangedRule } from "./explain-types";
import { evaluateMedicaid, evaluateSnap } from "./mock";
import type { Facts, Program, ProgramResult, RuleHit, Status } from "./types";

const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

type Kind = "exemption" | "compliance" | "gate";

// Facts each demo rule reads (kept next to the rules in lib/mock.ts).
const RULE_INFO: Record<string, { kind: Kind; reads: string[] }> = {
  "MA-EX-AGE": { kind: "exemption", reads: ["age"] },
  "MA-WORK-80": {
    kind: "compliance",
    reads: ["monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours"],
  },
  "MA-INCOME-580": { kind: "compliance", reads: ["monthly_earned_income"] },
  "MA-SCHOOL-HALF": { kind: "compliance", reads: ["enrolled_in_school", "school_enrollment_level"] },
  "MA-EX-CAREGIVER": { kind: "exemption", reads: ["caregiver_of_disabled_person"] },
  "MA-EX-HEALTH": { kind: "exemption", reads: ["medically_frail", "has_disability"] },
  "MA-EX-PARENT": { kind: "exemption", reads: ["parent_of_child_under_14"] },
  "SNAP-ABAWD-80": {
    kind: "compliance",
    reads: ["monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours", "monthly_earned_income"],
  },
  "SNAP-EX-CAREGIVER": { kind: "exemption", reads: ["caregiver_of_disabled_person"] },
  "SNAP-EX-HEALTH": { kind: "exemption", reads: ["medically_frail", "has_disability"] },
  "SNAP-EX-PARENT": { kind: "exemption", reads: ["parent_of_child_under_14", "parent_of_child_under_18"] },
  "SNAP-STUDENT": { kind: "gate", reads: ["enrolled_in_school", "school_enrollment_level"] },
};

const PROBES: Record<string, unknown[]> = {
  age: [17, 30, 55],
  monthly_work_hours: [0, 40, 100],
  monthly_volunteer_hours: [0, 40, 100],
  monthly_job_training_hours: [0, 40, 100],
  monthly_earned_income: [0, 300, 2000],
  school_enrollment_level: ["full_time", "half_time", "less_than_half_time"],
};

const RISK_ORDER: Status[] = ["at_risk", "needs_info", "compliant", "exempt"];
const KIND_ORDER: Record<Kind, number> = { gate: 0, compliance: 1, exemption: 2 };
const ROLE_ORDER: Record<TraceRole, number> = { decided: 0, supporting: 1, needs_fact: 2, not_applicable: 3 };

function evalProgram(f: Facts, program: Program): ProgramResult {
  return program === "snap" ? evaluateSnap(f) : evaluateMedicaid(f);
}

function programsOf(f: Facts): Program[] {
  return f.programs?.length ? f.programs : ["medicaid"];
}

function deciding(res: ProgramResult): string[] {
  const info = (h: RuleHit) => RULE_INFO[h.rule_id]?.kind ?? "exemption";
  const pick = (pred: (h: RuleHit, k: Kind) => boolean) =>
    res.hits
      .filter((h) => pred(h, info(h)))
      .sort((a, b) => KIND_ORDER[info(a)] - KIND_ORDER[info(b)])
      .map((h) => h.rule_id);
  if (res.status === "exempt") return pick((h, k) => k === "exemption" && h.met === true);
  if (res.status === "compliant") return pick((h, k) => k === "compliance" && h.met === true);
  if (res.status === "needs_info") {
    const gates = pick((h, k) => k === "gate" && h.met === null);
    return gates.length ? gates : pick((h) => h.met === null);
  }
  return pick((h, k) => k !== "gate" && h.met !== true);
}

function flips(f: Facts, program: Program, field: string, cache: Map<string, boolean>): boolean {
  const key = `${program}:${field}`;
  const hit = cache.get(key);
  if (hit !== undefined) return hit;
  const base = evalProgram(f, program).status;
  const probes = PROBES[field] ?? [true, false];
  const out = probes.some((p) => evalProgram({ ...f, [field]: p }, program).status !== base);
  cache.set(key, out);
  return out;
}

function buildTrace(f: Facts): ExplainResponse {
  const programs = programsOf(f);
  const cache = new Map<string, boolean>();
  const facts = f as Record<string, unknown>;
  const traceRows: { group: number; prog: number; pos: number; rule: TraceRule }[] = [];
  const progs: TraceProgram[] = [];

  programs.forEach((program, prog) => {
    const res = evalProgram(f, program);
    const decidingIds = deciding(res);
    progs.push({ program, status: res.status, deciding_rule_ids: decidingIds, missing_facts: res.missing_facts });
    res.hits.forEach((h, idx) => {
      const info = RULE_INFO[h.rule_id] ?? { kind: "exemption" as Kind, reads: [] };
      const fired = decidingIds.includes(h.rule_id) && h.met !== null;
      const role: TraceRole = fired ? "decided" : h.met === true ? "supporting" : h.met === null ? "needs_fact" : "not_applicable";
      const used: Record<string, unknown> = {};
      for (const k of info.reads) if (facts[k] != null) used[k] = facts[k];
      const missing = info.reads.filter((k) => facts[k] == null && flips(f, program, k, cache));
      traceRows.push({
        group: ROLE_ORDER[role],
        prog,
        pos: fired ? decidingIds.indexOf(h.rule_id) : idx,
        rule: {
          rule_id: h.rule_id,
          title: h.title,
          program,
          kind: info.kind,
          result: h.met === true ? "met" : h.met === false ? "not_met" : "unknown",
          fired,
          role,
          facts_used: used,
          facts_missing: missing,
          citation_url: h.citation_url,
          source_url: h.citation_url,
          reason: h.explanation,
        },
      });
    });
  });

  traceRows.sort((a, b) => a.group - b.group || a.prog - b.prog || a.pos - b.pos);
  const rules = traceRows.map((r) => r.rule);
  const verdict = progs.map((p) => p.status).sort((a, b) => RISK_ORDER.indexOf(a) - RISK_ORDER.indexOf(b))[0] ?? "needs_info";
  const names: Record<Program, string> = { medicaid: "Medicaid", snap: "SNAP" };
  const summary = progs
    .map((p) => {
      const first = rules.find((r) => r.rule_id === p.deciding_rule_ids[0] && r.program === p.program);
      if (p.status === "exempt")
        return `${names[p.program]}: based on what you told us, this exemption appears to apply: ${first?.title ?? "an exemption"}.`;
      if (p.status === "compliant")
        return `${names[p.program]}: based on what you told us, you appear to meet the work rule this way: ${first?.title ?? "a way to comply"}.`;
      if (p.status === "needs_info") return `${names[p.program]}: we can't tell yet. The demo rules still need a few more facts.`;
      return `${names[p.program]}: based on what you told us, we did not find an exemption or a way you meet the work rule yet.`;
    })
    .concat(progs.length ? ["DHS makes the decision."] : [])
    .join(" ");
  return {
    verdict,
    summary,
    programs: progs,
    rules,
    rules_version: "demo-2026.12",
    decided_by: "rules-engine",
    note: "The demo rules checked this, not AI. The AI model only reads documents and asks questions. DHS makes the decision.",
  };
}

export async function mockExplain(facts: Facts): Promise<ExplainResponse> {
  await wait(250);
  return buildTrace(facts);
}

export async function mockWhatIf(facts: Facts, changes: Record<string, unknown>): Promise<WhatIfResponse> {
  await wait(250);
  const after = buildTrace({ ...facts, ...changes } as Facts);
  const before = buildTrace(facts);
  const key = (r: TraceRule) => `${r.program}:${r.rule_id}`;
  const b = new Map(before.rules.map((r) => [key(r), r]));
  const a = new Map(after.rules.map((r) => [key(r), r]));
  const changed: ChangedRule[] = [];
  for (const k of new Set([...a.keys(), ...b.keys()])) {
    const rb = b.get(k);
    const ra = a.get(k);
    const src = (ra ?? rb) as TraceRule;
    const resB = rb?.result ?? "not_shown";
    const resA = ra?.result ?? "not_shown";
    const fb = Boolean(rb?.fired);
    const fa = Boolean(ra?.fired);
    if (resB !== resA || fb !== fa) {
      changed.push({
        rule_id: src.rule_id,
        title: src.title,
        program: src.program,
        before: resB,
        after: resA,
        fired_before: fb,
        fired_after: fa,
      });
    }
  }
  changed.sort((x, y) => Number(!(y.fired_before || y.fired_after)) - Number(!(x.fired_before || x.fired_after)));
  const flipped =
    before.verdict !== after.verdict ||
    before.programs.some((p, i) => p.status !== after.programs[i]?.status);
  return {
    before,
    after,
    changed_rules: changed,
    verdict_changed: flipped,
    explanation: flipped ? "The verdict changes with this edit." : "The verdict stays the same with this edit.",
    applied_changes: changes,
    decided_by: "rules-engine",
  };
}
