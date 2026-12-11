"use client";

import {
  ArrowDown,
  CalendarClock,
  Check,
  ChevronDown,
  CircleCheck,
  CircleHelp,
  CircleX,
  Download,
  ExternalLink,
  FileCheck,
  Info,
  FlaskConical,
  MessageCircle,
  RefreshCw,
  Scale,
  ThumbsDown,
  ThumbsUp,
  TriangleAlert,
} from "lucide-react";
import { useId, useState } from "react";
import { factLabels, formatDate, humanizeKey, programLabels, statusLabels, t } from "@/lib/i18n";
import type { EvaluateResponse, FactKey, Facts, Lang, ProgramResult, RuleHit } from "@/lib/types";
import { FactsPanel } from "./FactsPanel";
import { InsightsCard } from "./InsightsPanel";
import { Button, PageHeader, STATUS_STYLE, Spinner, Tag, daysBetween, useToday } from "./ui";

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
  const [gathered, setGathered] = useState<Record<string, boolean>>({});
  const missing = Array.from(new Set(result?.results.flatMap((r) => r.missing_facts) ?? []));
  const proof = Array.from(
    new Set(result?.results.flatMap((r) => r.hits.filter((h) => h.met).flatMap((h) => h.evidence_needed)) ?? []),
  );
  const gatheredCount = proof.filter((p) => gathered[p]).length;

  function toggleProof(item: string) {
    setGathered((prev) => ({ ...prev, [item]: !prev[item] }));
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={t(lang, "resultsTitle")} intro={t(lang, "resultsIntro")} />

      {lang !== "en" && t(lang, "englishOnlyNote") && (
        <p className="flex items-start gap-2 rounded-xl bg-sky-50 p-3 text-sm text-sky-950">
          <Info aria-hidden className="mt-0.5 size-4 shrink-0" />
          {t(lang, "englishOnlyNote")}
        </p>
      )}

      {loading && (
        <div className="flex flex-col gap-4">
          <p role="status" className="flex items-center gap-3 text-lg font-medium text-ink">
            <Spinner className="size-6 text-brand" />
            {t(lang, "checking")}
          </p>
          <div aria-hidden className="grid gap-4 md:grid-cols-2">
            {[0, 1].map((i) => (
              <div key={i} className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-5">
                <span className="skeleton h-6 w-1/3" />
                <span className="skeleton h-4 w-3/4" />
                <span className="skeleton h-12 w-full" />
                <span className="skeleton h-12 w-full" />
              </div>
            ))}
          </div>
        </div>
      )}

      {error && !loading && (
        <div role="alert" className="flex flex-col items-start gap-3 rounded-2xl border border-rose-200 bg-danger-soft p-5 text-danger">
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
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-line bg-surface px-4 py-3 shadow-[var(--shadow-card)] sm:px-5">
            <ul className="flex flex-wrap items-center gap-2">
              {result.results.map((r) => {
                const st = STATUS_STYLE[r.status] ?? STATUS_STYLE.needs_info;
                const lb = statusLabels[lang][r.status] ?? statusLabels[lang].needs_info;
                const Icon = st.icon;
                return (
                  <li key={r.program}>
                    <a
                      href={`#prog-${r.program}`}
                      className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-bold transition-opacity hover:opacity-90 ${st.chip}`}
                    >
                      <Icon aria-hidden className="size-3.5" />
                      <span>{programLabels[lang][r.program] ?? r.program}:</span>
                      <span>{lb.label}</span>
                    </a>
                  </li>
                );
              })}
            </ul>
            <a
              href="#packet-heading"
              className="no-print inline-flex min-h-9 items-center gap-1.5 rounded-xl bg-brand-tint px-3 py-1.5 text-xs font-bold text-brand-dark hover:bg-brand-soft"
            >
              <ArrowDown aria-hidden className="size-3.5" />
              {t(lang, "summaryJumpPacket")}
            </a>
          </div>

          <ul className={`grid gap-4 ${result.results.length > 1 ? "md:grid-cols-2" : ""}`}>
            {result.results.map((r, i) => (
              <li key={r.program} className="animate-rise" style={{ animationDelay: `${i * 90}ms` }}>
                <ProgramCard result={r} lang={lang} decidedBy={result.decided_by} decisionNote={result.decision_note} />
              </li>
            ))}
          </ul>

          {missing.length > 0 && (
            <section
              aria-labelledby="missing-heading"
              className="flex flex-col gap-3 rounded-2xl border border-amber-300 bg-warn-soft p-5"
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

          <div className="grid gap-4 lg:grid-cols-[1fr_20rem] lg:items-start">
            <section
              aria-labelledby="packet-heading"
              className="flex scroll-mt-24 flex-col gap-4 rounded-3xl border-2 border-brand bg-surface p-5 shadow-[var(--shadow-card)] sm:p-6"
            >
              <h2 id="packet-heading" className="flex items-center gap-3 font-display text-2xl font-semibold text-ink">
                <span className="flex size-11 items-center justify-center rounded-2xl bg-brand-soft">
                  <FileCheck aria-hidden className="size-6 text-brand" />
                </span>
                {t(lang, "packetTitle")}
              </h2>
              <p className="text-ink">{t(lang, "packetIntro")}</p>
              <p className="rounded-2xl border border-brand/20 bg-brand-tint px-4 py-3 text-sm leading-relaxed text-ink">
                {t(lang, "packet2027Note")}
              </p>
              {proof.length > 0 && (
                <div className="flex flex-col gap-2">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <h3 className="font-semibold text-ink">{t(lang, "proofNeeded")}</h3>
                    <span className="rounded-full bg-sand px-2.5 py-0.5 text-xs font-bold text-ink tabular-nums">
                      {t(lang, "proofGathered", { done: gatheredCount, total: proof.length })}
                    </span>
                  </div>
                  <ul className="flex flex-col gap-2">
                    {proof.map((p) => {
                      const checked = !!gathered[p];
                      return (
                        <li key={p}>
                          <button
                            type="button"
                            role="checkbox"
                            aria-checked={checked}
                            aria-label={t(lang, "proofItemToggle", { item: p })}
                            onClick={() => toggleProof(p)}
                            className={`flex w-full items-start gap-3 rounded-xl border p-3 text-left transition-colors ${
                              checked
                                ? "border-emerald-300 bg-ok-soft/60 text-ink"
                                : "border-line bg-surface-2 text-ink hover:border-brand/50 hover:bg-brand-tint/40"
                            }`}
                          >
                            <span
                              aria-hidden
                              className={`mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-md border-2 transition-colors ${
                                checked ? "border-ok bg-ok text-white" : "border-brand bg-surface"
                              }`}
                            >
                              {checked && <Check className="size-3.5" strokeWidth={3} />}
                            </span>
                            <span className={`text-sm leading-snug ${checked ? "line-through opacity-80" : "font-medium"}`}>
                              {p}
                            </span>
                          </button>
                        </li>
                      );
                    })}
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
                  className="min-h-12 rounded-xl border-2 border-line-strong bg-surface px-4 text-base text-ink focus:border-brand"
                />
              </div>
              <Button
                onClick={packet.onDownload}
                disabled={packet.state === "building"}
                aria-busy={packet.state === "building"}
                className="w-full sm:w-auto sm:self-start"
              >
                {packet.state === "building" ? <Spinner /> : <Download aria-hidden className="size-5" />}
                {packet.state === "building" ? t(lang, "packetBuilding") : t(lang, "packetDownload")}
              </Button>
              <div aria-live="polite">
                {packet.state === "done" && (
                  <p className="flex animate-fade items-center gap-2 rounded-xl bg-ok-soft p-3 font-medium text-ok">
                    <CircleCheck aria-hidden className="size-5" />
                    {t(lang, "packetReady")}
                  </p>
                )}
                {packet.state === "error" && (
                  <p role="alert" className="flex items-center gap-2 rounded-xl bg-danger-soft p-3 font-medium text-danger">
                    <TriangleAlert aria-hidden className="size-5" />
                    {t(lang, "packetError")}
                  </p>
                )}
              </div>
            </section>
            <FactsPanel facts={facts} lang={lang} />
          </div>

          {result.results.some((r) => r.program === "snap") && <InsightsCard lang={lang} />}

          <Feedback lang={lang} />

          <aside className="flex gap-3 rounded-2xl bg-sand p-4 text-sm leading-relaxed text-ink">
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

function ProgramCard({
  result,
  lang,
  decidedBy,
  decisionNote,
}: {
  result: ProgramResult;
  lang: Lang;
  decidedBy?: string;
  decisionNote?: string;
}) {
  const style = STATUS_STYLE[result.status] ?? STATUS_STYLE.needs_info;
  const label = statusLabels[lang][result.status] ?? statusLabels[lang].needs_info;
  const Icon = style.icon;
  return (
    <article
      aria-labelledby={`prog-${result.program}`}
      className={`flex h-full flex-col overflow-hidden rounded-3xl border-2 bg-surface shadow-[var(--shadow-card)] ${style.card}`}
    >
      <div className={`flex flex-col gap-3 p-5 sm:p-6 ${style.band}`}>
        <div className="flex flex-wrap items-start justify-between gap-3">
          <h2 id={`prog-${result.program}`} className="font-display text-2xl font-semibold">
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
        <DecidedBadge lang={lang} decidedBy={decidedBy} note={decisionNote} />
      </div>
      <WhyList result={result} lang={lang} />
    </article>
  );
}

/**
 * Splits the rule trail so the rules that decided the verdict come first.
 * Uses only what the rules engine returned: met (Yes), not met (No), unknown (null).
 * Compliance rules ("-CE-": hours, income, school) that are not met or unknown are shown
 * as "what's holding this up" when the result is at risk or needs more info.
 * Every other rule stays reachable in a collapsed group, unchanged.
 */
function WhyList({ result, lang }: { result: ProgramResult; lang: Lang }) {
  const decisive = result.hits.filter((h) => h.met === true);
  const unsettled = result.status === "at_risk" || result.status === "needs_info";
  const blocking = unsettled ? result.hits.filter((h) => h.met !== true && h.rule_id.includes("-CE-")) : [];
  const shown = new Set([...decisive, ...blocking].map((h) => h.rule_id));
  const rest = sortHits(result.hits.filter((h) => !shown.has(h.rule_id)));
  const notApply = rest.filter((h) => h.met === false).length;
  const unknown = rest.filter((h) => h.met === null).length;

  return (
    <div className="flex flex-col gap-5 p-5 sm:p-6">
      {decisive.length > 0 && (
        <section className="flex flex-col gap-2">
          <h3 className="flex items-center gap-2 text-sm font-semibold tracking-wide text-ok uppercase">
            <CircleCheck aria-hidden className="size-4" />
            {t(lang, unsettled ? "confirmedSoFar" : "decidedThis")}
          </h3>
          <ul className="flex flex-col gap-2">
            {decisive.map((h) => (
              <li key={h.rule_id}>
                <RuleRow hit={h} lang={lang} emphasis />
              </li>
            ))}
          </ul>
        </section>
      )}

      {blocking.length > 0 && (
        <section className="flex flex-col gap-2">
          <h3 className="flex items-center gap-2 text-sm font-semibold tracking-wide text-warn uppercase">
            <TriangleAlert aria-hidden className="size-4" />
            {t(lang, "holdingUp")}
          </h3>
          <ul className="flex flex-col gap-2">
            {blocking.map((h) => (
              <li key={h.rule_id}>
                <RuleRow hit={h} lang={lang} emphasis />
              </li>
            ))}
          </ul>
        </section>
      )}

      {decisive.length === 0 && blocking.length === 0 && (
        <h3 className="text-sm font-semibold tracking-wide text-muted uppercase">{t(lang, "whyTitle")}</h3>
      )}

      {rest.length > 0 && (
        <details className="group/others rounded-2xl border border-dashed border-line-strong bg-surface-2">
          <summary className="flex min-h-12 cursor-pointer items-center gap-3 rounded-2xl px-4 py-3 hover:bg-sand">
            <span className="flex min-w-0 flex-1 flex-col gap-0.5">
              <span className="font-semibold text-ink">{t(lang, "otherRules", { n: rest.length })}</span>
              <span className="text-sm text-muted">
                {notApply > 0 && <span className="whitespace-nowrap">{t(lang, "otherNotApply", { n: notApply })}</span>}
                {notApply > 0 && unknown > 0 && " · "}
                {unknown > 0 && <span className="whitespace-nowrap">{t(lang, "otherUnknown", { n: unknown })}</span>}
                {unknown > 0 && <span className="block">{t(lang, "otherUnknownHint")}</span>}
              </span>
            </span>
            <ChevronDown
              aria-hidden
              className="size-5 shrink-0 text-muted transition-transform group-open/others:rotate-180"
            />
          </summary>
          <ul className="flex flex-col gap-2 border-t border-line p-3">
            {rest.map((h) => (
              <li key={h.rule_id}>
                <RuleRow hit={h} lang={lang} />
              </li>
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}

function RuleRow({ hit, lang, emphasis = false }: { hit: RuleHit; lang: Lang; emphasis?: boolean }) {
  const met =
    hit.met === true
      ? { icon: CircleCheck, text: t(lang, "ruleMet"), cls: "text-emerald-800 bg-emerald-50" }
      : hit.met === false
        ? { icon: CircleX, text: t(lang, "ruleNotMet"), cls: "text-stone-700 bg-stone-100" }
        : { icon: CircleHelp, text: t(lang, "ruleUnknown"), cls: "text-amber-900 bg-amber-50" };
  const MetIcon = met.icon;
  const accent =
    hit.met === true
      ? "border-l-4 border-l-emerald-600"
      : hit.met === null
        ? "border-l-4 border-l-amber-500"
        : "";
  return (
    <details
      className={`group rounded-xl border transition-colors open:bg-surface-2 ${accent} ${
        emphasis ? "border-line-strong bg-surface shadow-[var(--shadow-card)]" : "border-line bg-surface"
      }`}
    >
      <summary className="flex min-h-12 cursor-pointer items-center gap-3 rounded-xl px-3 py-2 hover:bg-surface-2">
        <span className="flex flex-1 flex-col items-start gap-1 sm:flex-row sm:items-center sm:gap-3">
          <span className={`inline-flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-bold ${met.cls}`}>
            <MetIcon aria-hidden className="size-4" />
            {met.text}
          </span>
          <span className={`text-ink ${emphasis ? "font-semibold" : "font-medium"}`}>{hit.title}</span>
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
        <div className="flex flex-wrap items-center justify-between gap-2">
          {hit.citation_url ? (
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
          ) : (
            <span />
          )}
          <span className="rounded bg-sand px-2 py-0.5 font-mono text-[11px] font-medium text-muted">{hit.rule_id}</span>
        </div>
      </div>
    </details>
  );
}

/** Makes clear the verdict comes from deterministic rules, with a short expander that explains it. */
function DecidedBadge({ lang, decidedBy, note }: { lang: Lang; decidedBy?: string; note?: string }) {
  return (
    <details className="group rounded-xl border border-black/10 bg-white/80 text-sm">
      <summary className="flex min-h-11 cursor-pointer items-center gap-2 rounded-xl px-3 py-2 text-ink">
        <Scale aria-hidden className="size-4 shrink-0 text-brand" />
        <span className="flex-1 font-semibold">{t(lang, "decidedBadge")}</span>
        <span className="sr-only">: {t(lang, "decidedWhat")}</span>
        <ChevronDown aria-hidden className="size-4 shrink-0 text-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-1.5 border-t border-black/10 px-3 py-3 leading-relaxed text-ink">
        <p>{t(lang, "decidedHelp")}</p>
        {note ? (
          <p lang="en" className="text-xs text-muted">
            {note}
          </p>
        ) : (
          decidedBy && <p className="text-xs text-muted">{t(lang, "decidedSource", { v: decidedBy })}</p>
        )}
      </div>
    </details>
  );
}

/** "Was this right?" Held in local state only: this is the prototype of our feedback loop. */
function Feedback({ lang }: { lang: Lang }) {
  const [vote, setVote] = useState<"up" | "down" | null>(null);
  const [note, setNote] = useState("");
  const [sent, setSent] = useState(false);
  const noteId = useId();

  return (
    <section
      aria-labelledby="feedback-heading"
      className="flex flex-col gap-4 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] sm:p-6"
    >
      <div className="flex flex-wrap items-center gap-2">
        <h2 id="feedback-heading" className="font-display text-xl font-semibold text-ink">
          {t(lang, "feedbackTitle")}
        </h2>
        <Tag icon={FlaskConical}>{t(lang, "feedbackPrototype")}</Tag>
      </div>
      <div aria-live="polite">
        {sent ? (
          <p className="flex animate-fade items-center gap-2 rounded-xl bg-ok-soft p-3 font-medium text-ok">
            <CircleCheck aria-hidden className="size-5" />
            {t(lang, "feedbackThanks")}
          </p>
        ) : (
          <form
            className="flex flex-col gap-4"
            onSubmit={(e) => {
              e.preventDefault();
              if (vote) setSent(true);
            }}
          >
            <p className="text-muted">{t(lang, "feedbackIntro")}</p>
            <div role="group" aria-labelledby="feedback-heading" className="flex flex-col gap-2 sm:flex-row">
              {(
                [
                  { v: "up", icon: ThumbsUp, label: "feedbackYes" },
                  { v: "down", icon: ThumbsDown, label: "feedbackNo" },
                ] as const
              ).map((o) => (
                <button
                  key={o.v}
                  type="button"
                  aria-pressed={vote === o.v}
                  onClick={() => setVote(o.v)}
                  className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-xl border-2 px-4 font-semibold transition-colors ${
                    vote === o.v
                      ? "border-brand bg-brand text-white"
                      : "border-line-strong bg-surface text-ink hover:border-brand hover:bg-brand-tint"
                  }`}
                >
                  <o.icon aria-hidden className="size-5" />
                  {t(lang, o.label)}
                </button>
              ))}
            </div>
            {vote && (
              <div className="flex animate-fade flex-col gap-1">
                <label htmlFor={noteId} className="font-medium text-ink">
                  {t(lang, "feedbackNoteLabel")}
                </label>
                <textarea
                  id={noteId}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  rows={3}
                  className="rounded-xl border-2 border-line-strong bg-surface px-4 py-3 text-base text-ink focus:border-brand"
                />
              </div>
            )}
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <Button type="submit" variant="secondary" disabled={!vote} className="sm:self-start">
                {t(lang, "feedbackSend")}
              </Button>
              <p className="text-sm text-muted">{t(lang, "feedbackLocal")}</p>
            </div>
          </form>
        )}
      </div>
    </section>
  );
}
