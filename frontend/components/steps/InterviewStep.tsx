"use client";

import { ArrowRight, CircleCheck, RefreshCw, Send, ShieldAlert, ShieldCheck, Sparkles } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { factLabels, t } from "@/lib/i18n";
import type { ChatMessage, FactKey, Facts, GuardReport, Lang, PendingFact } from "@/lib/types";
import { FactsPanel, formatFact } from "@/components/shared/FactsPanel";
import { Button, PageHeader, Tag } from "@/components/shared/ui";

export function InterviewStep({
  lang,
  facts,
  messages,
  guards,
  pendingFacts,
  pending,
  error,
  done,
  choices,
  progress,
  onSend,
  onRetry,
  onAnswerPending,
  onFinish,
}: {
  lang: Lang;
  facts: Facts;
  messages: ChatMessage[];
  guards: Record<number, GuardReport>;
  pendingFacts: PendingFact[];
  pending: boolean;
  error: string | null;
  done: boolean;
  choices: string[];
  progress: { asked: number; total: number } | null;
  onSend: (text: string) => void;
  onRetry: () => void;
  onAnswerPending: (fact: PendingFact, yes: boolean) => void;
  onFinish: () => void;
}) {
  const [draft, setDraft] = useState("");
  const logRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Scroll only the chat log, never the page, so the header stays put on phones.
    const el = logRef.current;
    if (!el) return;
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    el.scrollTo({ top: el.scrollHeight, behavior: reduce ? "auto" : "smooth" });
  }, [messages.length, pending]);

  function submit(e: FormEvent) {
    e.preventDefault();
    const text = draft.trim();
    if (!text || pending) return;
    onSend(text);
    setDraft("");
  }

  const canQuickReply = !pending && !done && !error && messages.at(-1)?.role === "assistant";
  // The demo interviewer sends its own quick replies. The live model does not, so use yes, no and I do not know.
  const replies = choices.length > 0 ? choices : [t(lang, "quickYes"), t(lang, "quickNo"), t(lang, "quickNotSure")];

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={t(lang, "interviewTitle")} intro={t(lang, "interviewIntro")} />

      <div className="grid gap-5 lg:grid-cols-[1fr_19rem] lg:items-start">
        <div className="flex flex-col overflow-hidden rounded-2xl border border-line bg-surface">
          <div
            ref={logRef}
            role="log"
            tabIndex={0}
            aria-live="polite"
            aria-label={t(lang, "chatLog")}
            className="flex max-h-[58vh] min-h-80 flex-col gap-4 overflow-y-auto p-4 sm:p-5"
          >
            {messages.length === 0 && !pending && !error && (
              <p className="m-auto text-center text-muted">{t(lang, "chatStarting")}</p>
            )}
            {messages.map((m, i) => (
              <Bubble key={i} message={m} lang={lang} guard={guards[i]} />
            ))}
            {pending && (
              <div role="status" className="flex animate-fade items-center gap-3 self-start">
                <Avatar />
                <span className="flex items-center gap-1.5 rounded-2xl rounded-bl-md bg-sand px-4 py-3.5">
                  <span className="sr-only">{t(lang, "thinking")}</span>
                  {[0, 1, 2].map((d) => (
                    <span
                      key={d}
                      aria-hidden
                      className="size-2 animate-pulse-soft rounded-full bg-muted"
                      style={{ animationDelay: `${d * 160}ms` }}
                    />
                  ))}
                </span>
              </div>
            )}
            {error && (
              <div role="alert" className="flex flex-col items-start gap-2 rounded-xl bg-danger-soft p-3 text-danger">
                <p className="font-semibold">{t(lang, "interviewError")}</p>
                <p className="text-sm">{error}</p>
                <Button variant="secondary" size="sm" onClick={onRetry}>
                  <RefreshCw aria-hidden className="size-4" />
                  {t(lang, "tryAgain")}
                </Button>
              </div>
            )}
          </div>

          {pendingFacts.length > 0 && (
            <PendingFacts facts={pendingFacts} lang={lang} disabled={pending} onAnswer={onAnswerPending} />
          )}

          {progress && !done && (
            <p className="border-t border-line bg-surface-2 px-4 pt-3 text-sm font-medium text-muted sm:px-5">
              {t(lang, "interviewProgress", { n: progress.asked, total: progress.total })}
            </p>
          )}

          {canQuickReply && (
            <div
              role="group"
              aria-label={t(lang, "quickReplies")}
              className="flex flex-wrap gap-2 bg-surface-2 px-4 pt-3 sm:px-5"
            >
              {replies.map((label) => (
                <button
                  key={label}
                  type="button"
                  onClick={() => onSend(label)}
                  className="min-h-11 min-w-16 rounded-full border border-brand/50 bg-brand-tint px-5 text-sm font-semibold text-brand-dark transition-[background-color,border-color,transform] hover:border-brand hover:bg-brand-soft active:translate-y-px"
                >
                  {label}
                </button>
              ))}
            </div>
          )}

          <form onSubmit={submit} className="flex gap-2 bg-surface-2 p-4 sm:p-5">
            <label htmlFor="chat-input" className="sr-only">
              {t(lang, "typeAnswer")}
            </label>
            <input
              id="chat-input"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder={t(lang, "typeAnswer")}
              autoComplete="off"
              maxLength={2000} // MAX_MESSAGE_CHARS in backend/app/schemas.py
              className="min-h-12 min-w-0 flex-1 rounded-xl border border-line-strong bg-surface px-4 text-base text-ink placeholder:text-stone-500 focus:border-brand"
            />
            <Button type="submit" disabled={!draft.trim() || pending} aria-label={t(lang, "send")} className="px-4">
              <Send aria-hidden className="size-5" />
              <span className="hidden sm:inline">{t(lang, "send")}</span>
            </Button>
          </form>
        </div>

        <aside className="flex flex-col gap-4 lg:sticky lg:top-20">
          <FactsPanel facts={facts} lang={lang} />
        </aside>
      </div>

      <div className="flex flex-col-reverse gap-3 border-t border-line pt-5 sm:flex-row sm:items-center sm:justify-end">
        {done ? (
          <>
            <p className="flex items-center justify-center gap-2 font-medium text-ok sm:mr-auto sm:justify-start">
              <CircleCheck aria-hidden className="size-5" />
              {t(lang, "interviewDone")}
            </p>
            <Button onClick={onFinish}>
              {t(lang, "seeResults")}
              <ArrowRight aria-hidden className="size-5" />
            </Button>
          </>
        ) : (
          <Button variant="secondary" onClick={onFinish}>
            {t(lang, "skipToResults")}
            <ArrowRight aria-hidden className="size-5" />
          </Button>
        )}
      </div>
    </div>
  );
}

function Avatar({ className = "" }: { className?: string }) {
  return (
    <span
      aria-hidden
      className={`flex size-8 shrink-0 items-center justify-center rounded-full bg-brand text-white ${className}`}
    >
      <Sparkles className="size-4" />
    </span>
  );
}

/** Facts the live interviewer wrote down but could not trace to the person's words. One tap each: yes or no. */
function PendingFacts({
  facts,
  lang,
  disabled,
  onAnswer,
}: {
  facts: PendingFact[];
  lang: Lang;
  disabled: boolean;
  onAnswer: (fact: PendingFact, yes: boolean) => void;
}) {
  return (
    <section
      aria-labelledby="pending-heading"
      className="flex flex-col gap-2 border-t border-line bg-warn-soft px-4 py-3 sm:px-5"
    >
      <h2 id="pending-heading" className="text-sm font-semibold text-ink">
        {t(lang, "pendingTitle")}
      </h2>
      <p className="text-sm text-muted">{t(lang, "pendingHelp")}</p>
      <ul className="flex flex-col gap-2">
        {facts.map((p) => {
          const key = p.field as FactKey;
          const label = factLabels[lang][key] ?? p.field;
          const value = formatFact(key, { [p.field]: p.value } as Facts, lang);
          const id = `pending-${p.field}`;
          return (
            <li key={p.field} className="flex flex-wrap items-center gap-x-3 gap-y-2">
              <p id={id} className="min-w-0 flex-1 basis-40 text-base text-ink">
                {label}: <strong className="font-semibold">{value}</strong>
              </p>
              <div role="group" aria-labelledby={id} className="flex gap-2">
                <Button size="sm" disabled={disabled} onClick={() => onAnswer(p, true)}>
                  {t(lang, "pendingYes")}
                </Button>
                <Button variant="secondary" size="sm" disabled={disabled} onClick={() => onAnswer(p, false)}>
                  {t(lang, "pendingNo")}
                </Button>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function GuardNote({ guard, lang }: { guard: GuardReport; lang: Lang }) {
  const verified = guard.verified ?? guard.checked ?? 0;
  const rejected = guard.rejected ?? [];
  const doubleChecked = guard.fallback_used || guard.repaired;
  if (verified === 0 && rejected.length === 0 && !doubleChecked) return null;
  return (
    <div className="flex flex-col items-start gap-1.5">
      <div className="flex flex-wrap gap-1.5">
        {verified > 0 && (
          <Tag icon={ShieldCheck} tone="ok" className="ring-1 ring-ok/25 ring-inset">
            {verified === 1 ? t(lang, "guardCheckedOne") : t(lang, "guardChecked", { n: verified })}
          </Tag>
        )}
        {rejected.length > 0 && (
          <Tag icon={ShieldAlert} tone="warn" className="ring-1 ring-warn/30 ring-inset">
            {t(lang, "guardCaught", { list: rejected.join(", ") })}
          </Tag>
        )}
      </div>
      {doubleChecked && (
        <details className="text-xs text-muted">
          <summary className="inline-flex min-h-6 cursor-pointer items-center gap-1 rounded font-medium hover:text-ink hover:underline">
            {t(lang, "guardFallback")}
          </summary>
          <p className="mt-1 max-w-sm leading-relaxed">{t(lang, "guardFallbackHelp")}</p>
        </details>
      )}
    </div>
  );
}

function Bubble({ message, lang, guard }: { message: ChatMessage; lang: Lang; guard?: GuardReport }) {
  const mine = message.role === "user";
  if (mine) {
    return (
      <div className="flex max-w-[85%] animate-rise flex-col items-end gap-1 self-end sm:max-w-[75%]">
        <span className="sr-only">{t(lang, "you")}:</span>
        <p className="rounded-2xl rounded-br-md bg-brand px-4 py-3 text-base leading-relaxed whitespace-pre-wrap text-white">
          {message.content}
        </p>
      </div>
    );
  }
  return (
    <div className="flex max-w-[94%] animate-rise items-start gap-2.5 self-start sm:max-w-[80%]">
      <Avatar className="mt-6" />
      <div className="flex min-w-0 flex-col gap-1.5">
        <span className="text-xs font-semibold text-muted">{t(lang, "assistant")}</span>
        <p className="rounded-2xl rounded-bl-md bg-sand px-4 py-3 text-base leading-relaxed whitespace-pre-wrap text-ink">
          {message.content}
        </p>
        {guard && <GuardNote guard={guard} lang={lang} />}
      </div>
    </div>
  );
}
