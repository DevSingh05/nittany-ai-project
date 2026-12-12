// OFFLINE DEMO ONLY. Never use this for a real person: the server's rules engine is the only source of a result.
// Loaded only through lib/offline-demo.ts when NEXT_PUBLIC_USE_MOCKS=true.
//
// Offline twin of POST /api/rollup (backend/app/services/rollup.py). Same monthly sums and the same rule:
// a month meets the Medicaid work rule when hours reach 80 OR household income reaches $580 (MA-CE-HOURS and
// MA-CE-INCOME). It also copies the time model's window (backend/app/rules/time_model.py): the five full months
// before the renewal month, one qualifying month needed. It carries no source quotes: those come from the server.
// It only counts what the person typed. It never says coverage will be kept or lost.

import {
  CFR_552,
  INCOME_THRESHOLD,
  SCHOOL_HOURS_PER_CREDIT,
  WEEKS_PER_MONTH,
  WORK_HOURS_PER_MONTH,
} from "./ring1-constants";
import {
  MAX_MONTHS,
  MAX_SEASONAL_MONTHS,
  type MonthRow,
  type MonthStatus,
  type RollupEntry,
  type RollupHit,
  type RollupRequest,
  type RollupResponse,
  type RollupSummary,
} from "./ring1-rollup";
import type { BestMonth, HoldHarmless, TimeWindow, WorkRuleRenewal } from "./types";

const NOTE =
  "This adds up what you entered. It does not decide your coverage. DHS makes the decision. Either the hours or the income is enough for a month. You do not need both.";

// ---------- the time model, copied from backend/app/rules/time_model.py (dates from the PA policy pack) ----------
const NEW_RULES_RENEWALS_FROM = "2027-02"; // renewals due before this month use the old rules
const REQUIREMENT_STARTS = "2027-01";
const HOLD_HARMLESS_ENDS = "2027-06-30";
const ENFORCEMENT_STARTS = "2027-07-01";
const LOOKBACK_MONTHS = 6;

function shift(month: string, n: number): string {
  const [y, m] = month.split("-").map(Number);
  const i = y * 12 + (m - 1) + n;
  return `${String(Math.floor(i / 12)).padStart(4, "0")}-${String((i % 12) + 1).padStart(2, "0")}`;
}
const monthEnd = (month: string) => `${month}-${String(lastDay(month)).padStart(2, "0")}`;
type Stage = "old_rules" | "hold_harmless" | "enforced";
const stageOf = (month: string, firstNew: string): Stage =>
  month < firstNew ? "old_rules" : month <= HOLD_HARMLESS_ENDS.slice(0, 7) ? "hold_harmless" : "enforced";

function renewalWindow(due: string, last: string | null | undefined): TimeWindow | null {
  if (due < NEW_RULES_RENEWALS_FROM) return null;
  const oldest = shift(due, -LOOKBACK_MONTHS);
  let months = span(shift(oldest, 1), shift(due, -1));
  let edges = [oldest, due];
  if (last && last < due && last >= oldest) {
    months = months.filter((m) => m > last);
    edges = [last, due];
  }
  return {
    kind: "renewal",
    months,
    edge_months: edges,
    start: months.length ? `${months[0]}-01` : null,
    end: months.length ? monthEnd(months[months.length - 1]) : null,
    months_needed: 1,
  };
}

const r2 = (x: number) => Math.round((x + Number.EPSILON) * 100) / 100;
const MONTH_RE = /^\d{4}-(0[1-9]|1[0-2])$/;

function span(start: string, end: string): string[] {
  let [y, m] = start.split("-").map(Number);
  const [ey, em] = end.split("-").map(Number);
  const out: string[] = [];
  while (y < ey || (y === ey && m <= em)) {
    out.push(`${String(y).padStart(4, "0")}-${String(m).padStart(2, "0")}`);
    if (m === 12) {
      y += 1;
      m = 1;
    } else m += 1;
  }
  return out;
}

/** Returns an error message for an entry that cannot be counted, or null. */
export function entryError(e: RollupEntry): string | null {
  const seasonalOrSchool = e.kind === "seasonal" || e.kind === "school";
  if (seasonalOrSchool && !e.start_month) return "needs start_month";
  if (!seasonalOrSchool && !e.date && !e.start_month) return "needs a date or start_month";
  if (e.date && e.start_month) return "give a date or a month range, not both";
  if (e.date && !/^\d{4}-\d{2}-\d{2}$/.test(e.date)) return "bad date";
  if (e.start_month && !MONTH_RE.test(e.start_month)) return "bad start_month";
  if (e.end_month && !MONTH_RE.test(e.end_month)) return "bad end_month";
  if (e.start_month && e.end_month && e.end_month < e.start_month) return "end_month is before start_month";
  for (const v of [e.hours, e.pay, e.credit_hours]) if (v != null && !(v >= 0)) return "negative or invalid number";
  return null;
}

function monthsOf(e: RollupEntry): string[] {
  if (e.date) return [e.date.slice(0, 7)];
  return span(e.start_month!, e.end_month || e.start_month!);
}

interface Acc {
  work: number;
  school: number;
  vol: number;
  train: number;
  income: number;
  hoursComplete: boolean;
  incomeComplete: boolean;
}

const lastDay = (month: string) => {
  const [y, m] = month.split("-").map(Number);
  return new Date(Date.UTC(y, m, 0)).getUTCDate();
};

function citations(): { hours: RollupHit; income: RollupHit } {
  return {
    hours: {
      rule_id: "MA-CE-HOURS",
      title: `${WORK_HOURS_PER_MONTH} hours a month of work, volunteering or job training`,
      met: null,
      explanation: "",
      citation_url: CFR_552,
      evidence_needed: [
        "Pay stubs or a letter from your employer showing hours",
        "Letter from the place you volunteer or train showing hours",
      ],
    },
    income: {
      rule_id: "MA-CE-INCOME",
      title: `Monthly income of at least $${INCOME_THRESHOLD} (80 x federal minimum wage)`,
      met: null,
      explanation: "",
      citation_url: CFR_552,
      evidence_needed: ["Pay stubs or earnings statements for the month (gig app summaries count)"],
    },
  };
}

const money = (x: number) => `$${x.toLocaleString("en-US", { maximumFractionDigits: 2 })}`;

function buildRow(
  month: string,
  a: Acc | null,
  asOf: string | null | undefined,
  other: number | null | undefined,
  win: TimeWindow | null,
): MonthRow {
  const noEntries = a === null;
  const acc: Acc = a ?? { work: 0, school: 0, vol: 0, train: 0, income: 0, hoursComplete: false, incomeComplete: false };
  // Round each part first, as the backend does before the rules see the numbers.
  const totalKnown = r2(acc.work + acc.school) + r2(acc.vol) + r2(acc.train);

  // Same three-valued logic as the rules: true, false, or null when we cannot tell.
  let metHours: boolean | null = noEntries ? null : totalKnown >= WORK_HOURS_PER_MONTH;
  // Household income: own pay plus the rest of the household. Unknown rest: own pay can say yes, never no.
  const household = noEntries || other == null ? null : r2(acc.income + other);
  let metIncome: boolean | null = noEntries
    ? null
    : household != null
      ? household >= INCOME_THRESHOLD
      : r2(acc.income) >= INCOME_THRESHOLD
        ? true
        : null;
  if (!acc.hoursComplete && metHours === false) metHours = null;
  if (!acc.incomeComplete && metIncome === false) metIncome = null;

  // Any one way of complying is enough (engine status: compliant if any is met).
  const complies = metHours === true || metIncome === true;
  const unclear = metHours === null || metIncome === null;
  const partial = !!asOf && month === asOf.slice(0, 7) && Number(asOf.slice(8, 10)) < lastDay(month);

  let status: MonthStatus;
  if (complies) status = "met";
  else if (!unclear) status = partial ? "in_progress" : "below";
  else status = partial && !noEntries ? "in_progress" : "unknown";

  const total = r2(totalKnown);
  const cites = citations();
  const hours = {
    ...cites.hours,
    met: metHours,
    explanation: noEntries
      ? "We need your hours for this month."
      : `You entered about ${r2(totalKnown)} hours for this month. The rule needs ${WORK_HOURS_PER_MONTH}.`,
  };
  const income = {
    ...cites.income,
    met: metIncome,
    explanation: noEntries
      ? "We need your earnings for this month."
      : `You entered about ${money(r2(acc.income))} for this month. The income option needs at least $${INCOME_THRESHOLD}.`,
  };
  return {
    month,
    work_hours: r2(acc.work),
    school_hours: r2(acc.school),
    volunteer_hours: r2(acc.vol),
    training_hours: r2(acc.train),
    total_hours: total,
    income: r2(acc.income),
    household_income: household,
    in_window: !!win && win.months.includes(month),
    edge: !!win && win.edge_months.includes(month),
    hours_complete: acc.hoursComplete,
    income_complete: acc.incomeComplete,
    no_entries: noEntries,
    partial,
    status,
    counts_via: [...(metHours === true ? (["hours"] as const) : []), ...(metIncome === true ? (["income"] as const) : [])],
    shortfall_hours: !complies && metHours === false ? r2(Math.max(0, WORK_HOURS_PER_MONTH - total)) : null,
    shortfall_income: !complies && metIncome === false ? r2(Math.max(0, INCOME_THRESHOLD - (household ?? 0))) : null,
    hits: [hours, income],
  };
}

export const ROLLUP_RULES_VERSION = "offline";

function best(rows: MonthRow[], asOf: string, edge: boolean): BestMonth | null {
  const pool = rows.filter((r) => !r.no_entries && r.month <= asOf.slice(0, 7));
  if (!pool.length) return null;
  const key = (r: MonthRow): [number, number, string] => [r.status === "met" ? 1 : 0, r.total_hours, r.month];
  const row = pool.reduce((a, b) => {
    const [ka, kb] = [key(a), key(b)];
    return kb[0] > ka[0] || (kb[0] === ka[0] && (kb[1] > ka[1] || (kb[1] === ka[1] && kb[2] > ka[2]))) ? b : a;
  });
  return {
    month: row.month,
    total_hours: row.total_hours,
    household_income: row.household_income,
    qualifies: row.status === "met",
    in_window: !edge,
    via: row.counts_via.map((v) => (v === "hours" ? "MA-CE-HOURS" : "MA-CE-INCOME")),
  };
}

export function rollupLocal(req: RollupRequest): RollupResponse {
  const asOf = req.as_of ?? new Date().toISOString().slice(0, 10);
  let win: TimeWindow | null = null;
  let stage: Stage | null = null;
  let hold: HoldHarmless | null = null;
  let workRule: WorkRuleRenewal | null = null;
  const due = req.renewal_month;
  const applying = due ? null : req.applying_month;
  if (due) {
    stage = stageOf(due, NEW_RULES_RENEWALS_FROM);
    win = renewalWindow(due, req.last_renewal_month);
    if (stage === "enforced") workRule = { month: due, date: null, is_next_renewal: true };
    else if (stage === "hold_harmless") workRule = { month: shift(due, 6), date: null, is_next_renewal: false };
    else if (due >= "2026-09") workRule = { month: shift(due, 12), date: null, is_next_renewal: false };
  } else if (applying) {
    stage = stageOf(applying, REQUIREMENT_STARTS);
    if (stage !== "old_rules") {
      const m = shift(applying, -1);
      win = { kind: "application", months: [m], edge_months: [], start: `${m}-01`, end: monthEnd(m), months_needed: 1 };
    }
  }
  if (stage) {
    hold = {
      protected: stage === "old_rules" ? null : stage === "hold_harmless",
      stage,
      basis: due ? "renewal" : "application",
      until: HOLD_HARMLESS_ENDS,
      enforcement_starts: ENFORCEMENT_STARTS,
      over: asOf > HOLD_HARMLESS_ENDS,
    };
  }
  const empty: RollupResponse = {
    months: [],
    hours_threshold: WORK_HOURS_PER_MONTH,
    income_threshold: INCOME_THRESHOLD,
    months_met: [],
    months_below: [],
    months_unknown: [],
    months_in_progress: [],
    summary: "empty",
    window: win,
    best_month: null,
    best_month_proof: null,
    open_months: win ? win.months.filter((m) => monthEnd(m) >= asOf) : [],
    hold_harmless: hold,
    work_rule_renewal: workRule,
    as_of: asOf,
    note: NOTE,
    rules_version: ROLLUP_RULES_VERSION,
    decided_by: "rules-engine",
  };
  const acc = new Map<string, Acc>();
  const spans: string[][] = [];
  for (const e of req.entries) {
    const err = entryError(e);
    if (err) throw new Error(`${e.kind}: ${err}`);
    const months = monthsOf(e);
    const limit = e.kind === "seasonal" ? MAX_SEASONAL_MONTHS : MAX_MONTHS;
    if (months.length > limit) throw new Error(`${e.kind} range is longer than ${limit} months`);
    spans.push(months);
    const share = e.kind === "seasonal" ? months.length : 1;
    for (const m of months) {
      const a = acc.get(m) ?? { work: 0, school: 0, vol: 0, train: 0, income: 0, hoursComplete: true, incomeComplete: true };
      acc.set(m, a);
      if (e.kind === "school") {
        if (e.credit_hours == null) a.hoursComplete = false;
        else a.school += e.credit_hours * SCHOOL_HOURS_PER_CREDIT * WEEKS_PER_MONTH;
        continue;
      }
      if (e.hours == null) a.hoursComplete = false;
      else {
        const h = e.hours / share;
        if (e.kind === "shift" || e.kind === "seasonal") a.work += h;
        else if (e.kind === "volunteer") a.vol += h;
        else a.train += h;
      }
      if (e.kind === "shift" || e.kind === "seasonal") {
        if (e.pay == null) a.incomeComplete = false;
        else a.income += e.pay / share;
      }
    }
  }
  if (!acc.size) return empty;
  const first = spans.map((s) => s[0]).sort()[0];
  const last = spans.map((s) => s[s.length - 1]).sort().at(-1)!;
  const all = span(first, last);
  if (all.length > MAX_MONTHS) throw new Error(`entries cover more than ${MAX_MONTHS} months`);
  const months = all.map((m) => buildRow(m, acc.get(m) ?? null, asOf, req.other_household_income, win));
  const pick = (s: MonthStatus) => months.filter((m) => m.status === s).map((m) => m.month);
  let top: BestMonth | null = null;
  let summary: RollupSummary;
  if (stage === "old_rules") summary = due ? "old_rules" : "before_start";
  else if (!win) {
    summary = "no_window";
    top = best(months, asOf, false);
  } else {
    top = best(months.filter((m) => m.in_window), asOf, false);
    if (top?.qualifies) summary = "met";
    else {
      const onEdge = best(months.filter((m) => m.edge), asOf, true);
      if (onEdge?.qualifies) {
        top = onEdge;
        summary = "edge_only";
      } else summary = "not_yet";
    }
  }
  const topRow = top ? months.find((m) => m.month === top.month) : undefined;
  return {
    ...empty,
    months,
    summary,
    best_month: top,
    best_month_proof: topRow ? (topRow.work_hours > 0 || topRow.income > 0 ? "paystub" : "letter") : null,
    months_met: pick("met"),
    months_below: pick("below"),
    months_unknown: pick("unknown"),
    months_in_progress: pick("in_progress"),
  };
}
