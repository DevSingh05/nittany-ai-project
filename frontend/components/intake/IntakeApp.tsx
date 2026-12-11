"use client";

import { ArrowRight, Eraser, Lock, ShieldCheck, Timer } from "lucide-react";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import {
  IDLE_SECONDS,
  RESULT_IDLE_SECONDS,
  WARN_SECONDS,
  formatClock,
  it,
  parseIntakeParams,
  type IntakeParams,
} from "@/lib/intake";
import type { Lang } from "@/lib/types";
import { CoverageApp, type Step } from "@/components/CoverageApp";
import { Button, PageHeader } from "@/components/shared/ui";

const noopSubscribe = () => () => {};
const readSearch = () => window.location.search;
const readHash = () => window.location.hash;

/**
 * Clear everything in this tab. A full reload drops every piece of in-memory state, object URL and
 * cached response, and the link's own query string brings the start screen back. The "#cleared"
 * mark only tells the next person the screen was reset. Nothing is written to storage.
 */
function clearScreen() {
  window.location.hash = "cleared";
  window.location.reload();
}

export function IntakeApp() {
  const search = useSyncExternalStore(noopSubscribe, readSearch, () => "");
  const hash = useSyncExternalStore(noopSubscribe, readHash, () => "");
  const params = parseIntakeParams(search);
  const [langPick, setLangPick] = useState<Lang | null>(null);
  const [started, setStarted] = useState(false);
  const [step, setStep] = useState<Step>("upload");
  const lang = langPick ?? params.lang;

  const start = useCallback(() => {
    // Drop the "cleared" mark so it does not linger.
    window.history.replaceState(null, "", window.location.pathname + window.location.search);
    setStarted(true);
  }, []);

  if (!started) {
    return (
      <StartScreen
        params={params}
        lang={lang}
        onLang={setLangPick}
        onStart={start}
        justCleared={hash === "#cleared"}
      />
    );
  }

  return (
    <>
      <CoverageApp initialLang={lang} initialStep="upload" onStepChange={setStep} />
      <div aria-hidden className="h-28 print:hidden" />
      <KioskBar lang={lang} limit={step === "results" ? RESULT_IDLE_SECONDS : IDLE_SECONDS} resultsShowing={step === "results"} />
    </>
  );
}

function StartScreen({
  params,
  lang,
  onLang,
  onStart,
  justCleared,
}: {
  params: IntakeParams;
  lang: Lang;
  onLang: (l: Lang) => void;
  onStart: () => void;
  justCleared: boolean;
}) {
  const who = params.site || it(lang, "staffFallback");
  return (
    <main id="main" className="mx-auto flex min-h-screen w-full max-w-2xl flex-col gap-8 px-4 py-8 sm:px-6 sm:py-14">
      <div className="flex items-center justify-between gap-3">
        <p className="flex items-center gap-2.5 font-semibold text-ink">
          <span className="flex size-9 items-center justify-center rounded-[10px] bg-brand text-white shadow-sm">
            <ShieldCheck aria-hidden className="size-5" />
          </span>
          <span className="font-display text-lg tracking-tight">CoverageKeeper</span>
        </p>
        <div role="group" aria-label={it(lang, "langLabel")} className="flex items-center gap-0.5 rounded-xl border border-line bg-surface p-1">
          {(["en", "es"] as const).map((l) => (
            <button
              key={l}
              type="button"
              lang={l}
              aria-pressed={lang === l}
              onClick={() => onLang(l)}
              className={`min-h-11 min-w-11 rounded-lg px-3 text-sm font-semibold transition-colors ${
                lang === l ? "bg-ink text-white" : "text-ink hover:bg-sand"
              }`}
            >
              {l === "en" ? "English" : "Español"}
            </button>
          ))}
        </div>
      </div>

      {justCleared && (
        <p role="status" className="rounded-xl bg-brand-soft p-3 text-sm font-medium text-brand-dark">
          {it(lang, "kioskCleared")}
        </p>
      )}

      <PageHeader
        eyebrow={params.site ? it(lang, "eyebrowAt", { site: params.site }) : it(lang, "eyebrowDefault")}
        title={it(lang, "title")}
        intro={it(lang, params.track === "student" ? "introStudent" : "introGeneral")}
      />

      <section aria-labelledby="privacy-heading" className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)]">
        <h2 id="privacy-heading" className="flex items-center gap-2 font-semibold text-ink">
          <Lock aria-hidden className="size-5 text-brand" />
          {it(lang, "privacyTitle")}
        </h2>
        <ul className="flex list-disc flex-col gap-1.5 pl-5 leading-relaxed text-ink marker:text-brand">
          <li>{it(lang, "privacy1", { who })}</li>
          <li>{it(lang, "privacy2")}</li>
          <li>{it(lang, "privacy3")}</li>
          <li>{it(lang, "privacy4")}</li>
        </ul>
      </section>

      <div>
        <Button onClick={onStart} className="w-full sm:w-auto">
          {it(lang, "start")}
          <ArrowRight aria-hidden className="size-4" />
        </Button>
      </div>

      <p className="mt-auto flex items-start gap-2 text-sm text-muted">
        <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand" />
        {it(lang, "notGov")}
      </p>
    </main>
  );
}

const ACTIVITY = ["pointerdown", "keydown", "touchstart", "wheel", "input", "change"] as const;

/**
 * Visible countdown to the kiosk reset. Any touch, key or pointer press restarts it. Nothing is
 * counted or recorded: it only watches the clock in this tab and reloads the page at zero.
 */
function KioskBar({ lang, limit, resultsShowing }: { lang: Lang; limit: number; resultsShowing: boolean }) {
  const [left, setLeft] = useState(limit);
  const lastActive = useRef(0);

  useEffect(() => {
    lastActive.current = Date.now();
    const bump = () => {
      lastActive.current = Date.now();
    };
    for (const e of ACTIVITY) window.addEventListener(e, bump, { passive: true });
    const id = window.setInterval(() => {
      const remaining = limit - (Date.now() - lastActive.current) / 1000;
      if (remaining <= 0) clearScreen();
      else setLeft(remaining);
    }, 250);
    return () => {
      window.clearInterval(id);
      for (const e of ACTIVITY) window.removeEventListener(e, bump);
    };
  }, [limit]);

  const warn = left <= WARN_SECONDS;
  const time = formatClock(Math.min(left, limit));
  const message = warn ? it(lang, "kioskWarn", { time }) : it(lang, resultsShowing ? "kioskResult" : "kioskIdle", { time });

  return (
    <div
      className={`fixed inset-x-0 bottom-0 z-50 border-t-2 px-4 py-3 print:hidden ${
        warn ? "border-amber-400 bg-warn-soft text-warn" : "border-line-strong bg-surface text-ink"
      } shadow-[0_-4px_16px_rgb(0_0_0/0.08)]`}
    >
      <div className="mx-auto flex max-w-5xl flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <p className="flex items-center gap-2 font-semibold" role="timer" aria-label={it(lang, "kioskTimerLabel")}>
          <Timer aria-hidden className="size-5 shrink-0" />
          <span>{message}</span>
        </p>
        <div className="flex flex-wrap gap-2">
          {warn && (
            <Button size="sm" variant="primary" onClick={() => {
                lastActive.current = Date.now();
              }}>
              {it(lang, "kioskStillHere")}
            </Button>
          )}
          <Button size="sm" variant="quiet" onClick={clearScreen}>
            <Eraser aria-hidden className="size-4" />
            {it(lang, "kioskClearNow")}
          </Button>
        </div>
      </div>
      {warn && (
        <p role="status" className="sr-only">
          {it(lang, "kioskWarn", { time: formatClock(WARN_SECONDS) })}
        </p>
      )}
    </div>
  );
}
