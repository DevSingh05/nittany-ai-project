"use client";

// "Act on it" block for the results page (issue #48): read aloud, add the deadline to a calendar,
// and the "What to tell DHS" script. Nothing here calls a model. The script comes from
// POST /api/script (fixed templates) and the card is hidden if that call fails.

import { CalendarPlus, CircleCheck, Copy, ExternalLink, MessageSquareQuote, Square, Volume2 } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from "react";
import { getScript } from "@/lib/api";
import { formatDate, programLabels, statusLabels, t } from "@/lib/i18n";
import { buildIcs, downloadIcs } from "@/lib/ics";
import type { EvaluateResponse, Facts, Lang, ProgramResult, ProgramScript, ScriptResponse } from "@/lib/types";
import { Button, Tag } from "@/components/shared/ui";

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

/** Downloads an .ics file for one program deadline, with a reminder 7 days before. */
function CalendarButton({ result, lang, onDone }: { result: ProgramResult; lang: Lang; onDone: () => void }) {
  const iso = result.deadline;
  if (!iso) return null;
  const program = programLabels[lang][result.program] ?? result.program;
  return (
    <Button
      variant="quiet"
      size="sm"
      className="text-left"
      onClick={() => {
        const ics = buildIcs({
          uid: `${result.program}-${iso}@coveragekeeper`,
          dateIso: iso,
          title: t(lang, "calendarEventTitle", { program }),
          description: t(lang, "calendarEventBody", { program, date: formatDate(iso, lang) }),
          alarm: t(lang, "calendarAlarm", { program }),
        });
        downloadIcs(`coveragekeeper-${result.program}-deadline.ics`, ics);
        onDone();
      }}
    >
      <CalendarPlus aria-hidden className="size-4 shrink-0" />
      <span>
        {t(lang, "calendarAdd", { program })}
        <span className="block text-xs font-normal text-muted">{formatDate(iso, lang)}</span>
      </span>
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
function useScript(lang: Lang, facts: Facts, results: ProgramResult[]): ScriptResponse | null {
  const key = useMemo(() => JSON.stringify([lang, facts, results]), [lang, facts, results]);
  const [state, setState] = useState<{ key: string; data: ScriptResponse | null } | null>(null);
  useEffect(() => {
    let live = true;
    const [l, f, r] = JSON.parse(key) as [Lang, Facts, ProgramResult[]];
    getScript({ facts: f, results: r, documents: [], lang: l }).then((data) => {
      if (live) setState({ key, data });
    });
    return () => {
      live = false;
    };
  }, [key]);
  return state?.key === key ? state.data : null;
}

export function ActOnIt({ lang, facts, result }: { lang: Lang; facts: Facts; result: EvaluateResponse }) {
  const script = useScript(lang, facts, result.results);
  const [calendarDone, setCalendarDone] = useState(false);
  const withDeadline = result.results.filter((r) => r.deadline);
  const summary = summaryText(result.results, lang);

  return (
    <div className="flex flex-col gap-4">
      <section
        aria-labelledby="act-heading"
        className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] sm:p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="act-heading" className="font-display text-xl font-semibold text-ink">
            {t(lang, "actTitle")}
          </h2>
          <ListenButton text={summary} lang={lang} label={t(lang, "listenSummary")} />
        </div>
        {withDeadline.length > 0 && (
          <>
            <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap">
              {withDeadline.map((r) => (
                <CalendarButton key={r.program} result={r} lang={lang} onDone={() => setCalendarDone(true)} />
              ))}
            </div>
            <p className="text-sm text-muted">{t(lang, "calendarHelp")}</p>
          </>
        )}
        <div aria-live="polite">
          {calendarDone && (
            <p className="flex animate-fade items-center gap-2 rounded-xl bg-ok-soft p-3 text-sm font-medium text-ok">
              <CircleCheck aria-hidden className="size-5" />
              {t(lang, "calendarDone")}
            </p>
          )}
        </div>
      </section>

      {script && script.scripts.length > 0 && <ScriptCard script={script} lang={lang} />}
    </div>
  );
}

function ScriptCard({ script, lang }: { script: ScriptResponse; lang: Lang }) {
  return (
    <section
      aria-labelledby="script-heading"
      className="flex animate-fade flex-col gap-4 rounded-3xl border-2 border-brand bg-surface p-5 shadow-[var(--shadow-card)] sm:p-6"
    >
      <div className="flex flex-col gap-2">
        <h2 id="script-heading" className="flex items-center gap-3 font-display text-2xl font-semibold text-ink">
          <span className="flex size-11 shrink-0 items-center justify-center rounded-2xl bg-brand-soft">
            <MessageSquareQuote aria-hidden className="size-6 text-brand" />
          </span>
          {t(lang, "scriptTitle")}
        </h2>
        <p className="text-ink">{t(lang, "scriptIntro")}</p>
        <Tag className="self-start">{t(lang, "scriptNoAi")}</Tag>
      </div>
      <ul className={`grid gap-4 ${script.scripts.length > 1 ? "md:grid-cols-2" : ""}`}>
        {script.scripts.map((s) => (
          <li key={s.program}>
            <ProgramScriptBlock s={s} lang={lang} disclaimer={script.disclaimer} />
          </li>
        ))}
      </ul>
      <p className="rounded-xl bg-sand p-3 text-sm font-medium text-ink">{script.disclaimer}</p>
    </section>
  );
}

function ProgramScriptBlock({ s, lang, disclaimer }: { s: ProgramScript; lang: Lang; disclaimer: string }) {
  const [copied, setCopied] = useState<"ok" | "failed" | null>(null);
  const program = programLabels[lang][s.program] ?? s.program;
  const full = `${program}\n${s.text}\n\n${disclaimer}`;
  // Proof names come from the rules engine, which writes them in English.
  const proofLang = lang === "en" ? undefined : "en";

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(full);
      setCopied("ok");
    } catch {
      setCopied("failed");
    }
  };

  return (
    <article
      aria-labelledby={`script-${s.program}`}
      className="flex h-full flex-col gap-3 rounded-2xl border border-line-strong bg-surface-2 p-4"
    >
      <h3 id={`script-${s.program}`} className="font-display text-lg font-semibold text-ink">
        {program}
      </h3>
      <p className="text-ink">{s.intro}</p>
      {s.lines.length > 0 && (
        <ul className="flex flex-col gap-2">
          {s.lines.map((ln) => (
            <li key={ln.rule_id} className="flex flex-col gap-1 rounded-xl border-l-4 border-brand bg-surface px-3 py-2">
              <p className="text-lg leading-snug font-semibold text-ink">“{ln.say}”</p>
              {!ln.templated && ln.detail && (
                <p lang={proofLang} className="text-sm text-ink">
                  {ln.detail}
                </p>
              )}
              <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
                <span>{t(lang, "scriptRule", { id: ln.rule_id })}</span>
                {ln.citation_url && (
                  <a
                    href={ln.citation_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex min-h-6 items-center gap-1 font-semibold text-brand underline underline-offset-2"
                  >
                    {t(lang, "readRule")}
                    <ExternalLink aria-hidden className="size-3.5" />
                    <span className="sr-only">{t(lang, "opensNewTab")}</span>
                  </a>
                )}
              </p>
            </li>
          ))}
        </ul>
      )}
      {s.attach_note && <ProofList note={s.attach_note} items={s.attach_now} itemLang={proofLang} />}
      {s.keep_note && <ProofList note={s.keep_note} items={s.keep_for_later} itemLang={proofLang} />}
      {s.deadline_text && <p className="rounded-xl bg-warn-soft px-3 py-2 text-sm font-medium text-amber-950">{s.deadline_text}</p>}
      {s.source_url && (
        <a
          href={s.source_url}
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1 self-start text-sm font-semibold text-brand underline underline-offset-2"
        >
          {t(lang, "scriptSourceDhs")}
          <ExternalLink aria-hidden className="size-4 shrink-0" />
          <span className="sr-only">{t(lang, "opensNewTab")}</span>
        </a>
      )}
      <div className="mt-auto flex flex-wrap items-center gap-2 pt-1">
        <Button variant="secondary" size="sm" onClick={copy} aria-label={t(lang, "scriptCopyFor", { program })}>
          <Copy aria-hidden className="size-4" />
          {t(lang, "scriptCopy")}
        </Button>
        <ListenButton text={full} lang={lang} label={`${t(lang, "listenScript")}: ${program}`} />
        <span aria-live="polite" className="text-sm font-medium text-ink">
          {copied === "ok" && t(lang, "scriptCopied")}
          {copied === "failed" && t(lang, "scriptCopyFailed")}
        </span>
      </div>
    </article>
  );
}

function ProofList({ note, items, itemLang }: { note: string; items: string[]; itemLang?: string }) {
  return (
    <div className="text-sm text-ink">
      <p className="font-semibold">{note}</p>
      {items.length > 0 && (
        <ul className="list-disc pl-5">
          {items.map((e) => (
            <li key={e} lang={itemLang}>
              {e}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
