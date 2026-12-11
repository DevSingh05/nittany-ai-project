"use client";

import {
  ArrowRight,
  BookOpen,
  Briefcase,
  CalendarClock,
  Camera,
  CircleCheck,
  ClipboardCheck,
  FileText,
  GraduationCap,
  HeartHandshake,
  Languages,
  Lock,
  MessageCircle,
  Scale,
  ShieldCheck,
  Sparkles,
  type LucideIcon,
} from "lucide-react";
import { useState } from "react";
import { statusLabels, t, type MessageKey } from "@/lib/i18n";
import type { Lang, Status } from "@/lib/types";
import { InsightsPanel } from "./InsightsPanel";
import { Button, STATUS_STYLE, Spinner, Tag, daysBetween, useToday } from "./ui";

export const DEMO_PERSONAS: {
  id: string;
  name: string;
  blurb: MessageKey;
  role: MessageKey;
  programs: string[];
  icon: LucideIcon;
  tint: string;
  docs: number;
}[] = [
  {
    id: "jordan",
    name: "Jordan",
    blurb: "personaJordan",
    role: "personaRoleJordan",
    programs: ["SNAP", "Medicaid"],
    icon: BookOpen,
    tint: "bg-emerald-100 text-emerald-900",
    docs: 2,
  },
  {
    id: "maria",
    name: "Maria",
    blurb: "personaMaria",
    role: "personaRoleMaria",
    programs: ["Medicaid", "SNAP"],
    icon: Briefcase,
    tint: "bg-clay-soft text-clay",
    docs: 2,
  },
  {
    id: "james",
    name: "James",
    blurb: "personaJames",
    role: "personaRoleJames",
    programs: ["Medicaid"],
    icon: HeartHandshake,
    tint: "bg-sky-100 text-sky-900",
    docs: 2,
  },
  {
    id: "priya",
    name: "Priya",
    blurb: "personaPriya",
    role: "personaRolePriya",
    programs: ["Medicaid", "SNAP"],
    icon: GraduationCap,
    tint: "bg-violet-100 text-violet-900",
    docs: 3,
  },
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
    <div className="flex flex-col gap-14 sm:gap-20">
      {/* Hero */}
      <section
        aria-labelledby="step-heading"
        className="grid items-center gap-10 pt-2 sm:pt-6 lg:grid-cols-[1.15fr_1fr] lg:gap-12"
      >
        <div className="flex animate-rise flex-col gap-6">
          <p className="inline-flex items-center gap-2 self-start rounded-full bg-clay-soft px-3 py-1 text-sm font-semibold text-clay">
            <HeartHandshake aria-hidden className="size-4" />
            {t(lang, "heroEyebrow")}
          </p>
          <h1
            id="step-heading"
            tabIndex={-1}
            className="font-display text-[2.6rem] leading-[1.05] font-semibold text-ink sm:text-6xl"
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
          <ul className="flex flex-wrap gap-x-5 gap-y-2 text-sm text-muted">
            {trust.map((x) => (
              <li key={x.key} className="flex items-center gap-1.5">
                <x.icon aria-hidden className="size-4 text-brand" />
                {t(lang, x.key)}
              </li>
            ))}
          </ul>
          <p className="flex items-center gap-2 text-sm text-muted">
            <ShieldCheck aria-hidden className="size-4 shrink-0" />
            {t(lang, "privacyNote")}
          </p>
        </div>

        <HeroPreview lang={lang} onPersona={onPersona} loadingPersona={loadingPersona} />
      </section>

      {/* What's changing */}
      <section
        aria-labelledby="changing-heading"
        className="flex flex-col gap-6 rounded-3xl border border-line bg-surface p-6 shadow-[var(--shadow-card)] sm:p-8"
      >
        <div className="grid gap-6 sm:grid-cols-[1fr_auto] sm:items-center">
          <div className="flex flex-col gap-3">
            <h2 id="changing-heading" className="font-display text-2xl font-semibold text-ink">
              {t(lang, "whatsChangingTitle")}
            </h2>
            <p className="max-w-2xl leading-relaxed text-ink">{t(lang, "whatsChanging1")}</p>
            <p className="max-w-2xl leading-relaxed text-ink">{t(lang, "whatsChanging2")}</p>
          </div>
          <div className="flex flex-col items-center justify-center gap-1 rounded-2xl border border-brand/15 bg-gradient-to-br from-brand-soft to-brand-tint px-8 py-6 text-center sm:min-w-48">
            <CalendarClock aria-hidden className="mb-1 size-5 text-brand" />
            <span className="font-display text-5xl font-semibold text-brand-dark tabular-nums" aria-hidden={daysLeft == null}>
              {daysLeft ?? "—"}
            </span>
            <span className="max-w-36 text-sm font-medium text-ink">{t(lang, "enforcementIn")}</span>
          </div>
        </div>

        <ol className="grid gap-3 border-t border-line pt-5 sm:grid-cols-3">
          {(
            [
              { date: "timelineJan27Date", text: "timelineJan27Text", active: true },
              { date: "timelineJul27Date", text: "timelineJul27Text", active: false },
              { date: "timeline2028Date", text: "timeline2028Text", active: false },
            ] as const
          ).map((item) => (
            <li
              key={item.date}
              className={`flex flex-col gap-1 rounded-2xl border p-4 ${
                item.active ? "border-brand/30 bg-brand-tint/60" : "border-line bg-surface-2"
              }`}
            >
              <span className="inline-flex items-center gap-2 text-sm font-bold text-brand-dark">
                <span
                  aria-hidden
                  className={`size-2 rounded-full ${item.active ? "bg-brand" : "bg-line-strong"}`}
                />
                {t(lang, item.date)}
              </span>
              <span className="text-sm leading-relaxed text-muted">{t(lang, item.text)}</span>
            </li>
          ))}
        </ol>
      </section>

      {/* Why this matters in Pennsylvania (student SNAP gap model) */}
      <InsightsPanel lang={lang} />

      {/* How it works */}
      <section aria-labelledby="how-heading" className="flex flex-col gap-5">
        <h2 id="how-heading" className="font-display text-2xl font-semibold text-ink">
          {t(lang, "howTitle")}
        </h2>
        <ol className="grid gap-3 sm:grid-cols-3 sm:gap-4">
          {how.map((h, i) => (
            <li
              key={h.title}
              className="relative flex gap-4 rounded-2xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] transition-shadow hover:shadow-[var(--shadow-lift)] sm:flex-col sm:gap-4 sm:p-6"
            >
              <span className="flex size-12 shrink-0 items-center justify-center rounded-2xl bg-brand text-white shadow-sm">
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
          <h2 id="demo-heading" className="font-display text-2xl font-semibold text-ink">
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
                className="group flex flex-col gap-4 rounded-2xl border border-line bg-surface p-5 shadow-[var(--shadow-card)] transition-all hover:-translate-y-0.5 hover:border-brand/35 hover:shadow-[var(--shadow-lift)] sm:p-6"
              >
                <div className="flex items-center gap-3">
                  <span className={`flex size-12 shrink-0 items-center justify-center rounded-2xl ${p.tint}`}>
                    <p.icon aria-hidden className="size-6" />
                  </span>
                  <div className="flex min-w-0 flex-col">
                    <h3 className="font-display text-xl font-semibold text-ink">{p.name}</h3>
                    <span className="flex items-center gap-1 text-xs font-medium text-muted">
                      <FileText aria-hidden className="size-3.5 shrink-0" />
                      {p.docs === 1 ? t(lang, "personaDoc") : t(lang, "personaDocs", { n: p.docs })}
                    </span>
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  <Tag tone="brand">{t(lang, p.role)}</Tag>
                  {p.programs.map((prog) => (
                    <Tag key={prog} tone="neutral">
                      {prog}
                    </Tag>
                  ))}
                </div>
                <p className="flex-1 text-sm leading-relaxed text-muted">{t(lang, p.blurb)}</p>
                <Button
                  variant="secondary"
                  onClick={() => onPersona(p.id)}
                  disabled={loadingPersona !== null}
                  aria-busy={busy}
                  className="mt-auto"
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

const PREVIEW_CASES: {
  id: string;
  tab: MessageKey;
  nameKey: MessageKey;
  reasonKey: MessageKey;
  proofKey: MessageKey;
  programs: string;
  status: Status;
}[] = [
  {
    id: "james",
    tab: "previewTabJames",
    nameKey: "previewName",
    reasonKey: "previewReason",
    proofKey: "previewProof",
    programs: "Medicaid · SNAP",
    status: "exempt",
  },
  {
    id: "maria",
    tab: "previewTabMaria",
    nameKey: "previewMariaName",
    reasonKey: "previewMariaReason",
    proofKey: "previewMariaProof",
    programs: "Medicaid · SNAP",
    status: "compliant",
  },
  {
    id: "jordan",
    tab: "previewTabJordan",
    nameKey: "previewJordanName",
    reasonKey: "previewJordanReason",
    proofKey: "previewJordanProof",
    programs: "SNAP · Medicaid",
    status: "exempt",
  },
];

/** Interactive preview of what a result looks like across sample scenarios. */
function HeroPreview({
  lang,
  onPersona,
  loadingPersona,
}: {
  lang: Lang;
  onPersona: (id: string) => void;
  loadingPersona: string | null;
}) {
  const [selected, setSelected] = useState(0);
  const c = PREVIEW_CASES[selected];
  const st = STATUS_STYLE[c.status];
  const StatusIcon = st.icon;
  const busy = loadingPersona === c.id;

  return (
    <figure className="relative mx-auto w-full max-w-md animate-rise [animation-delay:120ms]">
      <div
        aria-hidden
        className="absolute -inset-4 -z-10 rounded-[2rem] bg-gradient-to-br from-brand-soft via-sand to-clay-soft opacity-90"
      />
      <div className="flex flex-col gap-4 rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-lift)] sm:p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <figcaption className="text-xs font-semibold tracking-wide text-muted uppercase">
            {t(lang, "previewLabel")}
          </figcaption>
          <div role="tablist" aria-label={t(lang, "previewLabel")} className="flex gap-1 rounded-xl bg-sand p-1">
            {PREVIEW_CASES.map((item, idx) => (
              <button
                key={item.id}
                type="button"
                role="tab"
                aria-selected={selected === idx}
                onClick={() => setSelected(idx)}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-colors ${
                  selected === idx ? "bg-surface text-ink shadow-sm" : "text-muted hover:text-ink"
                }`}
              >
                {t(lang, item.tab)}
              </button>
            ))}
          </div>
        </div>

        <div key={c.id} className="flex animate-fade flex-col gap-3.5">
          <div className="flex items-center justify-between gap-3">
            <p className="font-display text-xl font-semibold text-ink">{t(lang, c.nameKey)}</p>
            <span className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-sm font-bold ${st.chip}`}>
              <StatusIcon aria-hidden className="size-4" />
              {statusLabels[lang][c.status].label}
            </span>
          </div>
          <div className={`flex flex-col gap-1.5 rounded-2xl border p-4 ${st.card} ${st.band}`}>
            <p className="text-xs font-bold tracking-wide uppercase opacity-80">{c.programs}</p>
            <p className="leading-snug font-medium">{t(lang, c.reasonKey)}</p>
          </div>
          <p className="flex items-start gap-2 text-sm text-ink">
            <CircleCheck aria-hidden className="mt-0.5 size-4 shrink-0 text-ok" />
            {t(lang, c.proofKey)}
          </p>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-line pt-3">
          <p className="flex items-center gap-1.5 text-xs font-semibold text-muted">
            <Scale aria-hidden className="size-4 text-brand" />
            {t(lang, "previewDecided")}
          </p>
          <button
            type="button"
            disabled={loadingPersona !== null}
            onClick={() => onPersona(c.id)}
            className="inline-flex min-h-9 items-center gap-1 rounded-lg px-2 text-xs font-semibold text-brand hover:bg-brand-tint disabled:opacity-50"
          >
            {busy ? <Spinner className="size-3.5" /> : null}
            {t(lang, "demoStart", { name: c.id.charAt(0).toUpperCase() + c.id.slice(1) })}
            {!busy && <ArrowRight aria-hidden className="size-3.5" />}
          </button>
        </div>
      </div>
    </figure>
  );
}
