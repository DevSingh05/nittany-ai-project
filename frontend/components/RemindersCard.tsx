"use client";

import { Calculator, CalendarPlus, CircleCheck, Lock, TriangleAlert } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { formatDate } from "@/lib/i18n";
import { saveBlob } from "@/lib/ring1-api";
import { r1 } from "@/lib/ring1-copy";
import { buildEvents, makeIcsBlob } from "@/lib/ring1-ics";
import type { Facts, Lang } from "@/lib/types";
import { Button } from "./ui";

/** Calendar file for the person's dates, plus a link to the hours and income calculator. */
export function RemindersCard({ lang, facts }: { lang: Lang; facts: Facts }) {
  const [state, setState] = useState<"idle" | "done" | "error">("idle");
  const events = buildEvents({ facts, lang });

  function download() {
    // Made in the browser from the same logic as the server, so it works offline and no facts are sent.
    const blob = makeIcsBlob({ facts, lang });
    if (!blob) {
      setState("error");
      return;
    }
    saveBlob(blob, "coveragekeeper-reminders.ics");
    setState("done");
  }

  return (
    <div className="grid gap-4 md:grid-cols-2">
      <section
        aria-labelledby="reminders-heading"
        className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)]"
      >
        <h2 id="reminders-heading" className="flex items-center gap-3 font-display text-xl font-semibold text-ink">
          <span className="flex size-10 items-center justify-center rounded-2xl bg-brand-soft">
            <CalendarPlus aria-hidden className="size-5 text-brand" />
          </span>
          {r1(lang, "remTitle")}
        </h2>
        <p className="text-ink">{r1(lang, "remIntro")}</p>
        {events.length > 0 ? (
          <div>
            <h3 className="mb-1 text-sm font-semibold text-ink">{r1(lang, "remDates")}</h3>
            <ul className="flex flex-col gap-1 text-sm text-ink">
              {events.map((e) => (
                <li key={e.kind} className="flex flex-wrap gap-x-2">
                  <span className="font-semibold">{formatDate(e.day, lang)}</span>
                  <span>{e.summary}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <p className="rounded-xl bg-sand p-3 text-sm text-ink">{r1(lang, "remNone")}</p>
        )}
        <Button onClick={download} disabled={events.length === 0} className="w-full sm:w-auto sm:self-start">
          <CalendarPlus aria-hidden className="size-5" />
          {r1(lang, "remTitle")}
        </Button>
        <p className="flex items-start gap-2 text-sm text-muted">
          <Lock aria-hidden className="mt-0.5 size-4 shrink-0" />
          {r1(lang, "remPrivacy")}
        </p>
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
      </section>

      <section
        aria-labelledby="rollup-link-heading"
        className="flex flex-col gap-3 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)]"
      >
        <h2 id="rollup-link-heading" className="flex items-center gap-3 font-display text-xl font-semibold text-ink">
          <span className="flex size-10 items-center justify-center rounded-2xl bg-brand-soft">
            <Calculator aria-hidden className="size-5 text-brand" />
          </span>
          {r1(lang, "rollupLinkTitle")}
        </h2>
        <p className="text-ink">{r1(lang, "rollupLinkBody")}</p>
        <Link
          href={`/rollup?lang=${lang}`}
          className="inline-flex min-h-12 items-center justify-center gap-2 self-start rounded-xl border-2 border-brand/80 bg-surface px-5 py-3 text-base font-semibold text-brand hover:border-brand hover:bg-brand-tint"
        >
          <Calculator aria-hidden className="size-5" />
          {r1(lang, "rollupLinkCta")}
        </Link>
      </section>
    </div>
  );
}
