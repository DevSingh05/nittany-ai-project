"use client";

import {
  ArrowRight,
  BookOpen,
  Baby,
  Briefcase,
  Camera,
  CircleCheck,
  ClipboardCheck,
  FileText,
  GraduationCap,
  HeartHandshake,
  Languages,
  Leaf,
  Lock,
  MessageCircle,
  Scale,
  ShieldCheck,
  Sparkles,
  Stethoscope,
  HelpCircle,
  type LucideIcon,
} from "lucide-react";
import { statusLabels, t, type MessageKey } from "@/lib/i18n";
import type { Lang } from "@/lib/types";
import { InsightsPanel } from "@/components/landing/InsightsPanel";
import { Button, Spinner, daysBetween, useToday } from "@/components/shared/ui";

export const DEMO_PERSONAS: {
  id: string;
  name: string;
  blurb: MessageKey;
  icon: LucideIcon;
  tint: string;
  docs: number;
}[] = [
  { id: "jordan", name: "Jordan", blurb: "personaJordan", icon: BookOpen, tint: "bg-emerald-100 text-emerald-900", docs: 2 },
  { id: "maria", name: "Maria", blurb: "personaMaria", icon: Briefcase, tint: "bg-clay-soft text-clay", docs: 2 },
  { id: "james", name: "James", blurb: "personaJames", icon: HeartHandshake, tint: "bg-sky-100 text-sky-900", docs: 2 },
  { id: "priya", name: "Priya", blurb: "personaPriya", icon: GraduationCap, tint: "bg-amber-100 text-amber-900", docs: 3 },
  { id: "keisha", name: "Keisha", blurb: "personaKeisha", icon: Baby, tint: "bg-rose-100 text-rose-900", docs: 0 },
  { id: "marcus", name: "Marcus", blurb: "personaMarcus", icon: Stethoscope, tint: "bg-teal-100 text-teal-900", docs: 0 },
  { id: "luis", name: "Luis", blurb: "personaLuis", icon: Leaf, tint: "bg-lime-100 text-lime-900", docs: 0 },
  { id: "sam", name: "Sam", blurb: "personaSam", icon: HelpCircle, tint: "bg-stone-200 text-stone-900", docs: 0 },
];

const ENFORCEMENT = "2027-07-01";

export function Landing({
  lang,
  onStart,
  onPersona,
  loadingPersona,
  personaError,
}: {
  lang: Lang;
  onStart: () => void;
  onPersona: (id: string) => void;
  loadingPersona: string | null;
  personaError: string | null;
}) {
  const today = useToday();
  const daysLeft = today ? daysBetween(today, ENFORCEMENT) : null;

  const how: { icon: LucideIcon; title: MessageKey; body: MessageKey }[] = [
    { icon: Camera, title: "how1Title", body: "how1Body" },
    { icon: MessageCircle, title: "how2Title", body: "how2Body" },
    { icon: ClipboardCheck, title: "how3Title", body: "how3Body" },
  ];

  const trust: { icon: LucideIcon; key: MessageKey }[] = [
    { icon: Sparkles, key: "trustFree" },
    { icon: Languages, key: "trustLangs" },
    { icon: Lock, key: "trustNoSave" },
  ];

  return (
    <div className="flex flex-col gap-14 sm:gap-24">
      {/* Hero */}
      <section
        aria-labelledby="step-heading"
        className="grid items-center gap-10 pt-2 sm:pt-8 lg:grid-cols-[1.1fr_1fr] lg:gap-14"
      >
        <div className="flex animate-rise flex-col gap-6">
          <p className="inline-flex items-center gap-2 self-start rounded-full bg-clay-soft px-3 py-1 text-sm font-semibold text-clay">
            <HeartHandshake aria-hidden className="size-4" />
            {t(lang, "heroEyebrow")}
          </p>
          <h1
            id="step-heading"
            tabIndex={-1}
            className="font-display text-[2.6rem] leading-[1.04] font-semibold tracking-tight text-ink sm:text-6xl lg:text-[4.25rem]"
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
              className="inline-flex min-h-12 items-center justify-center rounded-xl px-3 font-semibold text-brand underline-offset-4 hover:underline"
            >
              {t(lang, "tryDemoCta")}
            </a>
          </div>
          <ul className="flex flex-wrap gap-2 text-sm font-medium text-ink">
            {trust.map((x) => (
              <li key={x.key} className="flex items-center gap-1.5 rounded-full border border-line bg-surface px-3 py-1.5">
                <x.icon aria-hidden className="size-4 text-brand" />
                {t(lang, x.key)}
              </li>
            ))}
          </ul>
          <p className="flex items-start gap-2 text-sm text-muted">
            <ShieldCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-brand" />
            {t(lang, "privacyNote")}
          </p>
        </div>

        <HeroPreview lang={lang} />
      </section>

      {/* What's changing */}
      <section
        aria-labelledby="changing-heading"
        className="grid gap-6 rounded-3xl border border-line bg-surface p-6 shadow-[var(--shadow-card)] sm:grid-cols-[1fr_auto] sm:items-center sm:p-8"
      >
        <div className="flex flex-col gap-3">
          <h2 id="changing-heading" className="font-display text-2xl font-semibold text-ink sm:text-3xl">
            {t(lang, "whatsChangingTitle")}
          </h2>
          <p className="max-w-2xl leading-relaxed text-ink">{t(lang, "whatsChanging1")}</p>
          <p className="max-w-2xl leading-relaxed text-ink">{t(lang, "whatsChanging2")}</p>
        </div>
        <div className="flex flex-col items-center justify-center gap-1 rounded-2xl bg-brand-soft px-8 py-6 text-center sm:min-w-48">
          <span className="font-display text-5xl font-semibold text-brand-dark tabular-nums" aria-hidden={daysLeft == null}>
            {daysLeft ?? "—"}
          </span>
          <span className="max-w-36 text-sm font-medium text-ink">{t(lang, "enforcementIn")}</span>
        </div>
      </section>

      {/* Why this matters in Pennsylvania (student SNAP gap model) */}
      <InsightsPanel lang={lang} />

      {/* How it works */}
      <section aria-labelledby="how-heading" className="flex flex-col gap-5">
        <h2 id="how-heading" className="font-display text-2xl font-semibold text-ink sm:text-3xl">
          {t(lang, "howTitle")}
        </h2>
        <ol className="grid gap-3 sm:grid-cols-3 sm:gap-4">
          {how.map((h, i) => (
            <li
              key={h.title}
              className="relative flex gap-4 rounded-2xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] sm:flex-col sm:gap-4 sm:p-6"
            >
              <span className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-brand text-white">
                <h.icon aria-hidden className="size-5" />
              </span>
              <span
                aria-hidden
                className="absolute top-5 right-5 font-display text-3xl font-semibold text-line-strong sm:top-6 sm:right-6"
              >
                {i + 1}
              </span>
              <div className="flex flex-col gap-1 pr-6">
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

      {/* Demo personas */}
      <section id="demo" aria-labelledby="demo-heading" className="flex scroll-mt-24 flex-col gap-5">
        <div className="flex flex-col gap-1">
          <h2 id="demo-heading" className="font-display text-2xl font-semibold text-ink sm:text-3xl">
            {t(lang, "demoTitle")}
          </h2>
          <p className="text-muted">{t(lang, "demoIntro")}</p>
        </div>
        <ul className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 sm:gap-4">
          {DEMO_PERSONAS.map((p) => {
            const busy = loadingPersona === p.id;
            return (
              <li
                key={p.id}
                className="group flex flex-col gap-4 rounded-2xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] transition-[box-shadow,border-color] hover:border-line-strong hover:shadow-[var(--shadow-lift)]"
              >
                <div className="flex items-center gap-3">
                  <span className={`flex size-12 shrink-0 items-center justify-center rounded-2xl ${p.tint}`}>
                    <p.icon aria-hidden className="size-6" />
                  </span>
                  <h3 className="font-display text-2xl font-semibold text-ink">{p.name}</h3>
                </div>
                <p className="flex-1 leading-relaxed text-ink">{t(lang, p.blurb)}</p>
                <p className="flex items-center gap-1.5 text-xs font-medium text-muted">
                  <FileText aria-hidden className="size-3.5 shrink-0" />
                  {p.docs === 0 ? t(lang, "personaNoDocs") : p.docs === 1 ? t(lang, "personaDoc") : t(lang, "personaDocs", { n: p.docs })}
                </p>
                <Button
                  variant="secondary"
                  size="sm"
                  className="px-3"
                  onClick={() => onPersona(p.id)}
                  disabled={loadingPersona !== null}
                  aria-busy={busy}
                >
                  {busy ? <Spinner /> : null}
                  {busy ? t(lang, "loadingPersona") : t(lang, "demoStart", { name: p.name })}
                  {!busy && <ArrowRight aria-hidden className="size-4 transition-transform group-hover:translate-x-0.5" />}
                </Button>
              </li>
            );
          })}
        </ul>
        {personaError && (
          <p role="alert" className="rounded-xl border border-rose-200 bg-danger-soft p-4 text-danger">
            {personaError}
          </p>
        )}
      </section>
    </div>
  );
}

/** A small, static picture of what a result looks like. Decorative in tone, but readable by screen readers. */
function HeroPreview({ lang }: { lang: Lang }) {
  return (
    <figure className="relative mx-auto w-full max-w-md animate-rise [animation-delay:120ms] lg:mr-2 lg:ml-auto">
      <div aria-hidden className="absolute -inset-3 -z-10 rounded-[2rem] bg-gradient-to-br from-brand-soft via-sand to-clay-soft sm:-inset-5" />
      <div className="flex flex-col gap-4 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-lift)] sm:p-7">
        <figcaption className="text-xs font-semibold tracking-wide text-muted uppercase">{t(lang, "previewLabel")}</figcaption>
        <div className="flex items-center justify-between gap-3">
          <p className="font-display text-2xl font-semibold text-ink">{t(lang, "previewName")}</p>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-indigo-700 px-3 py-1 text-sm font-bold text-white">
            <ShieldCheck aria-hidden className="size-4" />
            {statusLabels[lang].exempt.label}
          </span>
        </div>
        <div className="flex flex-col gap-2 rounded-2xl bg-indigo-50 p-4 text-indigo-950">
          <p className="text-sm font-semibold">Medicaid · SNAP</p>
          <p className="leading-snug">{t(lang, "previewReason")}</p>
        </div>
        <p className="flex items-start gap-2 text-sm text-ink">
          <CircleCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-ok" />
          {t(lang, "previewProof")}
        </p>
        <p className="flex items-center gap-2 border-t border-line pt-3 text-xs font-semibold text-muted">
          <Scale aria-hidden className="size-4 text-brand" />
          {t(lang, "previewDecided")}
        </p>
      </div>
    </figure>
  );
}
