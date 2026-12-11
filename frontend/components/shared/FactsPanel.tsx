"use client";

import { ListChecks } from "lucide-react";
import { knownFactKeys } from "@/lib/facts";
import { enrollmentLabels, factLabels, formatDate, formatMoney, programLabels, t } from "@/lib/i18n";
import type { FactKey, Facts, Lang, Program } from "@/lib/types";

export function formatFact(key: FactKey, facts: Facts, lang: Lang): string {
  const v = facts[key];
  if (key === "programs") return ((v as Program[]) ?? []).map((p) => programLabels[lang][p] ?? p).join(", ");
  if (typeof v === "boolean") return v ? t(lang, "yes") : t(lang, "no");
  if (key === "monthly_earned_income" && typeof v === "number") return formatMoney(v, lang);
  if (typeof v === "number") return String(Math.round(v * 10) / 10);
  if (key === "school_enrollment_level" && typeof v === "string") return enrollmentLabels[lang][v] ?? v;
  if ((key === "renewal_date" || key === "notice_date") && typeof v === "string") return formatDate(v, lang);
  return String(v ?? "");
}

export function FactsPanel({ facts, lang }: { facts: Facts; lang: Lang }) {
  const keys = knownFactKeys(facts);
  return (
    <section
      aria-labelledby="facts-heading"
      className="rounded-3xl border border-line bg-surface p-5 shadow-[var(--shadow-card)]"
    >
      <h2 id="facts-heading" className="mb-3 flex items-center gap-2 font-semibold text-ink">
        <ListChecks aria-hidden className="size-5 text-brand" />
        {t(lang, "knownTitle")}
      </h2>
      {keys.length === 0 ? (
        <p className="text-sm text-muted">{t(lang, "knownEmpty")}</p>
      ) : (
        <dl aria-live="polite" className="flex flex-col divide-y divide-line text-sm">
          {keys.map((k) => (
            <div key={k} className="flex items-baseline justify-between gap-4 py-2">
              <dt className="text-muted">{factLabels[lang][k]}</dt>
              <dd className="text-right font-semibold text-ink">{formatFact(k, facts, lang)}</dd>
            </div>
          ))}
        </dl>
      )}
    </section>
  );
}
