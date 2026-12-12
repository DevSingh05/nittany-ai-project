"use client";

import {
  ArrowRight,
  Baby,
  BookOpen,
  Briefcase,
  Camera,
  ClipboardCheck,
  ExternalLink,
  FileText,
  GraduationCap,
  HeartHandshake,
  HelpCircle,
  Leaf,
  MessageCircle,
  ShieldCheck,
  Stethoscope,
  type LucideIcon,
} from "lucide-react";
import { ENFORCEMENT_DATE, FIGURES } from "@/lib/figures";
import { formatDate, statusLabels, t, type MessageKey } from "@/lib/i18n";
import type { Lang } from "@/lib/types";
import { InsightsCard } from "@/components/landing/InsightsPanel";
import { CalendarDoodle, LetterDoodle } from "@/components/shared/Doodles";
import { Button, ErrorNotice, Spinner, daysBetween, useToday } from "@/components/shared/ui";

export const DEMO_PERSONAS: {
  id: string;
  name: string;
  blurb: MessageKey;
  icon: LucideIcon;
  docs: number;
}[] = [
  { id: "jordan", name: "Jordan", blurb: "personaJordan", icon: BookOpen, docs: 2 },
  { id: "maria", name: "Maria", blurb: "personaMaria", icon: Briefcase, docs: 2 },
  { id: "james", name: "James", blurb: "personaJames", icon: HeartHandshake, docs: 2 },
  { id: "priya", name: "Priya", blurb: "personaPriya", icon: GraduationCap, docs: 3 },
  { id: "keisha", name: "Keisha", blurb: "personaKeisha", icon: Baby, docs: 0 },
  { id: "marcus", name: "Marcus", blurb: "personaMarcus", icon: Stethoscope, docs: 0 },
  { id: "luis", name: "Luis", blurb: "personaLuis", icon: Leaf, docs: 0 },
  { id: "sam", name: "Sam", blurb: "personaSam", icon: HelpCircle, docs: 0 },
];

export function Landing({
  lang,
  onStart,
  onPersona,
  loadingPersona,
  personaError,
  onRetryPersona,
}: {
  lang: Lang;
  onStart: () => void;
  onPersona: (id: string) => void;
  loadingPersona: string | null;
  personaError: string | null;
  onRetryPersona: () => void;
}) {
  const today = useToday();
  const daysLeft = today ? daysBetween(today, ENFORCEMENT_DATE) : null;

  const how: { icon: LucideIcon; title: MessageKey; body: MessageKey }[] = [
    { icon: Camera, title: "how1Title", body: "how1Body" },
    { icon: MessageCircle, title: "how2Title", body: "how2Body" },
    { icon: ClipboardCheck, title: "how3Title", body: "how3Body" },
  ];

  return (
    <div className="flex flex-col gap-16 sm:gap-20">
      <section
        aria-labelledby="step-heading"
        className="grid items-center gap-10 pt-2 sm:pt-6 lg:grid-cols-[1.1fr_1fr] lg:gap-14"
      >
        <div className="flex animate-rise flex-col gap-6">
          <p className="text-sm font-medium tracking-wide text-muted uppercase">{t(lang, "heroEyebrow")}</p>
          <h1
            id="step-heading"
            tabIndex={-1}
            className="font-display text-5xl leading-[1.05] font-normal tracking-tight text-ink sm:text-6xl"
          >
            {t(lang, "heroTitle")}
          </h1>
          <p className="max-w-xl text-lg leading-relaxed text-muted sm:text-xl">{t(lang, "heroValue")}</p>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <Button onClick={onStart} className="text-lg sm:px-7">
              {t(lang, "startCta")}
              <ArrowRight aria-hidden className="size-5" />
            </Button>
            <a
              href="#demo"
              className="inline-flex min-h-12 items-center justify-center rounded-lg px-3 font-medium text-brand underline-offset-4 hover:underline"
            >
              {t(lang, "tryDemoCta")}
            </a>
          </div>
          <p className="flex items-start gap-2 text-sm text-muted">
            <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand" />
            {t(lang, "privacyNote")}
          </p>
        </div>
        <HeroPreview lang={lang} />
      </section>

      <section
        aria-labelledby="changing-heading"
        className="grid gap-6 border-y border-line py-8 sm:grid-cols-[auto_1fr_auto] sm:items-center sm:gap-8"
      >
        <CalendarDoodle className="hidden size-20 text-brand sm:block" />
        <div className="flex flex-col gap-2">
          <h2 id="changing-heading" className="font-display text-2xl text-ink sm:text-3xl">
            {t(lang, "whatsChangingTitle")}
          </h2>
          <p className="max-w-2xl leading-relaxed text-ink">{t(lang, "whatsChanging1")}</p>
          <p className="max-w-2xl leading-relaxed text-ink">{t(lang, "whatsChanging2")}</p>
        </div>
        <div className="flex flex-col items-start gap-0.5 sm:items-center sm:text-center">
          <span className="font-display text-5xl text-brand-dark tabular-nums" aria-hidden={daysLeft == null}>
            {daysLeft ?? ""}
          </span>
          <span className="max-w-36 text-sm text-muted">{t(lang, "enforcementIn")}</span>
          <span className="sr-only">{formatDate(ENFORCEMENT_DATE, lang)}</span>
        </div>
      </section>

      <section aria-labelledby="figures-heading" className="flex flex-col gap-5">
        <h2 id="figures-heading" className="font-display text-2xl text-ink sm:text-3xl">
          {t(lang, "figuresTitle")}
        </h2>
        <ul className="grid gap-6 sm:grid-cols-3">
          {FIGURES.map((f) => (
            <li key={f.id} className="flex flex-col gap-2 border-t border-line-strong pt-4">
              <p className="font-display text-3xl text-ink">{f.value[lang]}</p>
              <p className="leading-snug text-ink">{f.label[lang]}</p>
              <a
                href={f.source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex min-h-8 items-center gap-1 self-start text-sm font-medium text-brand underline underline-offset-4"
              >
                {t(lang, "figureSource", { s: f.source.title })}
                <ExternalLink aria-hidden className="size-3.5" />
                <span className="sr-only">{t(lang, "opensNewTab")}</span>
              </a>
            </li>
          ))}
        </ul>
        <InsightsCard lang={lang} />
      </section>

      <section id="how" aria-labelledby="how-heading" className="flex scroll-mt-24 flex-col gap-5">
        <h2 id="how-heading" className="font-display text-2xl text-ink sm:text-3xl">
          {t(lang, "howTitle")}
        </h2>
        <ol className="grid gap-6 sm:grid-cols-3">
          {how.map((h, i) => (
            <li key={h.title} className="flex gap-4 border-t border-line-strong pt-4 sm:flex-col">
              <h.icon aria-hidden className="size-6 shrink-0 text-brand" strokeWidth={1.5} />
              <div className="flex flex-col gap-1">
                <p className="text-lg font-semibold text-ink">
                  <span className="sr-only">{i + 1}. </span>
                  {t(lang, h.title)}
                </p>
                <p className="leading-relaxed text-muted">{t(lang, h.body)}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section id="demo" aria-labelledby="demo-heading" className="flex scroll-mt-24 flex-col gap-5">
        <div className="flex flex-col gap-1">
          <h2 id="demo-heading" className="font-display text-2xl text-ink sm:text-3xl">
            {t(lang, "demoTitle")}
          </h2>
          <p className="text-muted">{t(lang, "demoIntro")}</p>
        </div>
        <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {DEMO_PERSONAS.map((p) => {
            const busy = loadingPersona === p.id;
            return (
              <li
                key={p.id}
                className="group flex flex-col gap-3 rounded-xl border border-line p-5 transition-colors hover:border-line-strong"
              >
                <p className="text-xs font-medium tracking-wide text-muted uppercase">{t(lang, "exampleLabel")}</p>
                <div className="flex items-center gap-3">
                  <p.icon aria-hidden className="size-6 text-brand" strokeWidth={1.5} />
                  <h3 className="font-display text-2xl text-ink">{p.name}</h3>
                </div>
                <p className="flex-1 leading-relaxed text-ink">{t(lang, p.blurb)}</p>
                <p className="flex items-center gap-1.5 text-xs text-muted">
                  <FileText aria-hidden className="size-3.5 shrink-0" />
                  {p.docs === 0 ? t(lang, "personaNoDocs") : p.docs === 1 ? t(lang, "personaDoc") : t(lang, "personaDocs", { n: p.docs })}
                </p>
                <Button
                  size="sm"
                  className="group px-3"
                  onClick={() => onPersona(p.id)}
                  disabled={loadingPersona !== null}
                  aria-busy={busy}
                >
                  {busy ? <Spinner /> : null}
                  {busy ? t(lang, "loadingPersona") : t(lang, "demoStart", { name: p.name })}
                  {!busy && <ArrowRight aria-hidden className="size-4 transition-transform duration-200 group-hover:translate-x-0.5" />}
                </Button>
              </li>
            );
          })}
        </ul>
        {personaError && loadingPersona === null && (
          <ErrorNotice message={personaError} retryLabel={t(lang, "tryAgain")} onRetry={onRetryPersona} />
        )}
      </section>
    </div>
  );
}

/** A small, static picture of what a result looks like. It shows a fictional example and says so. */
function HeroPreview({ lang }: { lang: Lang }) {
  return (
    <figure className="relative mx-auto w-full max-w-md animate-rise [animation-delay:120ms] lg:ml-auto">
      <div className="flex flex-col gap-5 rounded-2xl border border-line-strong p-6 sm:p-8">
        <div className="flex items-start justify-between gap-3">
          <figcaption className="text-xs font-medium tracking-wide text-muted uppercase">
            {t(lang, "previewLabel")}
          </figcaption>
          <LetterDoodle className="size-16 text-brand" />
        </div>
        <div className="flex items-center justify-between gap-3">
          <p className="font-display text-2xl text-ink">{t(lang, "previewName")}</p>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-teal-800 px-3 py-1 text-sm font-semibold text-white">
            <ShieldCheck aria-hidden className="size-4" />
            {statusLabels[lang].exempt.label}
          </span>
        </div>
        <p className="border-l-2 border-brand pl-3 leading-snug text-ink">
          <span className="block text-sm font-semibold">Medicaid, SNAP</span>
          {t(lang, "previewReason")}
        </p>
        <p className="text-sm text-muted">{t(lang, "previewProof")}</p>
      </div>
    </figure>
  );
}
