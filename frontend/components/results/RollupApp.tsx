"use client";

import {
  ArrowLeft,
  CircleCheck,
  CircleHelp,
  ExternalLink,
  Hourglass,
  Info,
  Minus,
  Plus,
  ShieldCheck,
  Trash2,
  TriangleAlert,
} from "lucide-react";
import Link from "next/link";
import { useRef, useState, useSyncExternalStore } from "react";
import { t } from "@/lib/i18n";
import { r1 } from "@/lib/ring1-copy";
import { rollup } from "@/lib/ring1-api";
import { INCOME_THRESHOLD, WORK_HOURS_PER_MONTH } from "@/lib/ring1-constants";
import {
  MAX_MONTHS,
  MAX_SEASONAL_MONTHS,
  type ActivityKind,
  type MonthRow,
  type MonthStatus,
  type RollupEntry,
  type RollupRequest,
  type RollupResponse,
} from "@/lib/ring1-rollup";
import type { Cite, Lang } from "@/lib/types";
import { errorMessage } from "@/lib/errors";
import { OfflineDemoBanner } from "@/components/shared/OfflineDemoBanner";
import { Button, ErrorNotice, PageHeader, Spinner } from "@/components/shared/ui";

const noopSubscribe = () => () => {};
function useUrlLang(): Lang {
  return useSyncExternalStore(
    noopSubscribe,
    () => (new URLSearchParams(window.location.search).get("lang") === "es" ? "es" : "en"),
    () => "en",
  );
}

const KINDS: { value: ActivityKind; label: Parameters<typeof r1>[1] }[] = [
  { value: "shift", label: "kindShift" },
  { value: "seasonal", label: "kindSeasonal" },
  { value: "school", label: "kindSchool" },
  { value: "volunteer", label: "kindVolunteer" },
  { value: "training", label: "kindTraining" },
];

const todayIso = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
};

function monthLabel(month: string, lang: Lang): string {
  const [y, m] = month.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString(lang === "es" ? "es-US" : "en-US", {
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

function dayLabel(iso: string, lang: Lang): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString(lang === "es" ? "es-US" : "en-US", {
    month: "long",
    day: "numeric",
    year: "numeric",
    timeZone: "UTC",
  });
}

/** What the person told us about their renewal and household. Blank means not known. */
interface About {
  renewalMonth: string;
  lastRenewalMonth: string;
  applyingMonth: string;
  otherIncome: string;
}
const NO_ABOUT: About = { renewalMonth: "", lastRenewalMonth: "", applyingMonth: "", otherIncome: "" };

const num = (s: string): number | null | "bad" => {
  if (s.trim() === "") return null;
  const n = Number(s);
  return Number.isFinite(n) && n >= 0 ? n : "bad";
};

// A sample log, dated before the demo's "today" (December 12, 2026). The renewal is due in March 2027, so the
// months that count are October 2026 through February 2027. November is the one month that meets the rule.
const EXAMPLE: RollupEntry[] = [
  { kind: "shift", date: "2026-09-11", hours: 30, pay: 240 },
  { kind: "shift", date: "2026-10-09", hours: 30, pay: 240 },
  { kind: "shift", date: "2026-10-23", hours: 28, pay: 224 },
  { kind: "volunteer", date: "2026-10-17", hours: 10 },
  { kind: "shift", date: "2026-11-06", hours: 46, pay: 368 },
  { kind: "shift", date: "2026-11-20", hours: 44, pay: 352 },
  { kind: "shift", date: "2026-12-04", hours: 24, pay: 192 },
];
const EXAMPLE_ABOUT: About = { renewalMonth: "2027-03", lastRenewalMonth: "", applyingMonth: "", otherIncome: "0" };

export function RollupApp() {
  const urlLang = useUrlLang();
  const [choice, setChoice] = useState<Lang | null>(null);
  const lang: Lang = choice ?? urlLang;

  const [entries, setEntries] = useState<RollupEntry[]>([]);
  const [result, setResult] = useState<RollupResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const seq = useRef(0);

  // form
  const [kind, setKind] = useState<ActivityKind>("shift");
  const [date, setDate] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [hours, setHours] = useState("");
  const [pay, setPay] = useState("");
  const [credits, setCredits] = useState("");
  const [formError, setFormError] = useState<string | null>(null);
  const [about, setAbout] = useState<About>(NO_ABOUT);

  async function run(next: RollupEntry[], who: About = about) {
    const id = ++seq.current;
    setError(null);
    if (!next.length) {
      setResult(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const other = num(who.otherIncome);
      const req: RollupRequest = {
        entries: next,
        as_of: todayIso(),
        renewal_month: who.renewalMonth || null,
        last_renewal_month: who.lastRenewalMonth || null,
        // A renewal month wins: the person already has Medicaid.
        applying_month: who.renewalMonth ? null : who.applyingMonth || null,
        other_household_income: other === "bad" ? null : other,
      };
      const res = await rollup(req);
      if (id !== seq.current) return;
      setResult(res.data);
    } catch (e) {
      if (id !== seq.current) return;
      // Drop the last totals: they were for a different list, so they must not sit beside this error.
      setResult(null);
      setError(errorMessage(lang, e));
    } finally {
      if (id === seq.current) setLoading(false);
    }
  }

  const monthly = kind === "seasonal" || kind === "school";

  function submit(ev: React.FormEvent) {
    ev.preventDefault();
    const h = num(hours);
    const p = num(pay);
    const c = num(credits);
    if (h === "bad" || p === "bad" || c === "bad") return setFormError(r1(lang, "badNumber"));
    let entry: RollupEntry;
    if (monthly) {
      if (!start) return setFormError(r1(lang, "needMonth"));
      if (end && end < start) return setFormError(r1(lang, "badRange"));
      const span = end ? monthsBetween(start, end) : 1;
      if (span > (kind === "seasonal" ? MAX_SEASONAL_MONTHS : MAX_MONTHS)) return setFormError(r1(lang, "tooLong"));
      entry =
        kind === "school"
          ? { kind, start_month: start, end_month: end || start, credit_hours: c }
          : { kind, start_month: start, end_month: end || start, hours: h, pay: p };
    } else {
      if (!date) return setFormError(r1(lang, "needDate"));
      entry = kind === "shift" ? { kind, date, hours: h, pay: p } : { kind, date, hours: h };
    }
    setFormError(null);
    const next = [...entries, entry];
    setEntries(next);
    setHours("");
    setPay("");
    setCredits("");
    void run(next);
  }

  function removeAt(i: number) {
    const next = entries.filter((_, j) => j !== i);
    setEntries(next);
    void run(next);
  }

  function load(next: RollupEntry[], who: About = about) {
    setEntries(next);
    setAbout(who);
    void run(next, who);
  }

  function changeAbout(patch: Partial<About>, rerun = true) {
    const who = { ...about, ...patch };
    setAbout(who);
    if (rerun) void run(entries, who);
  }

  const inputCls =
    "min-h-12 w-full rounded-xl border border-line-strong bg-surface px-4 text-base text-ink focus:border-brand";

  return (
    <>
      <header className="sticky top-0 z-40 border-b border-line/80 bg-background/90 backdrop-blur-md">
        <OfflineDemoBanner lang={lang} />
        <div className="mx-auto flex max-w-5xl items-center gap-2 px-4 py-2.5 sm:gap-3 sm:px-6">
          <Link href="/" className="flex min-h-11 items-center gap-2.5 rounded-lg font-semibold text-ink">
            <span className="flex size-9 items-center justify-center rounded-[10px] bg-brand text-white shadow-sm">
              <ShieldCheck aria-hidden className="size-5" />
            </span>
            <span className="font-display text-base font-semibold tracking-tight sm:text-lg">{t(lang, "appName")}</span>
          </Link>
          <div
            role="group"
            aria-label={r1(lang, "language")}
            className="ml-auto flex shrink-0 items-center gap-0.5 rounded-xl border border-line bg-surface p-1"
          >
            {(["en", "es"] as const).map((l) => (
              <button
                key={l}
                type="button"
                lang={l}
                aria-pressed={lang === l}
                onClick={() => setChoice(l)}
                className={`min-h-9 min-w-11 rounded-lg px-2.5 text-sm sm:px-3 font-semibold transition-colors ${
                  lang === l ? "bg-ink text-white" : "text-ink hover:bg-sand"
                }`}
              >
                <span aria-hidden className="sm:hidden">
                  {l.toUpperCase()}
                </span>
                <span className="sr-only sm:not-sr-only">{l === "en" ? "English" : "Español"}</span>
              </button>
            ))}
          </div>
        </div>
      </header>

      <main id="main" className="mx-auto flex w-full max-w-5xl flex-col gap-6 px-4 py-8 sm:px-6">
        <Link
          href="/"
          className="inline-flex min-h-11 items-center gap-1 self-start font-semibold text-brand underline-offset-4 hover:underline"
        >
          <ArrowLeft aria-hidden className="size-4" />
          {r1(lang, "rollupBack")}
        </Link>
        <PageHeader title={r1(lang, "rollupTitle")} intro={r1(lang, "rollupIntro")} />

        {lang === "es" && (
          <p className="flex items-start gap-2 rounded-xl bg-sky-50 p-3 text-sm text-sky-950">
            <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
            <span>
              {t(lang, "englishOnlyNote")} {r1(lang, "machineNote")}
            </span>
          </p>
        )}

        <section aria-labelledby="rule-heading" className="flex flex-col gap-2 rounded-2xl bg-sand p-4 text-ink">
          <h2 id="rule-heading" className="font-semibold">
            {r1(lang, "ruleBox")}
          </h2>
          <p>
            {r1(lang, "ruleHousehold", {
              hours: r1(lang, "hoursUnit", { n: WORK_HOURS_PER_MONTH }),
              income: `$${INCOME_THRESHOLD}`,
            })}
          </p>
          <p className="font-semibold">{r1(lang, "oneMonthRule")}</p>
          <p className="text-sm text-muted">{r1(lang, "privacy")}</p>
        </section>

        <section
          aria-labelledby="about-heading"
          className="flex flex-col gap-4 rounded-2xl border border-line bg-surface p-5"
        >
          <h2 id="about-heading" className="font-display text-xl font-semibold text-ink">
            {r1(lang, "aboutTitle")}
          </h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="flex flex-col gap-1">
              <label htmlFor="a-renewal" className="font-medium text-ink">
                {r1(lang, "renewalMonth")}
              </label>
              <input
                id="a-renewal"
                type="month"
                value={about.renewalMonth}
                onChange={(e) => changeAbout({ renewalMonth: e.target.value })}
                aria-describedby="a-renewal-help"
                className={inputCls}
              />
              <p id="a-renewal-help" className="text-sm text-muted">
                {r1(lang, "renewalMonthHelp")}
              </p>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="a-other" className="font-medium text-ink">
                {r1(lang, "otherIncome")}
              </label>
              <input
                id="a-other"
                inputMode="decimal"
                value={about.otherIncome}
                onChange={(e) => changeAbout({ otherIncome: e.target.value }, false)}
                onBlur={() => void run(entries)}
                aria-describedby="a-other-help"
                className={inputCls}
              />
              <p id="a-other-help" className="text-sm text-muted">
                {r1(lang, "otherIncomeHelp")}
              </p>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="a-last" className="font-medium text-ink">
                {r1(lang, "lastRenewalMonth")}
              </label>
              <input
                id="a-last"
                type="month"
                value={about.lastRenewalMonth}
                onChange={(e) => changeAbout({ lastRenewalMonth: e.target.value })}
                aria-describedby="a-last-help"
                className={inputCls}
              />
              <p id="a-last-help" className="text-sm text-muted">
                {r1(lang, "lastRenewalHelp")}
              </p>
            </div>
            <div className="flex flex-col gap-1">
              <label htmlFor="a-apply" className="font-medium text-ink">
                {r1(lang, "applyingMonth")}
              </label>
              <input
                id="a-apply"
                type="month"
                value={about.applyingMonth}
                onChange={(e) => changeAbout({ applyingMonth: e.target.value })}
                aria-describedby="a-apply-help"
                className={inputCls}
              />
              <p id="a-apply-help" className="text-sm text-muted">
                {r1(lang, "applyingHelp")}
              </p>
            </div>
          </div>
        </section>

        <section
          aria-labelledby="add-heading"
          className="flex flex-col gap-4 rounded-2xl border border-line bg-surface p-5"
        >
          <h2 id="add-heading" className="font-display text-xl font-semibold text-ink">
            {r1(lang, "addTitle")}
          </h2>
          <form onSubmit={submit} className="flex flex-col gap-4" noValidate>
            <div className="flex flex-col gap-1">
              <label htmlFor="r-kind" className="font-medium text-ink">
                {r1(lang, "kind")}
              </label>
              <select id="r-kind" value={kind} onChange={(e) => setKind(e.target.value as ActivityKind)} className={inputCls}>
                {KINDS.map((k) => (
                  <option key={k.value} value={k.value}>
                    {r1(lang, k.label)}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              {monthly ? (
                <>
                  <div className="flex flex-col gap-1">
                    <label htmlFor="r-start" className="font-medium text-ink">
                      {r1(lang, "startMonth")}
                    </label>
                    <input id="r-start" type="month" value={start} onChange={(e) => setStart(e.target.value)} className={inputCls} />
                  </div>
                  <div className="flex flex-col gap-1">
                    <label htmlFor="r-end" className="font-medium text-ink">
                      {r1(lang, "endMonth")}
                    </label>
                    <input
                      id="r-end"
                      type="month"
                      value={end}
                      onChange={(e) => setEnd(e.target.value)}
                      aria-describedby="r-end-help"
                      className={inputCls}
                    />
                    <p id="r-end-help" className="text-sm text-muted">
                      {r1(lang, "endMonthHelp")}
                    </p>
                  </div>
                </>
              ) : (
                <div className="flex flex-col gap-1">
                  <label htmlFor="r-date" className="font-medium text-ink">
                    {r1(lang, "date")}
                  </label>
                  <input id="r-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} className={inputCls} />
                </div>
              )}

              {kind === "school" ? (
                <div className="flex flex-col gap-1">
                  <label htmlFor="r-credits" className="font-medium text-ink">
                    {r1(lang, "credits")}
                  </label>
                  <input
                    id="r-credits"
                    inputMode="decimal"
                    value={credits}
                    onChange={(e) => setCredits(e.target.value)}
                    aria-describedby="r-credits-help"
                    className={inputCls}
                  />
                  <p id="r-credits-help" className="text-sm text-muted">
                    {r1(lang, "creditsHelp")} {r1(lang, "blankHelp")}
                  </p>
                </div>
              ) : (
                <div className="flex flex-col gap-1">
                  <label htmlFor="r-hours" className="font-medium text-ink">
                    {kind === "seasonal" ? r1(lang, "hoursTotal") : r1(lang, "hours")}
                  </label>
                  <input
                    id="r-hours"
                    inputMode="decimal"
                    value={hours}
                    onChange={(e) => setHours(e.target.value)}
                    aria-describedby="r-hours-help"
                    className={inputCls}
                  />
                  <p id="r-hours-help" className="text-sm text-muted">
                    {r1(lang, "blankHelp")}
                  </p>
                </div>
              )}

              {(kind === "shift" || kind === "seasonal") && (
                <div className="flex flex-col gap-1">
                  <label htmlFor="r-pay" className="font-medium text-ink">
                    {kind === "seasonal" ? r1(lang, "payTotal") : r1(lang, "pay")}
                  </label>
                  <input
                    id="r-pay"
                    inputMode="decimal"
                    value={pay}
                    onChange={(e) => setPay(e.target.value)}
                    aria-describedby="r-pay-help"
                    className={inputCls}
                  />
                  <p id="r-pay-help" className="text-sm text-muted">
                    {kind === "seasonal" ? `${r1(lang, "seasonalHelp")} ` : ""}
                    {r1(lang, "blankHelp")}
                  </p>
                </div>
              )}
            </div>

            <div aria-live="polite">
              {formError && (
                <p role="alert" className="flex items-center gap-2 rounded-xl bg-danger-soft p-3 font-medium text-danger">
                  <TriangleAlert aria-hidden className="size-5 shrink-0" />
                  {formError}
                </p>
              )}
            </div>

            <div className="flex flex-wrap gap-3">
              <Button type="submit">
                <Plus aria-hidden className="size-5" />
                {r1(lang, "add")}
              </Button>
              <Button variant="quiet" onClick={() => load(EXAMPLE, EXAMPLE_ABOUT)}>
                {r1(lang, "example")}
              </Button>
              {entries.length > 0 && (
                <Button variant="ghost" onClick={() => load([], NO_ABOUT)}>
                  {r1(lang, "clear")}
                </Button>
              )}
            </div>
          </form>

          <div>
            <h3 className="mb-2 font-semibold text-ink">{r1(lang, "entries")}</h3>
            {entries.length === 0 ? (
              <p className="text-muted">{r1(lang, "noEntries")}</p>
            ) : (
              <ul className="flex flex-col gap-2">
                {entries.map((e, i) => {
                  const text = describe(e, lang);
                  return (
                    <li key={i} className="flex items-center justify-between gap-3 rounded-xl bg-sand px-3 py-2 text-ink">
                      <span className="min-w-0 text-sm">{text}</span>
                      <button
                        type="button"
                        onClick={() => removeAt(i)}
                        aria-label={r1(lang, "removeLabel", { text })}
                        className="inline-flex min-h-11 shrink-0 items-center gap-1 rounded-lg px-3 text-sm font-semibold text-danger hover:bg-danger-soft"
                      >
                        <Trash2 aria-hidden className="size-4" />
                        {r1(lang, "remove")}
                      </button>
                    </li>
                  );
                })}
              </ul>
            )}
          </div>
        </section>

        <section aria-labelledby="results-heading" className="flex flex-col gap-4">
          <h2 id="results-heading" className="font-display text-2xl font-semibold text-ink">
            {r1(lang, "resultsTitle")}
          </h2>
          <div aria-live="polite">
            {loading && (
              <p role="status" className="flex items-center gap-3 text-ink">
                <Spinner className="size-5 text-brand" />
                {r1(lang, "calculating")}
              </p>
            )}
            {error && !loading && (
              <ErrorNotice
                message={r1(lang, "calcError")}
                detail={error}
                retryLabel={t(lang, "tryAgain")}
                onRetry={() => void run(entries)}
              />
            )}
          </div>
          {!result && !loading && !error && <p className="text-muted">{r1(lang, "noEntries")}</p>}
          {result && result.months.length > 0 && <Results result={result} lang={lang} />}
        </section>

        <p className="flex gap-3 rounded-2xl bg-sand p-4 text-sm leading-relaxed text-ink">
          <Info aria-hidden className="mt-0.5 size-5 shrink-0 text-muted" />
          <span>
            {r1(lang, "notDecision")} {r1(lang, "decidedBy")}
          </span>
        </p>
      </main>
    </>
  );
}

function monthsBetween(a: string, b: string): number {
  const [ay, am] = a.split("-").map(Number);
  const [by, bm] = b.split("-").map(Number);
  return (by - ay) * 12 + (bm - am) + 1;
}

function describe(e: RollupEntry, lang: Lang): string {
  const kind = KINDS.find((k) => k.value === e.kind)!;
  const when = e.date ? e.date : e.end_month && e.end_month !== e.start_month ? `${e.start_month} ${r1(lang, "to")} ${e.end_month}` : e.start_month;
  const bits: string[] = [];
  if (e.kind === "school") {
    bits.push(e.credit_hours == null ? r1(lang, "unknownHours") : r1(lang, "creditUnit", { n: e.credit_hours }));
  } else {
    bits.push(e.hours == null ? r1(lang, "unknownHours") : r1(lang, "hoursUnit", { n: e.hours }));
    if (e.kind === "shift" || e.kind === "seasonal") {
      bits.push(e.pay == null ? r1(lang, "unknownPay") : r1(lang, "payUnit", { n: `$${e.pay}` }));
    }
  }
  return `${r1(lang, kind.label)}, ${when}, ${bits.join(", ")}`;
}

const STATUS: Record<MonthStatus, { key: Parameters<typeof r1>[1]; icon: typeof CircleCheck; cls: string }> = {
  met: { key: "stMet", icon: CircleCheck, cls: "bg-ok-soft text-ok" },
  // Neutral on purpose: a month below the line is not a failure. One month that meets the rule is enough.
  below: { key: "stBelow", icon: Minus, cls: "bg-sand text-ink" },
  unknown: { key: "stUnknown", icon: CircleHelp, cls: "bg-warn-soft text-warn" },
  in_progress: { key: "stProgress", icon: Hourglass, cls: "bg-sand text-ink" },
};

/** The answer in plain words: which months count, the best month, and what to keep. */
function Summary({ result, lang }: { result: RollupResponse; lang: Lang }) {
  const { summary, window: win, best_month: best, hold_harmless: hold, work_rule_renewal: wr } = result;
  const fmt = (n: number) => n.toLocaleString(lang === "es" ? "es-US" : "en-US", { maximumFractionDigits: 1 });
  const month = (m: string) => monthLabel(m, lang);
  const lines: string[] = [];

  if (summary === "old_rules") lines.push(r1(lang, "sumOldRules"));
  else if (summary === "before_start") lines.push(r1(lang, "sumBeforeStart"));
  else if (summary === "no_window") {
    lines.push(r1(lang, "sumNoWindow"));
    if (best) lines.push(r1(lang, "sumBestOverall", { m: month(best.month), h: fmt(best.total_hours) }));
  } else if (win) {
    if (win.kind === "application" && win.months.length) lines.push(r1(lang, "sumNeedApply", { a: month(win.months[0]) }));
    else if (win.start && win.end)
      lines.push(r1(lang, "sumNeed", { a: dayLabel(win.start, lang), b: dayLabel(win.end, lang) }));
    if (summary === "met" && best) {
      const byHours = best.via.includes("MA-CE-HOURS");
      lines.push(
        byHours
          ? r1(lang, "sumBestHours", { m: month(best.month), h: fmt(best.total_hours) })
          : r1(lang, "sumBestIncome", { m: month(best.month), i: `$${fmt(best.household_income ?? 0)}` }),
      );
      lines.push(r1(lang, result.best_month_proof === "letter" ? "sumSaveLetter" : "sumSavePaystub"));
    } else if (summary === "edge_only" && best) {
      lines.push(r1(lang, "sumEdge", { m: month(best.month) }));
    } else if (summary === "not_yet") {
      lines.push(
        best
          ? r1(lang, "sumNotYet", { m: month(best.month), h: fmt(best.total_hours) })
          : r1(lang, "sumNoEntriesInWindow"),
      );
    }
    if (summary !== "met") {
      lines.push(
        result.open_months.length
          ? r1(lang, "sumOpen", { list: result.open_months.map(month).join(", ") })
          : r1(lang, "sumNoOpen"),
      );
    }
  }
  if (hold?.stage === "hold_harmless") lines.push(r1(lang, "holdProtected"));
  if (hold?.stage === "enforced") lines.push(r1(lang, "holdEnforced"));
  if (wr && !wr.is_next_renewal) lines.push(r1(lang, "workRuleRenewal", { m: month(wr.month) }));

  const cites = [win?.source, win?.lookback_source, hold?.source, wr?.source].filter((c): c is Cite => !!c);
  const unique = [...new Map(cites.map((c) => [c.rule, c])).values()];
  const good = summary === "met";
  return (
    <section
      aria-labelledby="sum-heading"
      className={`flex flex-col gap-2 rounded-2xl p-5 text-ink ${good ? "bg-ok-soft" : "bg-sand"}`}
    >
      <h3 id="sum-heading" className="flex items-center gap-2 font-display text-xl font-semibold">
        {good ? <CircleCheck aria-hidden className="size-5 text-ok" /> : <Info aria-hidden className="size-5 text-muted" />}
        {r1(lang, "sumTitle")}
      </h3>
      {lines.map((line, i) => (
        <p key={i} className={i === 0 ? "text-lg font-semibold" : ""}>
          {line}
        </p>
      ))}
      {unique.length > 0 && (
        <details className="mt-1 text-sm">
          <summary className="min-h-11 cursor-pointer py-2 font-semibold text-brand">{r1(lang, "dateSources")}</summary>
          <ul className="flex flex-col gap-2">
            {unique.map((c) => (
              <li key={c.rule}>
                <span lang="en">&ldquo;{c.quote}&rdquo;</span>{" "}
                <a
                  href={c.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="font-semibold text-brand underline-offset-4 hover:underline"
                >
                  {c.citation}
                  <span className="sr-only"> {r1(lang, "opensNewTab")}</span>
                </a>
                . {r1(lang, "checkedOn", { d: dayLabel(c.checked_on, lang) })}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}

function Results({ result, lang }: { result: RollupResponse; lang: Lang }) {
  const list = (months: string[]) => (months.length ? months.map((m) => monthLabel(m, lang)).join(", ") : r1(lang, "noneListed"));
  const rules = new Map<string, MonthRow["hits"][number]>();
  for (const m of result.months) for (const h of m.hits) if (!rules.has(h.rule_id)) rules.set(h.rule_id, h);

  return (
    <>
      <Summary result={result} lang={lang} />

      <ul className="grid gap-2 text-ink sm:grid-cols-2">
        <li>
          <span className="font-semibold">{r1(lang, "summaryMet", { n: result.months_met.length })}</span>
          <span className="block text-sm text-muted">{list(result.months_met)}</span>
        </li>
        <li>
          <span className="font-semibold">{r1(lang, "summaryBelow", { n: result.months_below.length })}</span>
          <span className="block text-sm text-muted">{list(result.months_below)}</span>
        </li>
        <li>
          <span className="font-semibold">{r1(lang, "summaryUnknown", { n: result.months_unknown.length })}</span>
          <span className="block text-sm text-muted">{list(result.months_unknown)}</span>
        </li>
        {result.months_in_progress.length > 0 && (
          <li>
            <span className="font-semibold">{r1(lang, "summaryProgress", { n: result.months_in_progress.length })}</span>
            <span className="block text-sm text-muted">{list(result.months_in_progress)}</span>
          </li>
        )}
      </ul>

      <ol className="grid gap-3 md:grid-cols-2">
        {result.months.map((m) => {
          const s = STATUS[m.status];
          const Icon = s.icon;
          const via =
            m.counts_via.length === 2 ? "viaBoth" : m.counts_via[0] === "hours" ? "viaHours" : m.counts_via[0] === "income" ? "viaIncome" : null;
          const fmt = (n: number) => n.toLocaleString(lang === "es" ? "es-US" : "en-US", { maximumFractionDigits: 1 });
          return (
            <li key={m.month} className="flex flex-col gap-2 rounded-2xl border border-line bg-surface p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold text-ink">{monthLabel(m.month, lang)}</h3>
                <span className={`inline-flex items-center gap-1 rounded-2xl px-2.5 py-1 text-sm font-semibold ${s.cls}`}>
                  <Icon aria-hidden className="size-4 shrink-0" />
                  {r1(lang, s.key)}
                </span>
              </div>
              {m.no_entries ? (
                <p className="text-sm text-ink">{r1(lang, "noEntriesMonth")}</p>
              ) : (
                <>
                  <p className="text-sm text-ink">
                    {r1(lang, "hoursLine", { total: fmt(m.total_hours), need: result.hours_threshold })}
                    <br />
                    {m.household_income == null
                      ? r1(lang, "householdUnknown")
                      : r1(lang, "householdLine", {
                          total: `$${fmt(m.household_income)}`,
                          need: `$${result.income_threshold}`,
                        })}
                    <br />
                    {r1(lang, "ownPayLine", { total: `$${fmt(m.income)}` })}
                  </p>
                  <p className="text-xs text-muted">
                    {r1(lang, "breakdown", {
                      w: fmt(m.work_hours),
                      s: fmt(m.school_hours),
                      v: fmt(m.volunteer_hours),
                      t: fmt(m.training_hours),
                    })}
                  </p>
                </>
              )}
              {via && <p className="text-sm font-semibold text-ok">{r1(lang, via)}</p>}
              {m.shortfall_hours != null && (
                <p className="text-sm text-ink">
                  {m.shortfall_income != null
                    ? r1(lang, "belowBoth", { h: fmt(m.shortfall_hours), i: `$${fmt(m.shortfall_income)}` })
                    : r1(lang, "belowHours", { h: fmt(m.shortfall_hours) })}
                </p>
              )}
              {m.status === "unknown" && !m.no_entries && (
                <p className="text-sm text-ink">
                  {r1(lang, m.hours_complete && m.income_complete ? "unknownHousehold" : "unknownMonth")}
                </p>
              )}
              {result.window && (
                <p className="text-sm text-muted">
                  {r1(lang, m.in_window ? "tagCounts" : m.edge ? "tagEdge" : "tagOutside")}
                </p>
              )}
            </li>
          );
        })}
      </ol>

      <section aria-labelledby="sources-heading" className="flex flex-col gap-2 rounded-2xl bg-sand p-4 text-ink">
        <h3 id="sources-heading" className="font-semibold">
          {r1(lang, "sourcesTitle")}
        </h3>
        <ul className="flex flex-col gap-3">
          {[...rules.values()].map((h) => (
            <li key={h.rule_id} className="flex flex-col gap-1 text-sm">
              <span className="font-semibold">{h.title}</span>
              {h.evidence_needed.length > 0 && (
                <span>
                  {r1(lang, "evidenceTitle")}: {h.evidence_needed.join(". ")}
                </span>
              )}
              <a
                href={h.citation_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-11 items-center gap-1 self-start font-semibold text-brand underline-offset-4 hover:underline"
              >
                {r1(lang, "readRule")} ({h.rule_id})
                <ExternalLink aria-hidden className="size-3.5" />
                <span className="sr-only">{r1(lang, "opensNewTab")}</span>
              </a>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
