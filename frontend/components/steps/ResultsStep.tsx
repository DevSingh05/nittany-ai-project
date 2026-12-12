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
  FlaskConical,
  Info,
  ListChecks,
  MessageSquareQuote,
  RefreshCw,
  Scale,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
  TriangleAlert,
} from "lucide-react";
import { useId, useState } from "react";
import { formatDate, formatMonth, programLabels, statusLabels, t, type MessageKey } from "@/lib/i18n";
import type {
  Cite,
  DateKind,
  EvaluateResponse,
  ExtractedDocument,
  Facts,
  Lang,
  ProgramResult,
  RuleHit,
  SourceStatus,
  Status,
  Timeline,
} from "@/lib/types";
import { PROGRAM_SHORT, caveatKey, verdictCaveats, verdictView } from "@/lib/verdict";
import { CalendarLink, ListenMore, ScriptCard, useScript } from "@/components/results/ActOnIt";
import { OverTime } from "@/components/results/OverTime";
import { InsightsCard } from "@/components/landing/InsightsPanel";
import { WhyPanel } from "@/components/results/WhyPanel";
import { CalendarDoodle, QuestionDoodle, StampDoodle } from "@/components/shared/Doodles";
import { FactsPanel } from "@/components/shared/FactsPanel";
import {
  Button,
  Disclosure,
  PageHeader,
  STATUS_STYLE,
  ShowMore,
  Spinner,
  Tag,
  daysBetween,
  useToday,
  ErrorNotice,
} from "@/components/shared/ui";

type Packet = {
  name: string;
  setName: (v: string) => void;
  onDownload: () => void;
  state: "idle" | "building" | "done" | "error";
};

const SEVERITY: Record<Status, number> = { at_risk: 3, needs_info: 2, exempt: 1, compliant: 0 };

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
  documents?: ExtractedDocument[];
  lang: Lang;
  facts: Facts;
  result: EvaluateResponse | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onMoreQuestions: (missingFacts: string[]) => void;
  packet: Packet;
}) {
  return (
    <div className="flex flex-col gap-8">
      <PageHeader title={t(lang, "resultsTitle")} />

      {loading && (
        <div className="flex flex-col gap-4">
          <p role="status" className="flex items-center gap-3 text-lg text-ink">
            <Spinner className="size-6 text-brand" />
            {t(lang, "checking")}
          </p>
          <div aria-hidden className="flex flex-col gap-3 rounded-2xl border border-line p-6">
            <span className="skeleton h-5 w-1/4" />
            <span className="skeleton h-10 w-1/2" />
            <span className="skeleton h-5 w-3/4" />
          </div>
        </div>
      )}

      {error && !loading && (
        <div role="alert" className="flex flex-col items-start gap-3 rounded-xl border border-danger p-5 text-danger">
          <p className="font-semibold">{t(lang, "resultsError")}</p>
          <p className="text-sm">{error}</p>
          <p className="text-sm">{t(lang, "resultsErrorNote")}</p>
          <Button variant="secondary" onClick={onRetry}>
            <RefreshCw aria-hidden className="size-4" />
            {t(lang, "tryAgain")}
          </Button>
        </div>
      )}

      {/* A result is shown only when the last check worked. Never beside an error. */}
      {result && !loading && !error && (
        <ResultBody
          lang={lang}
          facts={facts}
          result={result}
          packet={packet}
          onMoreQuestions={onMoreQuestions}
        />
      )}
    </div>
  );
}

function ResultBody({
  lang,
  facts,
  result,
  packet,
  onMoreQuestions,
}: {
  lang: Lang;
  facts: Facts;
  result: EvaluateResponse;
  packet: Packet;
  onMoreQuestions: (missingFacts: string[]) => void;
}) {
  const script = useScript(lang, facts, result.results);
  const proof = Array.from(
    new Set(result.results.flatMap((r) => r.hits.filter((h) => h.met).flatMap((h) => h.evidence_needed))),
  );
  const worst = result.results.reduce<Status>(
    (acc, r) => (SEVERITY[r.status] > SEVERITY[acc] ? r.status : acc),
    result.results[0]?.status ?? "needs_info",
  );
  const soonest = result.results
    .filter((r): r is ProgramResult & { deadline: string } => Boolean(r.deadline))
    .sort((a, b) => a.deadline.localeCompare(b.deadline))[0];
  // The time model says what the date is: a letter to answer, a renewal, a hearing request.
  const soonestKind = soonest?.timeline?.next_date?.date === soonest?.deadline ? soonest?.timeline?.next_date : null;
  const medicaid = result.results.find((r) => r.program === "medicaid" && r.timeline);
  const snap = result.results.find((r) => r.program === "snap" && r.timeline);
  const [calendarDone, setCalendarDone] = useState(false);
  const studentPath = facts.higher_education_student === true && (facts.programs ?? []).includes("snap");
  const showScript = Boolean(script.data && script.data.scripts.length > 0);

  return (
    <>
      <section className="grid animate-rise gap-6 rounded-2xl border border-line p-6 sm:grid-cols-[auto_1fr] sm:gap-8 sm:p-8">
        <VerdictDoodle status={worst} />
        <div className="flex flex-col gap-6">
          <Tag icon={ShieldCheck} tone="brand" className="self-start">
            {t(lang, "decidedBadge")}
          </Tag>
          <ul className={`grid gap-6 ${result.results.length > 1 ? "md:grid-cols-2" : ""}`}>
            {result.results.map((r) => (
              <li key={r.program}>
                <Verdict result={r} lang={lang} />
              </li>
            ))}
          </ul>
          {soonest && (
            <DateLine
              iso={soonest.deadline}
              program={programLabels[lang][soonest.program]}
              lang={lang}
              label={soonestKind ? DATE_LABEL[soonestKind.kind] : undefined}
            />
          )}
          {medicaid?.timeline && <MedicaidDates result={medicaid} timeline={medicaid.timeline} lang={lang} />}
          {snap?.timeline?.snap_period && snap.status !== "exempt" && (
            <p className="text-ink">
              {t(lang, "tlSnapPeriod", {
                end: formatDate(snap.timeline.snap_period.end, lang),
                next: formatDate(snap.timeline.snap_period.next_start, lang),
              })}
            </p>
          )}
          <div className="flex flex-col gap-2">
            <Button
              onClick={packet.onDownload}
              disabled={packet.state === "building"}
              aria-busy={packet.state === "building"}
              className="self-start"
            >
              {packet.state === "building" ? <Spinner /> : <Download aria-hidden className="size-5" />}
              {packet.state === "building" ? t(lang, "packetBuilding") : t(lang, "packetDownload")}
            </Button>
            <CalendarLink results={result.results} lang={lang} onDone={() => setCalendarDone(true)} />
            <PacketStatus lang={lang} state={packet.state} onRetry={packet.onDownload} />
            <div aria-live="polite">
              {calendarDone && (
                <p className="flex items-center gap-2 text-sm font-medium text-ok">
                  <CircleCheck aria-hidden className="size-5" />
                  {t(lang, "calendarDone")}
                </p>
              )}
            </div>
          </div>
        </div>
      </section>

      <p className="flex items-start gap-2 text-sm leading-relaxed text-ink">
        <Info aria-hidden className="mt-0.5 size-4 shrink-0 text-muted" />
        <span>
          <span className="font-semibold">{t(lang, "goodToKnow")}: </span>
          {t(lang, "goodToKnowBody")}
          {lang !== "en" && t(lang, "englishOnlyNote") && <> {t(lang, "englishOnlyNote")}</>}
        </span>
      </p>

      <ListenMore lang={lang} result={result} />

      {studentPath && <InsightsCard lang={lang} />}

      <div className="border-y border-line">
        <Disclosure title={t(lang, "discWhy")} icon={ListChecks}>
          <WhyList results={result.results} lang={lang} onAnswer={onMoreQuestions} />
        </Disclosure>

        {script.failed && (
          <Disclosure title={t(lang, "discTell")} icon={MessageSquareQuote}>
            <ErrorNotice message={t(lang, "scriptError")} retryLabel={t(lang, "tryAgain")} onRetry={script.retry} />
          </Disclosure>
        )}
        {showScript && script.data && (
          <Disclosure title={t(lang, "discTell")} icon={MessageSquareQuote}>
            <ScriptCard
              script={script.data}
              lang={lang}
              results={result.results}
              name={packet.name}
              onAnswer={onMoreQuestions}
            />
          </Disclosure>
        )}

        <Disclosure title={t(lang, "discNext")} icon={FileCheck}>
          {proof.length > 0 && (
            <div className="flex flex-col gap-2">
              <h3 className="font-semibold text-ink">{t(lang, "proofNeeded")}</h3>
              <ShowMore
                items={proof}
                moreLabel={t(lang, "showMore", { n: "{n}" })}
                lessLabel={t(lang, "showLess")}
                render={(p) => (
                  <li key={p} className="flex items-start gap-2 text-ink">
                    <span aria-hidden className="mt-1.5 size-3.5 shrink-0 rounded-sm border border-brand" />
                    {p}
                  </li>
                )}
              />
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
              className="min-h-12 max-w-md rounded-lg border border-line-strong bg-surface px-4 text-base text-ink focus:border-brand"
            />
          </div>
        </Disclosure>

        <OverTime lang={lang} facts={facts} />

        <Disclosure title={t(lang, "discFacts")} icon={ListChecks}>
          <FactsPanel facts={facts} lang={lang} />
        </Disclosure>

        <Disclosure title={t(lang, "discRules")} icon={Scale}>
          <div className="flex flex-col gap-2 text-sm text-ink">
            <p>{t(lang, "decidedHelp")}</p>
            {result.decision_note ? (
              <p lang="en" className="text-muted">
                {result.decision_note}
              </p>
            ) : (
              result.decided_by && <p className="text-muted">{t(lang, "decidedSource", { v: result.decided_by })}</p>
            )}
            {result.rules_version && <p className="text-muted">{t(lang, "rulesVersion", { v: result.rules_version })}</p>}
            {result.disclaimer && (
              <p lang="en" className="text-muted">
                {result.disclaimer}
              </p>
            )}
          </div>
          <WhyPanel lang={lang} facts={facts} />
          <Feedback lang={lang} />
        </Disclosure>
      </div>
    </>
  );
}

function VerdictDoodle({ status }: { status: Status }) {
  const cls = `hidden size-24 sm:block ${STATUS_STYLE[status].iconColor}`;
  if (status === "at_risk") return <CalendarDoodle className={cls} />;
  if (status === "needs_info") return <QuestionDoodle className={cls} />;
  return <StampDoodle className={cls} />;
}

/** One plain line for a rule whose source is not settled: in court, or a choice Pennsylvania can change. */
function Caveat({ status, lang }: { status: SourceStatus | undefined; lang: Lang }) {
  const key = caveatKey(status);
  if (!key) return null;
  return (
    <p className="flex items-start gap-2 text-base leading-snug font-medium text-ink">
      <TriangleAlert aria-hidden className="mt-0.5 size-5 shrink-0 text-warn" />
      {t(lang, key)}
    </p>
  );
}

/**
 * Program name, a short definite chip, and the sentence under it: what, then why.
 * The why is the deciding rule's own reason (engine text, in English), with the link to its source.
 * A caveat shows only when that rule's source is not settled. That DHS has the final say is said once
 * on the page ("Good to know"), not here.
 */
function Verdict({ result, lang }: { result: ProgramResult; lang: Lang }) {
  const style = STATUS_STYLE[result.status] ?? STATUS_STYLE.needs_info;
  const label = statusLabels[lang][result.status] ?? statusLabels[lang].needs_info;
  const Icon = style.icon;
  const view = verdictView(result);
  const program = PROGRAM_SHORT[result.program] ?? result.program;
  const lead =
    view.kind === "exempt"
      ? t(lang, "verdictExempt", { program })
      : view.kind === "compliant"
        ? t(lang, "verdictCompliant", { program })
        : view.kind === "at_risk_gate"
          ? t(lang, "verdictAtRiskGate")
          : view.kind === "at_risk"
            ? t(lang, "verdictAtRisk", { reason: view.hit.title })
            : view.kind === "needs_info"
              ? t(lang, "verdictNeeds", { reason: view.hit.title })
              : label.help;
  const reason = "reason" in view ? view.reason : null;
  const source = "reason" in view ? view.hit : null;
  return (
    <div className="flex flex-col gap-2">
      <h2 className="text-sm font-medium tracking-wide text-muted uppercase">
        {programLabels[lang][result.program] ?? result.program}
      </h2>
      <p className={`flex items-center gap-3 font-display text-4xl leading-tight sm:text-5xl ${style.iconColor}`}>
        <Icon aria-hidden className="size-8 shrink-0 sm:size-10" strokeWidth={1.5} />
        {label.label}
      </p>
      <p className="text-lg leading-snug text-ink">
        {lead}
        {reason && <span lang="en"> {reason}</span>}
      </p>
      {source?.citation_url && (
        <a
          href={source.citation_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex min-h-6 items-center gap-1 self-start text-sm font-semibold text-brand underline underline-offset-2"
        >
          {t(lang, "readRule")}
          <span className="sr-only">: {source.title}</span>
          <ExternalLink aria-hidden className="size-4" />
          <span className="sr-only">{t(lang, "opensNewTab")}</span>
        </a>
      )}
      {verdictCaveats(result).map((c) => (
        <Caveat key={c} status={c} lang={lang} />
      ))}
    </div>
  );
}

const DATE_LABEL: Partial<Record<DateKind, MessageKey>> = {
  answer_letter_by: "dateAnswerLetterBy",
  renewal_due: "dateRenewalDue",
  fair_hearing_by: "dateFairHearingBy",
};

/** The Medicaid dates in plain words. Every sentence comes from a date rule the server sends with its source. */
function MedicaidDates({ result, timeline: tl, lang }: { result: ProgramResult; timeline: Timeline; lang: Lang }) {
  const firstLoss = tl.dates.find((d) => d.kind === "first_loss_possible");
  const renewal = tl.dates.find((d) => d.kind === "renewal_due");
  const stage = tl.hold_harmless?.stage;
  const lines: string[] = [];
  if (renewal?.month_only)
    lines.push(`${t(lang, "dateRenewalDueMonth")} ${formatMonth(renewal.date.slice(0, 7), lang)}.`);
  else if (renewal) lines.push(`${t(lang, "dateRenewalDue")} ${formatDate(renewal.date, lang)}.`);
  const win = tl.window;
  if (win && win.months.length > 0 && result.status !== "exempt") {
    const a = formatMonth(win.months[0], lang);
    const b = formatMonth(win.months[win.months.length - 1], lang);
    lines.push(t(lang, win.kind === "renewal" ? "tlWindow" : "tlWindowApply", { a, b }));
  }
  if (tl.best_month?.qualifies && tl.best_month.in_window)
    lines.push(t(lang, "tlBestMonth", { month: formatMonth(tl.best_month.month, lang) }));
  if (firstLoss) {
    const tail = stage === "hold_harmless" ? "tlProtected" : stage === "enforced" ? "tlEnforced" : null;
    lines.push(
      [t(lang, "tlFirstLoss", { date: formatDate(firstLoss.date, lang) }), tail ? t(lang, tail) : ""].filter(Boolean).join(" "),
    );
  }
  const wr = tl.work_rule_renewal;
  if (wr && !wr.is_next_renewal) lines.push(t(lang, "tlWorkRule", { month: formatMonth(wr.month, lang) }));
  lines.push(t(lang, "tlStillAnswer"));
  const cites = [firstLoss?.source, tl.hold_harmless?.source, wr?.source, win?.source, win?.lookback_source].filter(
    (c): c is Cite => Boolean(c),
  );
  const unique = [...new Map(cites.map((c) => [c.rule, c])).values()];
  return (
    <section aria-labelledby="tl-heading" className="flex flex-col gap-2 border-t border-line pt-4 text-ink">
      <h3 id="tl-heading" className="font-semibold">
        {t(lang, "tlTitle")}
      </h3>
      {lines.map((line) => (
        <p key={line}>{line}</p>
      ))}
      {unique.length > 0 && (
        <details className="text-sm">
          <summary className="min-h-11 cursor-pointer py-2 font-semibold text-brand">{t(lang, "tlSources")}</summary>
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
                </a>
                . {t(lang, "tlChecked", { date: formatDate(c.checked_on, lang) })}
              </li>
            ))}
          </ul>
        </details>
      )}
    </section>
  );
}

function DateLine({ iso, program, lang, label }: { iso: string; program: string; lang: Lang; label?: MessageKey }) {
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
    <p className="flex flex-wrap items-center gap-x-2 gap-y-1 border-t border-line pt-4 text-lg text-ink">
      <CalendarClock aria-hidden className="size-5 shrink-0 text-ink" strokeWidth={1.5} />
      <span className="font-semibold">{t(lang, label ?? "deadline")}:</span>
      <span>
        {formatDate(iso, lang)} ({program})
      </span>
      {countdown && <span className="text-muted">{countdown}</span>}
    </p>
  );
}

function PacketStatus({ lang, state, onRetry }: { lang: Lang; state: Packet["state"]; onRetry: () => void }) {
  return (
    <div aria-live="polite">
      {state === "done" && (
        <p className="flex animate-fade items-center gap-2 text-sm font-medium text-ok">
          <CircleCheck aria-hidden className="size-5" />
          {t(lang, "packetReady")}
        </p>
      )}
      {state === "error" && (
        <ErrorNotice message={t(lang, "packetError")} retryLabel={t(lang, "tryAgain")} onRetry={onRetry} />
      )}
    </div>
  );
}

// Rules that decided come first, then rules that do not apply.
function WhyList({
  results,
  lang,
  onAnswer,
}: {
  results: ProgramResult[];
  lang: Lang;
  onAnswer: (missingFacts: string[]) => void;
}) {
  return (
    <div className="flex flex-col gap-6">
      <p className="text-sm text-muted">{t(lang, "whyListNote")}</p>
      {results.map((r) => {
        const unsettled = r.status === "at_risk" || r.status === "needs_info";
        const blocking = (h: RuleHit) => unsettled && h.met !== true && h.rule_id.includes("-CE-");
        const open = r.hits.filter((h) => h.met === null);
        const rest = r.hits
          .filter((h) => h.met !== null)
          .sort((a, b) => (a.met === true ? 0 : 1) - (b.met === true ? 0 : 1));
        return (
          <div key={r.program} className="flex flex-col gap-4">
            <h3 className="font-display text-xl text-ink">{programLabels[lang][r.program] ?? r.program}</h3>
            {open.length > 0 && (
              <div className="flex flex-col gap-2">
                <h4 className="text-sm font-semibold text-ink">{t(lang, "whyNeedsFact")}</h4>
                <ShowMore
                  items={open}
                  moreLabel={t(lang, "showMore", { n: "{n}" })}
                  lessLabel={t(lang, "showLess")}
                  render={(h) => (
                    <li key={h.rule_id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-line px-3 py-2">
                      <span className="min-w-0 flex-1">
                        <span className="block text-ink">{h.title}</span>
                        <span className="text-xs font-semibold text-amber-800">{t(lang, "ruleUnknown")}</span>
                      </span>
                      <Button variant="secondary" size="sm" onClick={() => onAnswer(r.missing_facts)}>
                        {t(lang, "answerBtn")}
                        <span className="sr-only">: {h.title}</span>
                      </Button>
                    </li>
                  )}
                />
              </div>
            )}
            <ShowMore
              items={rest}
              moreLabel={t(lang, "showMore", { n: "{n}" })}
              lessLabel={t(lang, "showLess")}
              render={(h) => (
                <li key={h.rule_id}>
                  <RuleRow hit={h} lang={lang} emphasis={h.met === true || blocking(h)} />
                </li>
              )}
            />
          </div>
        );
      })}
    </div>
  );
}

function RuleRow({ hit, lang, emphasis = false }: { hit: RuleHit; lang: Lang; emphasis?: boolean }) {
  const met =
    hit.met === true
      ? { icon: CircleCheck, text: t(lang, "ruleMet"), cls: "text-green-800" }
      : hit.met === false
        ? { icon: CircleX, text: t(lang, "ruleNotMet"), cls: "text-muted" }
        : { icon: CircleHelp, text: t(lang, "ruleUnknown"), cls: "text-amber-800" };
  const MetIcon = met.icon;
  return (
    <details className="group rounded-lg border border-line open:bg-surface-2">
      <summary className="flex min-h-12 cursor-pointer items-center gap-3 rounded-lg px-3 py-2 hover:bg-surface-2">
        <span className="flex flex-1 flex-col items-start gap-1 sm:flex-row sm:items-center sm:gap-3">
          <span className={`inline-flex shrink-0 items-center gap-1 text-xs font-semibold ${met.cls}`}>
            <MetIcon aria-hidden className="size-4" />
            {met.text}
          </span>
          <span className={`text-ink ${emphasis ? "font-semibold" : ""}`}>{hit.title}</span>
        </span>
        <ChevronDown aria-hidden className="size-5 shrink-0 text-muted transition-transform group-open:rotate-180" />
      </summary>
      <div className="flex flex-col gap-3 border-t border-line px-3 py-3 text-ink">
        <p className="leading-relaxed">{hit.explanation}</p>
        {hit.met !== false && <Caveat status={hit.source_status} lang={lang} />}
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
        <details className="text-xs text-muted">
          <summary className="min-h-6 cursor-pointer">{t(lang, "detailsLabel")}</summary>
          <p className="pt-1 font-mono">{hit.rule_id}</p>
        </details>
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

/** "Was this right?" Held in local state only: this is the prototype of our feedback loop. */
function Feedback({ lang }: { lang: Lang }) {
  const [vote, setVote] = useState<"up" | "down" | null>(null);
  const [note, setNote] = useState("");
  const [sent, setSent] = useState(false);
  const noteId = useId();

  return (
    <section aria-labelledby="feedback-heading" className="flex flex-col gap-4 border-t border-line pt-6">
      <div className="flex flex-wrap items-center gap-2">
        <h3 id="feedback-heading" className="font-display text-xl text-ink">
          {t(lang, "feedbackTitle")}
        </h3>
        <Tag icon={FlaskConical}>{t(lang, "feedbackPrototype")}</Tag>
      </div>
      <div aria-live="polite">
        {sent ? (
          <p className="flex animate-fade items-center gap-2 font-medium text-ok">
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
                  className={`inline-flex min-h-12 items-center justify-center gap-2 rounded-lg border px-4 font-medium transition-colors ${
                    vote === o.v
                      ? "border-brand bg-brand text-white"
                      : "border-line-strong text-ink hover:border-brand hover:bg-brand-tint"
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
                  className="rounded-lg border border-line-strong bg-surface px-4 py-3 text-base text-ink focus:border-brand"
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
