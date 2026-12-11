// Offline twin of POST /api/rollup (backend/app/services/rollup.py). Same monthly sums and the same rule:
// a month meets the Medicaid work rule when hours reach 80 OR earnings reach $580 (MA-CE-HOURS and
// MA-CE-INCOME). It only counts what the person typed. It never says coverage will be kept or lost.

import {
  CFR_552,
  INCOME_THRESHOLD,
  SCHOOL_HOURS_PER_CREDIT,
  WEEKS_PER_MONTH,
  WORK_HOURS_PER_MONTH,
} from "./ring1-constants";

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

const NOTE =
  "This adds up what you entered. It does not decide your coverage. Either the hours or the income is enough for a month, you do not need both.";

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

function buildRow(month: string, a: Acc | null, asOf: string | null | undefined): MonthRow {
  const noEntries = a === null;
  const acc: Acc = a ?? { work: 0, school: 0, vol: 0, train: 0, income: 0, hoursComplete: false, incomeComplete: false };
  // Round each part first, as the backend does before the rules see the numbers.
  const totalKnown = r2(acc.work + acc.school) + r2(acc.vol) + r2(acc.train);

  // Same three-valued logic as the rules: true, false, or null when we cannot tell.
  let metHours: boolean | null = noEntries ? null : totalKnown >= WORK_HOURS_PER_MONTH;
  let metIncome: boolean | null = noEntries ? null : r2(acc.income) >= INCOME_THRESHOLD;
  if (!acc.hoursComplete && metHours === false) metHours = null;
  if (!acc.incomeComplete && metIncome === false) metIncome = null;

  // Any one way of complying is enough (engine status: compliant if any is met).
  const complies = metHours === true || metIncome === true;
  const unclear = metHours === null || metIncome === null;
  const partial = !!asOf && month === asOf.slice(0, 7) && Number(asOf.slice(8, 10)) < lastDay(month);

  let status: MonthStatus;
  if (complies) status = "met";
  else if (!unclear) status = partial ? "in_progress" : "short";
  else status = partial && !noEntries ? "in_progress" : "unknown";

  const short = !complies && !unclear;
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
    hours_complete: acc.hoursComplete,
    income_complete: acc.incomeComplete,
    no_entries: noEntries,
    partial,
    status,
    counts_via: [...(metHours === true ? (["hours"] as const) : []), ...(metIncome === true ? (["income"] as const) : [])],
    shortfall_hours: short ? r2(Math.max(0, WORK_HOURS_PER_MONTH - total)) : null,
    shortfall_income: short ? r2(Math.max(0, INCOME_THRESHOLD - acc.income)) : null,
    hits: [hours, income],
  };
}

export const ROLLUP_RULES_VERSION = "offline";

export function rollupLocal(req: RollupRequest): RollupResponse {
  const empty: RollupResponse = {
    months: [],
    hours_threshold: WORK_HOURS_PER_MONTH,
    income_threshold: INCOME_THRESHOLD,
    months_met: [],
    months_short: [],
    months_unknown: [],
    months_in_progress: [],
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
  const months = all.map((m) => buildRow(m, acc.get(m) ?? null, req.as_of));
  const pick = (s: MonthStatus) => months.filter((m) => m.status === s).map((m) => m.month);
  return {
    ...empty,
    months,
    months_met: pick("met"),
    months_short: pick("short"),
    months_unknown: pick("unknown"),
    months_in_progress: pick("in_progress"),
  };
}
