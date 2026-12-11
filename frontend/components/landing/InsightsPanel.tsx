"use client";

import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  Database,
  ExternalLink,
  MapPinned,
  ShieldCheck,
  Sigma,
  type LucideIcon,
} from "lucide-react";
import Image from "next/image";
import { useEffect, useState, type ReactNode } from "react";
import { getInsights } from "@/lib/api";
import { INSIGHTS_DOC_URL, regionLabels, t, type MessageKey } from "@/lib/i18n";
import type { GapEstimate, InsightsResponse, Lang } from "@/lib/types";
import { Spinner, Tag } from "@/components/shared/ui";

// The non-demographic model factors we show. Race and sex coefficients are left out on purpose:
// they describe who is already in SNAP households, not who to reach.
const FACTORS: { feature: string; label: MessageKey }[] = [
  { feature: "school_type=Private", label: "factorPrivate" },
  { feature: "school=Graduate", label: "factorGrad" },
  { feature: "lives_with_parent=Yes", label: "factorLivesWithParent" },
  { feature: "work_hours=0", label: "factorNoWork" },
];

const MAP = { src: "/insights/gap_by_puma.png", width: 1663, height: 849 };

function useInsights(): InsightsResponse | null {
  const [data, setData] = useState<InsightsResponse | null>(null);
  useEffect(() => {
    let live = true;
    getInsights().then((r) => {
      if (live) setData(r.data);
    });
    return () => {
      live = false;
    };
  }, []);
  return data;
}

const locale = (lang: Lang) => (lang === "es" ? "es-US" : "en-US");
const fmtInt = (n: number, lang: Lang) => new Intl.NumberFormat(locale(lang)).format(n);
const fmtDec = (n: number, lang: Lang, digits: number) =>
  new Intl.NumberFormat(locale(lang), { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(n);
/** Round to the nearest hundred, as the published estimate does. */
const hundreds = (n: number) => Math.round(n / 100) * 100;
/** Whole percent, rounding halves to even so it matches the Python-built map and summary (0.765 -> 76). */
function pct(x: number): number {
  const v = Math.round(x * 1000) / 10;
  const f = Math.floor(v);
  if (Math.abs(v - f - 0.5) < 1e-9) return f % 2 === 0 ? f : f + 1;
  return Math.round(v);
}

function Headline({ est, lang, className = "" }: { est: GapEstimate; lang: Lang; className?: string }) {
  if (est.not_snap == null || est.not_snap_moe90 == null) return null;
  return (
    <p className={`leading-relaxed text-ink ${className}`}>
      {t(lang, "insightsHeadline", {
        n: fmtInt(hundreds(est.not_snap), lang),
        moe: fmtInt(hundreds(est.not_snap_moe90), lang),
      })}
    </p>
  );
}

function ShareStat({ est, lang, compact = false }: { est: GapEstimate; lang: Lang; compact?: boolean }) {
  if (est.pct_not_snap == null || est.pct_not_snap_moe90 == null) return null;
  return (
    <p
      className={`flex flex-col items-center justify-center gap-1 rounded-2xl bg-brand-soft text-center ${
        compact ? "px-5 py-4 sm:min-w-40" : "px-8 py-6 sm:min-w-48"
      }`}
    >
      <span className={`font-display font-semibold text-brand-dark tabular-nums ${compact ? "text-4xl" : "text-5xl"}`}>
        <span className="mr-2 font-normal opacity-70">≈</span>
        {pct(est.pct_not_snap)}%
      </span>
      <span className="text-sm font-semibold text-brand-dark">
        {t(lang, "insightsSharePts", { n: pct(est.pct_not_snap_moe90) })}
      </span>
      <span className="whitespace-nowrap text-sm font-medium text-ink">{t(lang, "insightsShareLabel")}</span>
    </p>
  );
}

function DocLink({ lang }: { lang: Lang }) {
  return (
    <a
      href={INSIGHTS_DOC_URL}
      target="_blank"
      rel="noopener noreferrer"
      className="inline-flex min-h-11 items-center gap-1 self-start text-sm font-semibold text-brand underline underline-offset-2"
    >
      {t(lang, "insightsDocLink")}
      <ExternalLink aria-hidden className="size-4" />
      <span className="sr-only">{t(lang, "opensNewTab")}</span>
    </a>
  );
}

/** Landing-page panel: headline, map with region numbers in text, and a "How we know" expander. */
export function InsightsPanel({ lang }: { lang: Lang }) {
  const data = useInsights();

  return (
    <section
      aria-labelledby="insights-heading"
      aria-busy={!data}
      className="flex flex-col gap-6 rounded-3xl border border-line bg-surface p-6 shadow-[var(--shadow-card)] sm:p-8"
    >
      <div className="flex flex-col gap-2">
        <p className="text-sm font-semibold tracking-wide text-clay uppercase">{t(lang, "insightsEyebrow")}</p>
        <h2 id="insights-heading" className="font-display text-2xl font-semibold text-ink sm:text-3xl">
          {t(lang, "insightsTitle")}
        </h2>
      </div>

      {!data ? (
        <p role="status" className="flex items-center gap-2 text-muted">
          <Spinner className="size-5 text-brand" />
          {t(lang, "insightsLoading")}
        </p>
      ) : (
        <>
          <div className="grid gap-6 sm:grid-cols-[1fr_auto] sm:items-center">
            <Headline est={data.estimate} lang={lang} className="max-w-2xl text-lg sm:text-xl" />
            <ShareStat est={data.estimate} lang={lang} />
          </div>

          <RegionChart regions={data.regions} overall={data.estimate} lang={lang} />

          <HowWeKnow data={data} lang={lang} />
        </>
      )}
    </section>
  );
}

const AXIS_TICKS = [0, 25, 50, 75, 100];

/**
 * Region bars with 90% margins of error. One series, so one brand color and no legend.
 * Every number is real text in the row; the bar, whisker and gridlines are decoration for sighted readers.
 * Region level only: nothing here describes a person.
 */
function RegionChart({
  regions,
  overall,
  lang,
}: {
  regions: Record<string, GapEstimate>;
  overall: GapEstimate;
  lang: Lang;
}) {
  const rows = Object.entries(regions)
    .filter(([, r]) => r.pct_not_snap != null && r.not_snap != null)
    .sort(([, a], [, b]) => (b.pct_not_snap ?? 0) - (a.pct_not_snap ?? 0));
  const state = overall.pct_not_snap != null ? pct(overall.pct_not_snap) : null;
  const clamp = (n: number) => Math.min(100, Math.max(0, n));

  return (
    <figure className="flex flex-col gap-4 rounded-2xl border border-line bg-surface-2 p-4 sm:p-6">
      <figcaption className="flex flex-col gap-1">
        <span className="flex items-start gap-2 font-semibold text-ink">
          <MapPinned aria-hidden className="mt-0.5 size-5 shrink-0 text-brand" />
          {t(lang, "insightsChartTitle")}
        </span>
        <span className="text-sm leading-relaxed text-muted">
          {t(lang, "insightsChartNote")}
          {state != null && ` ${t(lang, "insightsChartState", { pct: state })}`}
        </span>
      </figcaption>

      <ul className="flex flex-col">
        {rows.map(([name, r]) => {
          const share = pct(r.pct_not_snap!);
          const moe = pct(r.pct_not_snap_moe90 ?? 0);
          const lo = clamp(share - moe);
          const hi = clamp(share + moe);
          return (
            <li
              key={name}
              className="grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-1.5 rounded-lg border-t border-line px-1 py-3 transition-colors first:border-t-0 hover:bg-sand/60 sm:grid-cols-[11.5rem_1fr_6.5rem] sm:px-2"
            >
              <span className="flex min-w-0 flex-col">
                <span className="font-semibold text-ink">{regionLabels[lang][name] ?? name}</span>
                <span className="text-xs text-muted tabular-nums">
                  {t(lang, "insightsRegionStudents", { n: fmtInt(hundreds(r.not_snap!), lang) })}
                  {" · "}
                  {t(lang, "insightsRegionSample", { n: fmtInt(r.n_unweighted, lang) })}
                </span>
              </span>
              <span className="font-display text-xl font-semibold text-brand-dark tabular-nums sm:order-last sm:text-right">
                {t(lang, "insightsRegionShare", { pct: share, moe })}
              </span>
              <span aria-hidden className="relative col-span-2 block h-6 sm:col-span-1">
                {AXIS_TICKS.map((x) => (
                  <span key={x} className="absolute inset-y-0 w-px bg-line-strong/60" style={{ left: `${x}%` }} />
                ))}
                <span className="absolute inset-y-1 left-0 rounded-r bg-brand" style={{ width: `${share}%` }} />
                {state != null && (
                  <span
                    className="absolute -inset-y-1 border-l-2 border-dashed border-clay"
                    style={{ left: `${state}%` }}
                  />
                )}
                <span
                  className="absolute top-1/2 flex h-3 -translate-y-1/2 items-center border-x-2 border-ink"
                  style={{ left: `${lo}%`, width: `${hi - lo}%` }}
                >
                  <span className="h-0.5 w-full bg-ink shadow-[0_0_0_1.5px_rgb(255_255_255/0.85)]" />
                </span>
              </span>
            </li>
          );
        })}
      </ul>

      <div aria-hidden className="grid sm:grid-cols-[11.5rem_1fr_6.5rem] sm:gap-x-4 sm:px-2">
        <span className="relative block h-4 text-xs text-muted tabular-nums sm:col-start-2">
          {AXIS_TICKS.map((x) => (
            <span
              key={x}
              className={`absolute top-0 ${x === 0 ? "" : x === 100 ? "-translate-x-full" : "-translate-x-1/2"}`}
              style={{ left: `${x}%` }}
            >
              {x}%
            </span>
          ))}
        </span>
      </div>

      <ul aria-hidden className="flex flex-wrap gap-x-5 gap-y-1.5 text-xs font-medium text-ink">
        <li className="flex items-center gap-2">
          <span className="h-3 w-5 rounded-r bg-brand" />
          {t(lang, "insightsLegendBar")}
        </li>
        <li className="flex items-center gap-2">
          <span className="h-1 w-5 rounded-full bg-ink" />
          {t(lang, "insightsLegendMoe")}
        </li>
        {state != null && (
          <li className="flex items-center gap-2">
            <span className="h-4 border-l-2 border-dashed border-clay" />
            {t(lang, "insightsLegendState", { pct: state })}
          </li>
        )}
      </ul>

      <details className="group rounded-xl border border-line bg-surface">
        <summary className="flex min-h-11 cursor-pointer items-center gap-2 rounded-xl px-3 text-sm font-semibold text-brand hover:bg-brand-tint">
          <MapPinned aria-hidden className="size-4 shrink-0" />
          <span className="flex-1">{t(lang, "insightsMapToggle")}</span>
          <ChevronDown aria-hidden className="size-4 shrink-0 transition-transform group-open:rotate-180" />
        </summary>
        <div className="flex flex-col gap-2 border-t border-line p-3">
          <Image
            src={MAP.src}
            width={MAP.width}
            height={MAP.height}
            alt={t(lang, "insightsMapAlt")}
            sizes="(min-width: 1024px) 900px, 100vw"
            className="h-auto w-full rounded-lg"
          />
          <p className="text-sm text-muted">{t(lang, "insightsMapCaption")}</p>
        </div>
      </details>
    </figure>
  );
}

function Item({ lang, icon: Icon, title, children }: { lang: Lang; icon: LucideIcon; title: MessageKey; children: ReactNode }) {
  return (
    <div className="flex gap-3">
      <span className="flex size-9 shrink-0 items-center justify-center rounded-xl bg-brand-soft">
        <Icon aria-hidden className="size-4 text-brand" />
      </span>
      <div className="flex flex-col gap-1">
        <h3 className="font-semibold text-ink">{t(lang, title)}</h3>
        {children}
      </div>
    </div>
  );
}

function HowWeKnow({ data, lang }: { data: InsightsResponse; lang: Lang }) {
  const m = data.model;
  const factors = FACTORS.flatMap((f) => {
    const c = m.coefficients.find((x) => x.feature === f.feature);
    return c ? [{ ...f, or: c.odds_ratio }] : [];
  });

  return (
    <details className="group rounded-xl border border-line transition-colors open:bg-surface-2">
      <summary className="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl px-4 py-2 hover:bg-surface-2">
        <Sigma aria-hidden className="size-5 shrink-0 text-brand" />
        <span className="flex-1 font-semibold text-ink">{t(lang, "insightsHowTitle")}</span>
        <ChevronDown aria-hidden className="size-5 shrink-0 text-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-5 border-t border-line px-4 py-4 leading-relaxed text-ink">
        <Item lang={lang} icon={Database} title="insightsSourceTitle">
          <p>{t(lang, "insightsSource")}</p>
        </Item>
        <Item lang={lang} icon={Sigma} title="insightsModelTitle">
          <p>{t(lang, "insightsModel", { auc: fmtDec(m.holdout_auc, lang, 2), base: fmtDec(m.baseline_auc, lang, 2) })}</p>
          <p>
            {t(lang, "insightsAccuracy", {
              acc: fmtDec(m.holdout_accuracy * 100, lang, 1),
              baseAcc: fmtDec(m.baseline_accuracy * 100, lang, 1),
            })}
          </p>
        </Item>
        <Item lang={lang} icon={ShieldCheck} title="insightsUseTitle">
          <p>{t(lang, "insightsUse")}</p>
        </Item>

        {factors.length > 0 && (
          <div className="flex flex-col gap-2">
            <h3 className="font-semibold text-ink">{t(lang, "insightsFactorsTitle")}</h3>
            <p className="text-sm text-muted">{t(lang, "insightsFactorsHelp")}</p>
            <ul className="grid gap-2 sm:grid-cols-2">
              {factors.map((f) => {
                const up = f.or > 1;
                return (
                  <li
                    key={f.feature}
                    className="flex flex-col gap-2 rounded-xl border border-line bg-surface p-3"
                  >
                    <span className="flex items-baseline justify-between gap-3">
                      <span className="font-medium text-ink">{t(lang, f.label)}</span>
                      <span className="font-display text-xl font-semibold text-brand-dark tabular-nums">
                        {fmtDec(f.or, lang, 2)}
                        <span className="sr-only"> ({t(lang, "insightsOddsRatio", { n: fmtDec(f.or, lang, 2) })})</span>
                      </span>
                    </span>
                    <Tag icon={up ? ArrowUp : ArrowDown} tone={up ? "warn" : "brand"} className="self-start">
                      {t(lang, up ? "insightsMoreLikely" : "insightsLessLikely")}
                    </Tag>
                  </li>
                );
              })}
            </ul>
          </div>
        )}

        <DocLink lang={lang} />
      </div>
    </details>
  );
}

/** Results-screen card, shown when SNAP is one of the person's programs. */
export function InsightsCard({ lang }: { lang: Lang }) {
  const data = useInsights();
  if (!data) return null;
  return (
    <section
      aria-labelledby="insights-card-heading"
      className="flex animate-fade flex-col gap-4 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] sm:p-6"
    >
      <h2 id="insights-card-heading" className="flex items-center gap-3 font-display text-xl font-semibold text-ink">
        <span className="flex size-10 items-center justify-center rounded-2xl bg-brand-soft">
          <MapPinned aria-hidden className="size-5 text-brand" />
        </span>
        {t(lang, "insightsTitle")}
      </h2>
      <div className="grid gap-4 sm:grid-cols-[1fr_auto] sm:items-center">
        <div className="flex flex-col gap-2">
          <Headline est={data.estimate} lang={lang} />
          <p className="text-sm leading-relaxed text-muted">{t(lang, "insightsCompactBody")}</p>
          <p className="flex items-start gap-2 text-sm text-muted">
            <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand" />
            {t(lang, "insightsUse")}
          </p>
        </div>
        <ShareStat est={data.estimate} lang={lang} compact />
      </div>
      <DocLink lang={lang} />
    </section>
  );
}
