"use client";

import { Calculator, CalendarPlus, ChevronDown, CircleCheck, Lock, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useId, useState } from "react";
import { formatDate } from "@/lib/i18n";
import { saveBlob } from "@/lib/ring1-api";
import { r1 } from "@/lib/ring1-copy";
import { buildEvents, makeIcsBlob } from "@/lib/ring1-ics";
import type { Facts, Lang } from "@/lib/types";
import { Button } from "@/components/shared/ui";

/**
 * Collapsed by default with a one line summary. Holds the single calendar button (response deadline
 * and renewal reminders in one file), the link to the monthly roll-up and why 6 month renewals matter.
 */
export function OverTime({ lang, facts }: { lang: Lang; facts: Facts }) {
  const [open, setOpen] = useState(false);
  const [state, setState] = useState<"idle" | "done" | "error">("idle");
  const panelId = useId();
  const events = buildEvents({ facts, lang });

  function download() {
    // Made in the browser from the same logic as the server, so no facts are sent anywhere.
    const blob = makeIcsBlob({ facts, lang });
    if (!blob) {
      setState("error");
      return;
    }
    saveBlob(blob, "coveragekeeper-dates.ics");
    setState("done");
  }

  return (
    <section
      aria-labelledby="over-time-heading"
      className="rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)]"
    >
      <h2 id="over-time-heading" className="font-display text-xl font-semibold text-ink">
        <button
          type="button"
          aria-expanded={open}
          aria-controls={panelId}
          onClick={() => setOpen((v) => !v)}
          className="flex w-full items-start justify-between gap-3 rounded-xl text-left"
        >
          <span className="flex flex-col gap-1">
            <span>{r1(lang, "otTitle")}</span>
            <span className="text-base font-normal text-muted">{r1(lang, "otSummary")}</span>
          </span>
          <ChevronDown aria-hidden className={`mt-1 size-5 shrink-0 transition-transform ${open ? "rotate-180" : ""}`} />
        </button>
      </h2>

      <div id={panelId} hidden={!open} className="mt-4 flex flex-col gap-4">
        <p className="rounded-xl bg-sand p-3 text-ink">{r1(lang, "otWhy")}</p>

        <div className="flex flex-col gap-2">
          <p className="text-ink">{r1(lang, "otCalendarHelp")}</p>
          {events.length > 0 ? (
            <ul className="flex flex-col gap-1 text-sm text-ink">
              {events.map((e) => (
                <li key={e.kind} className="flex flex-wrap gap-x-2">
                  <span className="font-semibold">{formatDate(e.day, lang)}</span>
                  <span>{e.summary}</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="rounded-xl bg-sand p-3 text-sm text-ink">{r1(lang, "remNone")}</p>
          )}
          <Button onClick={download} disabled={events.length === 0} className="w-full sm:w-auto sm:self-start">
            <CalendarPlus aria-hidden className="size-5" />
            {r1(lang, "otCalendar")}
          </Button>
          <div aria-live="polite">
            {state === "done" && (
              <p className="flex items-center gap-2 rounded-xl bg-ok-soft p-3 font-medium text-ok">
                <CircleCheck aria-hidden className="size-5 shrink-0" />
                {r1(lang, "remDone")}
              </p>
            )}
            {state === "error" && (
              <p role="alert" className="flex items-center gap-2 rounded-xl bg-danger-soft p-3 font-medium text-danger">
                <TriangleAlert aria-hidden className="size-5 shrink-0" />
                {r1(lang, "remError")}
              </p>
            )}
          </div>
        </div>

        <div className="flex flex-col gap-2">
          <p className="text-ink">{r1(lang, "rollupLinkBody")}</p>
          <Link
            href={`/rollup?lang=${lang}`}
            className="inline-flex min-h-12 items-center justify-center gap-2 self-start rounded-xl border-2 border-brand/80 bg-surface px-5 py-3 text-base font-semibold text-brand hover:border-brand hover:bg-brand-tint"
          >
            <Calculator aria-hidden className="size-5" />
            {r1(lang, "rollupLinkCta")}
          </Link>
        </div>

        <p className="flex items-start gap-2 text-sm text-muted">
          <Lock aria-hidden className="mt-0.5 size-4 shrink-0" />
          {r1(lang, "otStored")}
        </p>
      </div>
    </section>
  );
}
