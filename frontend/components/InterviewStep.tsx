"use client";

import { ArrowRight, MessageCircle, RefreshCw, Send } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { t } from "@/lib/i18n";
import type { ChatMessage, Facts, Lang } from "@/lib/types";
import { FactsPanel } from "./FactsPanel";
import { Button, Spinner } from "./ui";

export function InterviewStep({
  lang,
  facts,
  messages,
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
  pending: boolean;
  error: string | null;
  done: boolean;
  onSend: (text: string) => void;
  onRetry: () => void;
  onFinish: () => void;
}) {
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages.length, pending]);

  function submit(e: FormEvent) {
    e.preventDefault();
    const text = draft.trim();
    if (!text || pending) return;
    onSend(text);
    setDraft("");
  }

  const canQuickReply = !pending && !done && !error && messages.at(-1)?.role === "assistant";

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 id="step-heading" tabIndex={-1} className="text-3xl font-bold text-ink">
          {t(lang, "interviewTitle")}
        </h1>
        <p className="mt-2 text-lg text-muted">{t(lang, "interviewIntro")}</p>
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_19rem] lg:items-start">
        <div className="flex flex-col overflow-hidden rounded-2xl border border-line bg-white">
          <div
            role="log"
            aria-live="polite"
            aria-label={t(lang, "chatLog")}
            className="flex max-h-[55vh] min-h-72 flex-col gap-3 overflow-y-auto p-4"
          >
            {messages.map((m, i) => (
              <Bubble key={i} message={m} lang={lang} />
            ))}
            {pending && (
              <div role="status" className="flex items-center gap-2 self-start rounded-2xl bg-stone-100 px-4 py-3 text-muted">
                <Spinner className="size-4" />
                {t(lang, "thinking")}
              </div>
            )}
            {error && (
              <div role="alert" className="flex flex-col items-start gap-2 rounded-xl bg-rose-50 p-3 text-rose-900">
                <p>{t(lang, "interviewError")}</p>
                <Button variant="secondary" onClick={onRetry} className="min-h-10 py-2 text-sm">
                  <RefreshCw aria-hidden className="size-4" />
                  {t(lang, "tryAgain")}
                </Button>
              </div>
            )}
            <div ref={endRef} />
          </div>

          {canQuickReply && (
            <div className="flex flex-wrap gap-2 border-t border-line px-4 pt-3">
              {(["quickYes", "quickNo", "quickNotSure"] as const).map((k) => (
                <button
                  key={k}
                  type="button"
                  onClick={() => onSend(t(lang, k))}
                  className="min-h-10 rounded-full border border-brand px-4 text-sm font-semibold text-brand hover:bg-brand-soft"
                >
                  {t(lang, k)}
                </button>
              ))}
            </div>
          )}

          <form onSubmit={submit} className="flex gap-2 p-4">
            <label htmlFor="chat-input" className="sr-only">
              {t(lang, "typeAnswer")}
            </label>
            <input
              id="chat-input"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder={t(lang, "typeAnswer")}
              autoComplete="off"
              className="min-h-12 min-w-0 flex-1 rounded-xl border-2 border-line bg-white px-4 text-base text-ink placeholder:text-stone-500 focus:border-brand"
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

      <div className="flex flex-col-reverse gap-3 border-t border-line pt-5 sm:flex-row sm:items-center sm:justify-end">
        {done ? (
          <>
            <p className="text-center font-medium text-emerald-800 sm:mr-auto sm:text-left">{t(lang, "interviewDone")}</p>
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

function Bubble({ message, lang }: { message: ChatMessage; lang: Lang }) {
  const mine = message.role === "user";
  return (
    <div className={`flex max-w-[85%] flex-col gap-1 ${mine ? "self-end items-end" : "self-start items-start"}`}>
      <span className="flex items-center gap-1 text-xs font-semibold text-muted">
        {!mine && <MessageCircle aria-hidden className="size-3.5" />}
        {mine ? t(lang, "you") : t(lang, "assistant")}
      </span>
      <p
        className={`rounded-2xl px-4 py-3 text-base leading-relaxed whitespace-pre-wrap ${
          mine ? "rounded-br-md bg-brand text-white" : "rounded-bl-md bg-stone-100 text-ink"
        }`}
      >
        {message.content}
      </p>
    </div>
  );
}
