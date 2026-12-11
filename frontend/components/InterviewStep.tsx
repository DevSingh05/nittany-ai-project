"use client";

import { ArrowRight, CircleCheck, RefreshCw, Send, ShieldAlert, ShieldCheck, Sparkles } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { t } from "@/lib/i18n";
import type { ChatMessage, Facts, GuardReport, Lang } from "@/lib/types";
import { FactsPanel } from "./FactsPanel";
import { Button, PageHeader, Tag } from "./ui";

export function InterviewStep({
  lang,
  facts,
  messages,
  guards,
  pending,
  error,
  done,
  onSend,
  onRetry,
  onFinish,
}: {
  lang: Lang;
  facts: Facts;
  messages: ChatMessage[];
  guards: Record<number, GuardReport>;
  pending: boolean;
  error: string | null;
  done: boolean;
  onSend: (text: string) => void;
  onRetry: () => void;
  onFinish: () => void;
}) {
  const [draft, setDraft] = useState("");
  const logRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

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
    inputRef.current?.focus();
  }

  function sendQuick(text: string) {
    onSend(text);
    inputRef.current?.focus();
  }

  const canQuickReply = !pending && !done && !error && messages.at(-1)?.role === "assistant";

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title={t(lang, "interviewTitle")} intro={t(lang, "interviewIntro")} />

      <div className="grid gap-5 lg:grid-cols-[1fr_20rem] lg:items-start">
        <div className="flex flex-col overflow-hidden rounded-3xl border border-line bg-surface shadow-[var(--shadow-card)]">
          <div className="flex items-center justify-between gap-3 border-b border-line bg-surface-2 px-4 py-3 sm:px-5">
            <div className="flex items-center gap-2.5">
              <Avatar />
              <div className="flex flex-col">
                <span className="text-sm font-semibold text-ink">{t(lang, "assistant")}</span>
                <span className="text-xs text-muted">{t(lang, "chatLog")}</span>
              </div>
            </div>
            {done && (
              <Tag icon={CircleCheck} tone="ok">
                {t(lang, "interviewDone")}
              </Tag>
            )}
          </div>

          <div
            ref={logRef}
            role="log"
            aria-live="polite"
            aria-label={t(lang, "chatLog")}
            className="flex max-h-[60vh] min-h-88 flex-col gap-4 overflow-y-auto p-4 sm:p-5"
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
                <p>{t(lang, "interviewError")}</p>
                <Button variant="secondary" size="sm" onClick={onRetry}>
                  <RefreshCw aria-hidden className="size-4" />
                  {t(lang, "tryAgain")}
                </Button>
              </div>
            )}
          </div>

          {canQuickReply && (
            <div className="flex flex-wrap gap-2 border-t border-line bg-surface-2/60 px-4 py-3 sm:px-5">
              {(["quickYes", "quickNo", "quickNotSure"] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => sendQuick(t(lang, k))}
                  className="min-h-10 rounded-full border border-brand/60 bg-surface px-4 text-sm font-semibold text-brand shadow-xs transition-all hover:border-brand hover:bg-brand-tint active:translate-y-px"
                >
                  {t(lang, k)}
                </button>
              ))}
            </div>
          )}

          <form onSubmit={submit} className="flex gap-2 border-t border-line bg-surface p-4 sm:p-5">
            <label htmlFor="chat-input" className="sr-only">
              {t(lang, "typeAnswer")}
            </label>
            <input
              ref={inputRef}
              id="chat-input"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder={t(lang, "typeAnswer")}
              autoComplete="off"
              className="min-h-12 min-w-0 flex-1 rounded-xl border-2 border-line-strong bg-surface px-4 text-base text-ink placeholder:text-stone-500 focus:border-brand"
            />
            <Button type="submit" disabled={!draft.trim() || pending} aria-label={t(lang, "send")} className="px-4">
              <Send aria-hidden className="size-5" />
              <span className="hidden sm:inline">{t(lang, "send")}</span>
            </Button>
          </form>
        </div>

        <aside className="flex flex-col gap-4">
          <FactsPanel facts={facts} lang={lang} />
        </aside>
      </div>

      <div
        className={`flex flex-col-reverse gap-3 rounded-2xl border p-4 sm:flex-row sm:items-center sm:justify-end sm:p-5 ${
          done ? "border-emerald-300 bg-ok-soft/60" : "border-line bg-surface-2"
        }`}
      >
        {done ? (
          <>
            <p className="flex items-center justify-center gap-2 font-semibold text-ok sm:mr-auto sm:justify-start">
              <CircleCheck aria-hidden className="size-5 shrink-0" />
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

function GuardNote({ guard, lang }: { guard: GuardReport; lang: Lang }) {
  const verified = guard.verified ?? guard.checked ?? 0;
  const rejected = guard.rejected ?? [];
  const doubleChecked = guard.fallback_used || guard.repaired;
  if (verified === 0 && rejected.length === 0 && !doubleChecked) return null;
  return (
    <div className="flex flex-col items-start gap-1.5 pl-1">
      <div className="flex flex-wrap gap-1.5">
        {verified > 0 && (
          <Tag icon={ShieldCheck} tone="ok">
            {verified === 1 ? t(lang, "guardCheckedOne") : t(lang, "guardChecked", { n: verified })}
          </Tag>
        )}
        {rejected.length > 0 && (
          <Tag icon={ShieldAlert} tone="warn">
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
      <div className="flex max-w-[85%] animate-rise flex-col items-end gap-1 self-end">
        <span className="sr-only">{t(lang, "you")}:</span>
        <p className="rounded-2xl rounded-br-md bg-brand px-4 py-3 text-base leading-relaxed whitespace-pre-wrap text-white">
          {message.content}
        </p>
      </div>
    );
  }
  return (
    <div className="flex max-w-[92%] animate-rise items-start gap-2.5 self-start sm:max-w-[85%]">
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
