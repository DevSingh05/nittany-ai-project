"use client";

import { Briefcase, CalendarClock, HeartHandshake, ListChecks, UserCheck } from "lucide-react";
import { knownFactKeys } from "@/lib/facts";
import { enrollmentLabels, factLabels, formatDate, formatMoney, programLabels, t, type MessageKey } from "@/lib/i18n";
import type { FactKey, Facts, Lang, Program } from "@/lib/types";

export function formatFact(key: FactKey, facts: Facts, lang: Lang): string {
  const v = facts[key];
  if (key === "programs") return ((v as Program[]) ?? []).map((p) => programLabels[lang][p] ?? p).join(", ");
  if (typeof v === "boolean") return v ? t(lang, "yes") : t(lang, "no");
  if (key === "monthly_earned_income" && typeof v === "number") return formatMoney(v, lang);
  if (typeof v === "number") return String(Math.round(v * 10) / 10);
  if (key === "school_enrollment_level" && typeof v === "string") return enrollmentLabels[lang][v] ?? v;
  if ((key === "renewal_date" || key === "notice_date" || key === "snap_denial_date") && typeof v === "string") {
    return formatDate(v, lang);
  }
  return String(v ?? "");
}

const GROUPS: { title: MessageKey; icon: typeof UserCheck; keys: FactKey[] }[] = [
  { title: "factsGroupBasics", icon: UserCheck, keys: ["age", "county", "programs"] },
  {
    title: "factsGroupWork",
    icon: Briefcase,
    keys: [
      "monthly_work_hours",
      "monthly_earned_income",
      "monthly_volunteer_hours",
      "monthly_job_training_hours",
      "enrolled_in_school",
      "school_enrollment_level",
      "higher_education_student",
      "work_study",
      "in_approved_ce_program",
      "meal_plan_meals_per_week",
      "receiving_tanf",
      "receiving_unemployment",
    ],
  },
  {
    title: "factsGroupCare",
    icon: HeartHandshake,
    keys: [
      "parent_of_child_under_14",
      "parent_of_child_under_18",
      "child_under_6",
      "child_6_to_11_without_care",
      "single_parent_child_under_12",
      "caregiver_of_disabled_person",
      "pregnant_or_postpartum",
      "pregnant",
      "medically_frail",
      "has_disability",
      "in_sud_treatment",
      "recent_hospital_or_inpatient",
      "veteran",
      "va_total_disability",
      "tribal_member",
      "recently_incarcerated",
      "homeless",
      "former_foster_youth_under_26",
    ],
  },
  {
    title: "factsGroupDates",
    icon: CalendarClock,
    keys: ["renewal_date", "notice_date", "snap_denied", "snap_denial_date"],
  },
];

export function FactsPanel({ facts, lang }: { facts: Facts; lang: Lang }) {
  const keys = knownFactKeys(facts);
  const keySet = new Set(keys);
  const visibleGroups = GROUPS.map((g) => ({
    ...g,
    matched: g.keys.filter((k) => keySet.has(k)),
  })).filter((g) => g.matched.length > 0);

  return (
    <section
      aria-labelledby="facts-heading"
      className="rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)]"
    >
      <div className="mb-3 flex items-center justify-between gap-2">
        <h2 id="facts-heading" className="flex items-center gap-2 font-semibold text-ink">
          <ListChecks aria-hidden className="size-5 text-brand" />
          {t(lang, "knownTitle")}
        </h2>
        {keys.length > 0 && (
          <span className="rounded-full bg-brand-soft px-2.5 py-0.5 text-xs font-bold text-brand-dark tabular-nums">
            {t(lang, "factsCount", { n: keys.length })}
          </span>
        )}
      </div>
      {keys.length === 0 ? (
        <p className="text-sm text-muted">{t(lang, "knownEmpty")}</p>
      ) : (
        <div aria-live="polite" className="flex flex-col gap-4">
          {visibleGroups.map((g) => {
            const Icon = g.icon;
            return (
              <div key={g.title} className="flex flex-col gap-1.5">
                <h3 className="flex items-center gap-1.5 text-xs font-semibold tracking-wide text-muted uppercase">
                  <Icon aria-hidden className="size-3.5 text-brand" />
                  {t(lang, g.title)}
                </h3>
                <dl className="flex flex-col divide-y divide-stone-200/80 rounded-2xl border border-line/80 bg-surface-2 px-3 py-1 text-sm">
                  {g.matched.map((k) => (
                    <div key={k} className="flex justify-between gap-3 py-1.5">
                      <dt className="text-muted">{factLabels[lang][k]}</dt>
                      <dd className="text-right font-semibold text-ink">{formatFact(k, facts, lang)}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
