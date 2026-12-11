import type { Facts, FactKey, Program } from "./types";

export const DEFAULT_FACTS: Facts = { programs: ["medicaid"] };

/**
 * Merge `update` into `base`. Unknown (null/undefined) values in `update` never erase what we know.
 * Programs: union for documents (each doc only adds evidence); replace when `replacePrograms` is set
 * (the interview returns the full, updated list).
 */
export function mergeFacts(base: Facts, update: Facts | null | undefined, replacePrograms = false): Facts {
  if (!update) return base;
  const out: Facts = { ...base };
  for (const [k, v] of Object.entries(update) as [FactKey, unknown][]) {
    if (v === null || v === undefined) continue;
    if (k === "programs") {
      const incoming = (v as Program[]) ?? [];
      if (replacePrograms && incoming.length) out.programs = [...incoming];
      else out.programs = Array.from(new Set([...(base.programs ?? []), ...incoming]));
      continue;
    }
    (out as Record<string, unknown>)[k] = v;
  }
  return out;
}

/** Facts in the order we show them in the "What we know so far" panel. */
export const FACT_ORDER: FactKey[] = [
  "age",
  "county",
  "programs",
  "monthly_work_hours",
  "monthly_earned_income",
  "monthly_volunteer_hours",
  "monthly_job_training_hours",
  "enrolled_in_school",
  "school_enrollment_level",
  "higher_education_student",
  "work_study",
  "parent_of_child_under_14",
  "parent_of_child_under_18",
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
  "receiving_unemployment",
  "homeless",
  "former_foster_youth_under_26",
  "renewal_date",
  "notice_date",
];

export function knownFactKeys(facts: Facts): FactKey[] {
  return FACT_ORDER.filter((k) => {
    const v = facts[k];
    if (Array.isArray(v)) return v.length > 0;
    return v !== null && v !== undefined && v !== "";
  });
}
