"use client";

import { Printer, ShieldCheck } from "lucide-react";
import { useState, useSyncExternalStore } from "react";
import {
  SITE_MAX,
  buildIntakeUrl,
  cleanOrigin,
  cleanSiteName,
  it,
  type IntakeTrack,
} from "@/lib/intake";
import { QR_MAX_BYTES } from "@/lib/qr";
import type { Lang } from "@/lib/types";
import { QrCode } from "./QrCode";
import { Button, PageHeader } from "@/components/shared/ui";

const noopSubscribe = () => () => {};

const inputClass =
  "min-h-11 w-full rounded-xl border-2 border-line-strong bg-surface px-3 py-2 text-base text-ink focus:border-brand";

/**
 * Printable one-page QR poster. The code is drawn in the browser from the form below. Nothing is
 * sent, saved or counted, and the poster has no tracking parameters.
 */
export function IntakePoster() {
  const here = useSyncExternalStore(noopSubscribe, () => window.location.origin, () => "");
  const [site, setSite] = useState("");
  const [lang, setLang] = useState<Lang>("en");
  const [track, setTrack] = useState<IntakeTrack>("general");
  const [originEdit, setOriginEdit] = useState<string | null>(null);

  const ui: Lang = lang;
  const origin = cleanOrigin(originEdit ?? here);
  const cleanSite = cleanSiteName(site);
  const url = origin ? buildIntakeUrl(origin, { site: cleanSite, lang, track }) : "";
  const tooLong = new TextEncoder().encode(url).length > QR_MAX_BYTES;
  const other: Lang = lang === "en" ? "es" : "en";

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-8 px-4 py-8 sm:px-6 print:max-w-none print:gap-0 print:p-0">
      {/* One US Letter page, no browser margins. */}
      <style>{"@page { size: letter portrait; margin: 0.4in }"}</style>

      <section aria-labelledby="step-heading" className="flex flex-col gap-5 print:hidden">
        <PageHeader eyebrow="CoverageKeeper" title={it(ui, "posterSetup")} intro={it(ui, "posterSetupIntro")} />
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="flex flex-col gap-1 font-semibold text-ink sm:col-span-2">
            {it(ui, "fieldSite")}
            <input
              value={site}
              maxLength={SITE_MAX * 2}
              onChange={(e) => setSite(e.target.value)}
              className={inputClass}
              aria-describedby="site-help"
              autoComplete="off"
            />
            <span id="site-help" className="text-sm font-normal text-muted">
              {it(ui, "fieldSiteHelp", { max: SITE_MAX })}
            </span>
          </label>
          <label className="flex flex-col gap-1 font-semibold text-ink">
            {it(ui, "fieldLang")}
            <select value={lang} onChange={(e) => setLang(e.target.value === "es" ? "es" : "en")} className={inputClass}>
              <option value="en">English</option>
              <option value="es">Español</option>
            </select>
          </label>
          <label className="flex flex-col gap-1 font-semibold text-ink">
            {it(ui, "fieldTrack")}
            <select value={track} onChange={(e) => setTrack(e.target.value === "student" ? "student" : "general")} className={inputClass}>
              <option value="general">{it(ui, "trackGeneral")}</option>
              <option value="student">{it(ui, "trackStudent")}</option>
            </select>
          </label>
          <label className="flex flex-col gap-1 font-semibold text-ink sm:col-span-2">
            {it(ui, "fieldOrigin")}
            <input
              type="url"
              value={originEdit ?? here}
              onChange={(e) => setOriginEdit(e.target.value)}
              className={inputClass}
              aria-describedby="origin-help"
              autoComplete="off"
            />
            <span id="origin-help" className="text-sm font-normal text-muted">
              {it(ui, "fieldOriginHelp")}
            </span>
          </label>
        </div>
        {!origin && (
          <p role="alert" className="rounded-xl border border-rose-200 bg-danger-soft p-3 text-danger">
            {it(ui, "posterBadOrigin")}
          </p>
        )}
        {origin && tooLong && (
          <p role="alert" className="rounded-xl border border-rose-200 bg-danger-soft p-3 text-danger">
            {it(ui, "posterTooLong")}
          </p>
        )}
        <div>
          <Button onClick={() => window.print()} disabled={!origin || tooLong}>
            <Printer aria-hidden className="size-5" />
            {it(ui, "print")}
          </Button>
        </div>
      </section>

      {origin && !tooLong && (
        <article
          aria-label={it(lang, "posterTitle")}
          className="mx-auto flex w-full max-w-[8.5in] flex-col items-center gap-6 rounded-3xl border-2 border-ink bg-white p-8 text-center text-black print:min-h-[9.4in] print:max-w-none print:justify-between print:rounded-none print:border-0 print:p-6"
        >
          <header className="flex flex-col items-center gap-3">
            <p className="flex items-center gap-2 text-xl font-bold">
              <ShieldCheck aria-hidden className="size-7" />
              CoverageKeeper
            </p>
            {cleanSite && <p className="text-2xl font-semibold">{it(lang, "posterAt", { site: cleanSite })}</p>}
            <h2 className="font-display text-4xl leading-tight font-bold sm:text-5xl">{it(lang, "posterTitle")}</h2>
            <p lang={other} className="text-xl font-medium text-neutral-700">
              {it(other, "posterTitle")}
            </p>
          </header>

          <div className="flex flex-col items-center gap-3">
            <QrCode text={url} label={it(lang, "posterAlt")} className="size-72 sm:size-96 print:size-[4.1in]" />
            <p className="text-2xl font-bold">{it(lang, "posterScan")}</p>
            <p lang={other} className="text-lg text-neutral-700">
              {it(other, "posterScan")}
            </p>
          </div>

          <footer className="flex flex-col items-center gap-2">
            <p className="text-xl font-semibold">{it(lang, "posterPrivacy")}</p>
            <p lang={other} className="text-base text-neutral-700">
              {it(other, "posterPrivacy")}
            </p>
            <p className="text-base">{it(lang, "posterNoPhone")}</p>
            <p className="max-w-full text-sm break-all text-neutral-700">
              <span className="font-semibold">{it(lang, "linkLabel")}:</span> {url}
            </p>
          </footer>
        </article>
      )}
    </div>
  );
}
