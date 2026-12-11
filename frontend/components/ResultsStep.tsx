"use client";

import {
  CalendarClock,
  ChevronDown,
  CircleCheck,
  CircleHelp,
  CircleX,
  Download,
  ExternalLink,
  FileCheck,
  Info,
  MessageCircle,
  RefreshCw,
} from "lucide-react";
import { factLabels, formatDate, humanizeKey, programLabels, statusLabels, t } from "@/lib/i18n";
import type { EvaluateResponse, FactKey, Facts, Lang, ProgramResult, RuleHit } from "@/lib/types";
import { FactsPanel } from "./FactsPanel";
import { Button, STATUS_STYLE, Spinner, daysBetween, useToday } from "./ui";

export function ResultsStep({
  lang,
  facts,
  result,
  loading,
  error,
  onRetry,
  onMoreQuestions,
  packet,
}: {
  lang: Lang;
  facts: Facts;
  result: EvaluateResponse | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onMoreQuestions: (missingFacts: string[]) => void;
  packet: {
    name: string;
    setName: (v: string) => void;
    onDownload: () => void;
    state: "idle" | "building" | "done" | "error";
  };
}) {
  const missing = Array.from(new Set(result?.results.flatMap((r) => r.missing_facts) ?? []));
  const proof = Array.from(
    new Set(result?.results.flatMap((r) => r.hits.filter((h) => h.met).flatMap((h) => h.evidence_needed)) ?? []),
  );

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 id="step-heading" tabIndex={-1} className="text-3xl font-bold text-ink">
          {t(lang, "resultsTitle")}
        </h1>
        <p className="mt-2 text-lg text-muted">{t(lang, "resultsIntro")}</p>
      </div>

      {lang !== "en" && t(lang, "englishOnlyNote") && (
        <p className="flex items-start gap-2 rounded-xl bg-sky-50 p-3 text-sm text-sky-950">
          <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
          {t(lang, "englishOnlyNote")}
        </p>
      )}

      {loading && (
        <div role="status" className="flex items-center gap-3 rounded-2xl border border-line bg-white p-6 text-lg text-ink">
          <Spinner className="size-6 text-brand" />
          {t(lang, "checking")}
        </div>
      )}

      {error && !loading && (
        <div role="alert" className="flex flex-col items-start gap-3 rounded-2xl bg-rose-50 p-5 text-rose-900">
          <p className="font-semibold">{t(lang, "resultsError")}</p>
          <p className="text-sm">{error}</p>
          <Button variant="secondary" onClick={onRetry}>
            <RefreshCw aria-hidden className="size-4" />
            {t(lang, "tryAgain")}
          </Button>
        </div>
      )}

      {result && !loading && (
        <>
          <ul className="grid gap-4 md:grid-cols-2">
            {result.results.map((r) => (
              <li key={r.program}>
                <ProgramCard result={r} lang={lang} />
              </li>
            ))}
          </ul>

          {missing.length > 0 && (
            <section
              aria-labelledby="missing-heading"
              className="flex flex-col gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-5"
            >
              <h2 id="missing-heading" className="flex items-center gap-2 text-lg font-bold text-amber-950">
                <CircleHelp aria-hidden className="size-5" />
                {t(lang, "missingTitle")}
              </h2>
              <ul className="list-disc pl-6 text-amber-950">
                {missing.map((m) => (
                  <li key={m}>{factLabels[lang][m as FactKey] ?? humanizeKey(m)}</li>
                ))}
              </ul>
              <Button variant="secondary" onClick={() => onMoreQuestions(missing)} className="self-start">
                <MessageCircle aria-hidden className="size-5" />
                {t(lang, "answerMore")}
              </Button>
            </section>
          )}

          <div className="grid gap-4 lg:grid-cols-[1fr_19rem] lg:items-start">
            <section
              aria-labelledby="packet-heading"
              className="flex flex-col gap-4 rounded-2xl border-2 border-brand bg-white p-5"
            >
              <h2 id="packet-heading" className="flex items-center gap-2 text-xl font-bold text-ink">
                <FileCheck aria-hidden className="size-6 text-brand" />
                {t(lang, "packetTitle")}
              </h2>
              <p className="text-ink">{t(lang, "packetIntro")}</p>
              {proof.length > 0 && (
                <div>
                  <h3 className="mb-1 font-semibold text-ink">{t(lang, "proofNeeded")}</h3>
                  <ul className="flex flex-col gap-1">
                    {proof.map((p) => (
                      <li key={p} className="flex items-start gap-2 text-ink">
                        <span aria-hidden className="mt-1 size-4 shrink-0 rounded border-2 border-brand" />
                        {p}
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <div className="flex flex-col gap-1">
                <label htmlFor="packet-name" className="font-medium text-ink">
                  {t(lang, "packetName")}
                </label>
                <input
                  id="packet-name"
                  value={packet.name}
                  onChange={(e) => packet.setName(e.target.value)}
                  autoComplete="name"
                  className="min-h-12 rounded-xl border-2 border-line px-4 text-base text-ink focus:border-brand"
                />
              </div>
              <Button onClick={packet.onDownload} disabled={packet.state === "building"} className="self-start">
                {packet.state === "building" ? <Spinner /> : <Download aria-hidden className="size-5" />}
                {packet.state === "building" ? t(lang, "packetBuilding") : t(lang, "packetDownload")}
              </Button>
              <div aria-live="polite">
                {packet.state === "done" && (
                  <p className="flex items-center gap-2 font-medium text-emerald-800">
                    <CircleCheck aria-hidden className="size-5" />
                    {t(lang, "packetReady")}
                  </p>
                )}
                {packet.state === "error" && (
                  <p role="alert" className="font-medium text-rose-800">
                    {t(lang, "packetError")}
                  </p>
                )}
              </div>
            </section>
            <FactsPanel facts={facts} lang={lang} />
          </div>

          <aside className="flex gap-3 rounded-2xl bg-stone-200/60 p-4 text-sm leading-relaxed text-ink">
            <Info aria-hidden className="mt-0.5 size-5 shrink-0 text-muted" />
            <div className="flex flex-col gap-1">
              {lang !== "en" && <p>{t(lang, "disclaimerFallback")}</p>}
              {result.disclaimer ? (
                <p lang="en">{result.disclaimer}</p>
              ) : (
                lang === "en" && <p>{t(lang, "disclaimerFallback")}</p>
              )}
              {result.rules_version && <p className="text-muted">{t(lang, "rulesVersion", { v: result.rules_version })}</p>}
            </div>
          </aside>
        </>
      )}
    </div>
  );
}

function Deadline({ iso, lang }: { iso: string; lang: Lang }) {
  const today = useToday();
  const days = today ? daysBetween(today, iso) : null;
  let countdown = "";
  if (days != null) {
    if (days < 0) countdown = t(lang, "pastDue");
    else if (days === 0) countdown = t(lang, "dueToday");
    else if (days === 1) countdown = t(lang, "dayLeft");
    else countdown = t(lang, "daysLeft", { n: days });
  }
  return (
    <div className="flex items-center gap-3 rounded-xl bg-white/70 px-3 py-2">
      <CalendarClock aria-hidden className="size-5 shrink-0 text-ink" />
      <p className="text-sm text-ink">
        <span className="font-semibold">{t(lang, "deadline")}:</span> {formatDate(iso, lang)}
        {countdown && (
          <>
            {" · "}
            <span className="font-bold">{countdown}</span>
          </>
        )}
      </p>
    </div>
  );
}

// Show what decided the result first: rules that are met, then open questions, then rules that don't apply.
const HIT_ORDER = (h: RuleHit) => (h.met === true ? 0 : h.met === null ? 1 : 2);
function sortHits(hits: RuleHit[]): RuleHit[] {
  return [...hits].sort((a, b) => HIT_ORDER(a) - HIT_ORDER(b));
}

function ProgramCard({ result, lang }: { result: ProgramResult; lang: Lang }) {
  const style = STATUS_STYLE[result.status] ?? STATUS_STYLE.needs_info;
  const label = statusLabels[lang][result.status] ?? statusLabels[lang].needs_info;
  const Icon = style.icon;
  return (
    <article
      aria-labelledby={`prog-${result.program}`}
      className={`flex h-full flex-col overflow-hidden rounded-2xl border-2 bg-white ${style.card}`}
    >
      <div className={`flex flex-col gap-3 p-5 ${style.band}`}>
        <div className="flex items-start justify-between gap-3">
          <h2 id={`prog-${result.program}`} className="text-xl font-bold">
            {programLabels[lang][result.program] ?? result.program}
          </h2>
          <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-bold ${style.chip}`}>
            <Icon aria-hidden className="size-4" />
            {label.label}
          </span>
        </div>
        <p className="flex items-start gap-2 text-base font-medium">
          <Icon aria-hidden className={`mt-0.5 size-6 shrink-0 ${style.iconColor}`} />
          {label.help}
        </p>
        {result.deadline && <Deadline iso={result.deadline} lang={lang} />}
      </div>
      <div className="flex flex-col gap-2 p-5">
        <h3 className="text-sm font-semibold tracking-wide text-muted uppercase">{t(lang, "whyTitle")}</h3>
        <ul className="flex flex-col gap-2">
          {sortHits(result.hits).map((h) => (
            <li key={h.rule_id}>
              <RuleRow hit={h} lang={lang} />
            </li>
          ))}
        </ul>
      </div>
    </article>
  );
}

function RuleRow({ hit, lang }: { hit: RuleHit; lang: Lang }) {
  const met =
    hit.met === true
      ? { icon: CircleCheck, text: t(lang, "ruleMet"), cls: "text-emerald-800 bg-emerald-50" }
      : hit.met === false
        ? { icon: CircleX, text: t(lang, "ruleNotMet"), cls: "text-stone-700 bg-stone-100" }
        : { icon: CircleHelp, text: t(lang, "ruleUnknown"), cls: "text-amber-900 bg-amber-50" };
  const MetIcon = met.icon;
  return (
    <details className="group rounded-xl border border-line"
    >
      <summary className="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl px-3 py-2 hover:bg-stone-50">
        <span className="flex flex-1 flex-col items-start gap-1 sm:flex-row sm:items-center sm:gap-3">
          <span className={`inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-bold ${met.cls}`}>
            <MetIcon aria-hidden className="size-4" />
            {met.text}
          </span>
          <span className="font-medium text-ink">{hit.title}</span>
        </span>
        <ChevronDown aria-hidden className="size-5 shrink-0 text-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-3 border-t border-line px-3 py-3 text-ink">
        <p className="leading-relaxed">{hit.explanation}</p>
        {hit.met !== false && hit.evidence_needed.length > 0 && (
          <div>
            <p className="text-sm font-semibold">{t(lang, hit.met ? "proofNeeded" : "proofWouldHelp")}</p>
            <ul className="list-disc pl-5 text-sm">
              {hit.evidence_needed.map((e) => (
                <li key={e}>{e}</li>
              ))}
            </ul>
          </div>
        )}
        {hit.citation_url && (
          <a
            href={hit.citation_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 self-start text-sm font-semibold text-brand underline underline-offset-2"
          >
            {t(lang, "readRule")}
            <ExternalLink aria-hidden className="size-4" />
            <span className="sr-only">{t(lang, "opensNewTab")}</span>
          </a>
        )}
      </div>
    </details>
  );
}
