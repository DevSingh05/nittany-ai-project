"use client";

// Act-on-it pieces for the results page (issue #48): read aloud, add the deadline to a calendar,
// and the "What to tell DHS" script. Nothing here calls a model. The script comes from
// POST /api/script (fixed templates). If that call fails the results page shows an error with a retry.

import { CalendarPlus, Copy, Square, Volume2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { getScript } from "@/lib/api";
import { formatDate, programLabels, statusLabels, t } from "@/lib/i18n";
import { buildIcsMany, downloadIcs } from "@/lib/ics";
import type { EvaluateResponse, Facts, Lang, ProgramResult, ProgramScript, ScriptResponse } from "@/lib/types";
import { Button } from "@/components/shared/ui";

const noopSubscribe = () => () => {};
const SPEECH_LANG: Record<Lang, string> = { en: "en-US", es: "es-US" };

function speechSupported(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window && "SpeechSynthesisUtterance" in window;
}

/** Best installed voice for the language: exact locale first, then any voice in that language. */
function pickVoice(lang: Lang): SpeechSynthesisVoice | undefined {
  const voices = window.speechSynthesis.getVoices();
  const norm = (v: SpeechSynthesisVoice) => v.lang.replace("_", "-").toLowerCase();
  return (
    voices.find((v) => norm(v) === SPEECH_LANG[lang].toLowerCase()) ?? voices.find((v) => norm(v).startsWith(lang))
  );
}

/**
 * "Listen" toggle using the browser's speechSynthesis. Renders nothing when the browser has no
 * speech support. Speaks one sentence per utterance so long text is not cut off, and stops when
 * pressed again, when another Listen button starts, or when the component goes away.
 */
export function ListenButton({ text, lang, label }: { text: string; lang: Lang; label: string }) {
  const supported = useSyncExternalStore(noopSubscribe, speechSupported, () => false);
  const [speaking, setSpeaking] = useState(false);
  const mine = useRef(false);

  useEffect(
    () => () => {
      if (mine.current && speechSupported()) window.speechSynthesis.cancel();
    },
    [],
  );

  const toggle = useCallback(() => {
    const synth = window.speechSynthesis;
    if (mine.current) {
      mine.current = false;
      setSpeaking(false);
      synth.cancel();
      return;
    }
    synth.cancel(); // stop any other Listen button
    const parts = text
      .split(/\n+|(?<=[.!?])\s+/)
      .map((s) => s.replace(/^-\s*/, "").trim())
      .filter(Boolean);
    if (parts.length === 0) return;
    const voice = pickVoice(lang);
    const stop = () => {
      mine.current = false;
      setSpeaking(false);
    };
    parts.forEach((part, i) => {
      const u = new SpeechSynthesisUtterance(part);
      u.lang = voice?.lang ?? SPEECH_LANG[lang];
      if (voice) u.voice = voice;
      u.rate = 0.95;
      u.onerror = stop;
      if (i === parts.length - 1) u.onend = stop;
      synth.speak(u);
    });
    mine.current = true;
    setSpeaking(true);
  }, [text, lang]);

  if (!supported) return null;
  return (
    <Button variant="quiet" size="sm" onClick={toggle} aria-pressed={speaking} aria-label={speaking ? `${t(lang, "listenStop")}: ${label}` : label}>
      {speaking ? <Square aria-hidden className="size-4" /> : <Volume2 aria-hidden className="size-4" />}
      {speaking ? t(lang, "listenStop") : t(lang, "listen")}
    </Button>
  );
}

/** One quiet link: a calendar file with every deadline and a reminder 7 days before each. */
export function CalendarLink({ results, lang, onDone }: { results: ProgramResult[]; lang: Lang; onDone: () => void }) {
  const withDeadline = results.filter((r): r is ProgramResult & { deadline: string } => Boolean(r.deadline));
  if (withDeadline.length === 0) return null;
  return (
    <Button
      variant="ghost"
      size="sm"
      className="self-start px-0"
      onClick={() => {
        const ics = buildIcsMany(
          withDeadline.map((r) => {
            const program = programLabels[lang][r.program] ?? r.program;
            return {
              uid: `${r.program}-${r.deadline}@coveragekeeper`,
              dateIso: r.deadline,
              title: t(lang, "calendarEventTitle", { program }),
              description: t(lang, "calendarEventBody", { program, date: formatDate(r.deadline, lang) }),
              alarm: t(lang, "calendarAlarm", { program }),
            };
          }),
        );
        downloadIcs("coveragekeeper-dates.ics", ics);
        onDone();
      }}
    >
      <CalendarPlus aria-hidden className="size-4 shrink-0" />
      {t(lang, "calendarAddAll")}
    </Button>
  );
}

function summaryText(results: ProgramResult[], lang: Lang): string {
  return results
    .map((r) => {
      const label = statusLabels[lang][r.status] ?? statusLabels[lang].needs_info;
      const line = t(lang, "summarySpoken", {
        program: programLabels[lang][r.program] ?? r.program,
        status: label.label,
        help: label.help,
      });
      return r.deadline ? `${line} ${t(lang, "summaryDeadlineSpoken", { date: formatDate(r.deadline, lang) })}` : line;
    })
    .join("\n");
}

/** Fetches the script for the current facts, results and language. Null while loading or on any failure. */
export function useScript(
  lang: Lang,
  facts: Facts,
  results: ProgramResult[],
): { data: ScriptResponse | null; failed: boolean; retry: () => void } {
  const [attempt, setAttempt] = useState(0);
  const key = useMemo(() => JSON.stringify([lang, facts, results, attempt]), [lang, facts, results, attempt]);
  const [state, setState] = useState<{ key: string; data: ScriptResponse | null; failed: boolean } | null>(null);
  useEffect(() => {
    let live = true;
    const [l, f, r] = JSON.parse(key) as [Lang, Facts, ProgramResult[]];
    getScript({ facts: f, results: r, documents: [], lang: l })
      .then((data) => live && setState({ key, data, failed: false }))
      .catch(() => live && setState({ key, data: null, failed: true }));
    return () => {
      live = false;
    };
  }, [key]);
  const current = state?.key === key ? state : null;
  return { data: current?.data ?? null, failed: !!current?.failed, retry: () => setAttempt((n) => n + 1) };
}

/** Spoken summary, tucked into a small "More" section so the default view stays quiet. */
export function ListenMore({ lang, result }: { lang: Lang; result: EvaluateResponse }) {
  const summary = summaryText(result.results, lang);
  return (
    <details className="group">
      <summary className="inline-flex min-h-11 cursor-pointer items-center gap-1 text-sm font-medium text-brand underline-offset-4 hover:underline">
        {t(lang, "moreMenu")}
      </summary>
      <div className="pt-2">
        <ListenButton text={summary} lang={lang} label={t(lang, "listenSummary")} />
      </div>
    </details>
  );
}

export function ScriptCard({
  script,
  lang,
  results,
  name,
  onAnswer,
}: {
  script: ScriptResponse;
  lang: Lang;
  results: ProgramResult[];
  name: string;
  onAnswer: (missingFacts: string[]) => void;
}) {
  return (
    <ul className={`grid gap-6 ${script.scripts.length > 1 ? "md:grid-cols-2" : ""}`}>
      {script.scripts.map((s) => (
        <li key={s.program}>
          <ProgramScriptBlock
            s={s}
            lang={lang}
            result={results.find((r) => r.program === s.program)}
            name={name}
            onAnswer={onAnswer}
          />
        </li>
      ))}
    </ul>
  );
}

const MAX_LINES = 2;
const MAX_ITEMS = 2;

/**
 * Plain card for one program: up to two sentences to say, one "bring or keep" line and the date.
 * A sentence is shown only when the rules engine says its rule is met for this person's facts.
 */
function ProgramScriptBlock({
  s,
  lang,
  result,
  name,
  onAnswer,
}: {
  s: ProgramScript;
  lang: Lang;
  result?: ProgramResult;
  name: string;
  onAnswer: (missingFacts: string[]) => void;
}) {
  const [copied, setCopied] = useState<"ok" | "failed" | null>(null);
  const program = programLabels[lang][s.program] ?? s.program;
  const metIds = new Set((result?.hits ?? []).filter((h) => h.met === true).map((h) => h.rule_id));
  const lines = s.lines.filter((ln) => metIds.has(ln.rule_id)).slice(0, MAX_LINES);
  const items = (s.attach_now.length > 0 ? s.attach_now : s.keep_for_later).slice(0, MAX_ITEMS);
  const bring = items.length > 0 ? t(lang, "scriptBring", { items: items.join(", ") }) : "";
  const date = result?.deadline ?? s.deadline;
  // The time model says what the date is. Without it the old wording stands.
  const next = result?.timeline?.next_date;
  const kind = next && next.date === date ? next.kind : s.next_date === date ? s.next_date_kind : "";
  const dateKey = kind === "renewal_due" ? "scriptRenewBy" : kind === "fair_hearing_by" ? "scriptHearingBy" : "scriptAnswerBy";
  const dateLine = date ? t(lang, dateKey, { date: formatDate(date, lang) }) : "";
  // Proof names come from the rules engine, which writes them in English.
  const proofLang = lang === "en" ? undefined : "en";

  const copy = async () => {
    const text = [name.trim(), t(lang, "scriptHeading", { program }), ...lines.map((l) => l.say), bring, dateLine]
      .filter(Boolean)
      .join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setCopied("ok");
    } catch {
      setCopied("failed");
    }
  };

  return (
    <article aria-labelledby={`script-${s.program}`} className="flex h-full flex-col gap-4 rounded-xl border border-line p-5 sm:p-6">
      <h3 id={`script-${s.program}`} className="font-display text-2xl text-ink">
        {t(lang, "scriptHeading", { program })}
      </h3>
      {lines.length === 0 ? (
        <>
          <p className="text-xl leading-snug text-ink">{t(lang, "scriptEmpty")}</p>
          <Button variant="secondary" className="self-start" onClick={() => onAnswer(result?.missing_facts ?? [])}>
            {t(lang, "scriptGoQuestions")}
          </Button>
        </>
      ) : (
        <>
          <ul className="flex flex-col gap-3">
            {lines.map((ln) => (
              <li key={ln.rule_id} className="text-xl leading-snug text-ink">
                “{ln.say}”
              </li>
            ))}
          </ul>
          {bring && (
            <p lang={proofLang} className="text-lg leading-snug text-ink">
              {bring}
            </p>
          )}
          {dateLine && <p className="text-lg leading-snug font-semibold text-ink">{dateLine}</p>}
          <div className="flex flex-wrap items-center gap-3">
            <Button variant="secondary" onClick={copy}>
              <Copy aria-hidden className="size-4" />
              {t(lang, "scriptCopyAll")}
              <span className="sr-only">: {program}</span>
            </Button>
            <span aria-live="polite" className="text-sm font-medium text-ink">
              {copied === "ok" && t(lang, "scriptCopied")}
              {copied === "failed" && t(lang, "scriptCopyFailed")}
            </span>
          </div>
        </>
      )}
      {s.source_url && (
        <details className="text-sm text-muted">
          <summary className="min-h-8 cursor-pointer">{t(lang, "detailsLabel")}</summary>
          <a
            href={s.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex min-h-8 items-center font-medium text-brand underline underline-offset-2"
          >
            {t(lang, "scriptSource")}
            <span className="sr-only"> {t(lang, "opensNewTab")}</span>
          </a>
        </details>
      )}
    </article>
  );
}
