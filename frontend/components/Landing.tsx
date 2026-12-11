"use client";

import {
  ArrowRight,
  Briefcase,
  Camera,
  ClipboardCheck,
  GraduationCap,
  HeartHandshake,
  Lock,
  MessageCircle,
  type LucideIcon,
} from "lucide-react";
import { t, type MessageKey } from "@/lib/i18n";
import type { Lang } from "@/lib/types";
import { Button, Spinner, daysBetween, useToday } from "./ui";

export const DEMO_PERSONAS: { id: string; name: string; blurb: MessageKey; icon: LucideIcon; tint: string }[] = [
  { id: "maria", name: "Maria", blurb: "personaMaria", icon: Briefcase, tint: "bg-orange-100 text-orange-900" },
  { id: "james", name: "James", blurb: "personaJames", icon: HeartHandshake, tint: "bg-sky-100 text-sky-900" },
  { id: "priya", name: "Priya", blurb: "personaPriya", icon: GraduationCap, tint: "bg-violet-100 text-violet-900" },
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

  return (
    <div className="flex flex-col gap-10">
      {/* Hero */}
      <section aria-labelledby="step-heading" className="flex flex-col gap-5 pt-2 sm:pt-6">
        <h1
          id="step-heading"
          tabIndex={-1}
          className="text-4xl leading-tight font-bold tracking-tight text-ink sm:text-5xl"
        >
          {t(lang, "heroTitle")}
        </h1>
        <p className="max-w-2xl text-xl leading-relaxed text-muted">{t(lang, "heroValue")}</p>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
          <Button onClick={onStart} className="text-lg sm:px-7">
            {t(lang, "startCta")}
            <ArrowRight aria-hidden className="size-5" />
          </Button>
          <a href="#demo" className="px-2 py-3 text-center font-semibold text-brand underline-offset-4 hover:underline">
            {t(lang, "tryDemoCta")}
          </a>
        </div>
        <p className="flex items-center gap-2 text-sm text-muted">
          <Lock aria-hidden className="size-4 shrink-0" />
          {t(lang, "privacyNote")}
        </p>
      </section>

      {/* What's changing */}
      <section
        aria-labelledby="changing-heading"
        className="grid gap-5 rounded-2xl border border-line bg-white p-6 sm:grid-cols-[1fr_auto] sm:items-center"
      >
        <div className="flex flex-col gap-3">
          <h2 id="changing-heading" className="text-xl font-bold text-ink">
            {t(lang, "whatsChangingTitle")}
          </h2>
          <p className="leading-relaxed text-ink">{t(lang, "whatsChanging1")}</p>
          <p className="leading-relaxed text-ink">{t(lang, "whatsChanging2")}</p>
        </div>
        <div className="flex flex-col items-center justify-center rounded-xl bg-brand-soft px-6 py-5 text-center sm:min-w-44">
          <span className="text-4xl font-bold text-brand tabular-nums" aria-hidden={daysLeft == null}>
            {daysLeft ?? "—"}
          </span>
          <span className="text-sm font-medium text-ink">{t(lang, "enforcementIn")}</span>
        </div>
      </section>

      {/* How it works */}
      <section aria-labelledby="how-heading" className="flex flex-col gap-4">
        <h2 id="how-heading" className="text-xl font-bold text-ink">
          {t(lang, "howTitle")}
        </h2>
        <ol className="grid gap-3 sm:grid-cols-3">
          {how.map((h, i) => (
            <li key={h.title} className="flex gap-4 rounded-2xl border border-line bg-white p-5 sm:flex-col sm:gap-3">
              <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-brand text-white">
                <h.icon aria-hidden className="size-5" />
              </span>
              <div>
                <p className="font-bold text-ink">
                  <span className="sr-only">{i + 1}. </span>
                  {t(lang, h.title)}
                </p>
                <p className="text-muted">{t(lang, h.body)}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* Demo personas */}
      <section id="demo" aria-labelledby="demo-heading" className="flex scroll-mt-6 flex-col gap-4">
        <div>
          <h2 id="demo-heading" className="text-xl font-bold text-ink">
            {t(lang, "demoTitle")}
          </h2>
          <p className="text-muted">{t(lang, "demoIntro")}</p>
        </div>
        <ul className="grid gap-3 sm:grid-cols-3">
          {DEMO_PERSONAS.map((p) => {
            const busy = loadingPersona === p.id;
            return (
              <li key={p.id} className="flex flex-col gap-4 rounded-2xl border border-line bg-white p-5">
                <div className="flex items-center gap-3">
                  <span className={`flex size-12 items-center justify-center rounded-full ${p.tint}`}>
                    <p.icon aria-hidden className="size-6" />
                  </span>
                  <h3 className="text-lg font-bold text-ink">{p.name}</h3>
                </div>
                <p className="flex-1 text-muted">{t(lang, p.blurb)}</p>
                <Button
                  variant="secondary"
                  onClick={() => onPersona(p.id)}
                  disabled={loadingPersona !== null}
                  aria-busy={busy}
                >
                  {busy ? <Spinner /> : null}
                  {busy ? t(lang, "loadingPersona") : t(lang, "demoStart", { name: p.name })}
                </Button>
              </li>
            );
          })}
        </ul>
        {personaError && (
          <p role="alert" className="rounded-xl bg-rose-50 p-4 text-rose-900">
            {personaError}
          </p>
        )}
      </section>
    </div>
  );
}
