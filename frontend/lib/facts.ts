import type { ExtractedDocument, Facts, FactKey, FieldValue, PendingFact, Program } from "./types";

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

/** One held fact, as a key: the same field and value is never asked twice once the person says no. */
export function pendingKey(p: PendingFact): string {
  return `${p.field}=${String(p.value)}`;
}

/**
 * The held facts to show after a reply. Ones still waiting are kept; a newer proposal for the same
 * field replaces the older one. Dropped: anything the person already said no to, and anything the
 * facts now hold (the person confirmed it, or it was grounded on a later turn).
 */
export function nextPending(
  waiting: PendingFact[],
  incoming: PendingFact[] | null | undefined,
  facts: Facts,
  declined: ReadonlySet<string>,
): PendingFact[] {
  const fresh = incoming ?? [];
  const merged = [...waiting.filter((w) => !fresh.some((f) => f.field === w.field)), ...fresh];
  return merged.filter(
    (p) => !declined.has(pendingKey(p)) && (facts as Record<string, unknown>)[p.field] !== p.value,
  );
}

/** The person said yes: the held value becomes a fact, through the same merge as every other fact. */
export function confirmPending(facts: Facts | null, p: PendingFact): Facts {
  return mergeFacts(facts ?? {}, { [p.field]: p.value } as Facts);
}

/** Facts in the order we show them in the "What we know so far" panel. */
export const FACT_ORDER: FactKey[] = [
  "age",
  "county",
  "programs",
  "monthly_work_hours",
  "monthly_earned_income",
  "household_monthly_income",
  "monthly_volunteer_hours",
  "monthly_job_training_hours",
  "enrolled_in_school",
  "school_enrollment_level",
  "higher_education_student",
  "work_study",
  "ce_program",
  "school_name",
  "parent_of_child_under_14",
  "parent_of_child_under_18",
  "caregiver_of_disabled_person",
  "pregnant_or_postpartum",
  "pregnant",
  "medically_frail",
  "has_disability",
  "blind_or_ssa_disabled",
  "substance_use_disorder",
  "disabling_mental_disorder",
  "adl_limiting_disability",
  "serious_complex_condition",
  "receives_disability_benefits",
  "va_disability_rating_10_plus",
  "in_sud_treatment",
  "recent_hospital_or_inpatient",
  "veteran",
  "va_total_disability",
  "tribal_member",
  "recently_incarcerated",
  "receiving_unemployment",
  "homeless",
  "domestic_violence_survivor",
  "former_foster_youth_under_26",
  "meeting_tanf_work_rules",
  "expects_return_to_work_60_days",
  "receives_snap",
  "snap_time_limited",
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

/**
 * Document field name -> the Facts key it feeds. When a person fixes a field on the confirm step,
 * we update that fact in the document's facts_update, but only if the document already supplied it.
 */
export const FIELD_TO_FACT: Record<string, FactKey> = {
  hours: "monthly_work_hours",
  combined_monthly_hours: "monthly_work_hours",
  monthly_hours_estimate: "monthly_work_hours",
  monthly_work_hours: "monthly_work_hours",
  gross_pay: "monthly_earned_income",
  combined_monthly_pay: "monthly_earned_income",
  monthly_income_estimate: "monthly_earned_income",
  monthly_earned_income: "monthly_earned_income",
  renewal_due: "renewal_date",
  renewal_date: "renewal_date",
  letter_date: "notice_date",
  notice_date: "notice_date",
  county: "county",
  enrollment_level: "school_enrollment_level",
  enrollment_status: "school_enrollment_level",
  school_enrollment_level: "school_enrollment_level",
  work_study: "work_study",
};

/** Below this, a field is worth a second look even when the backend didn't flag it. */
export const LOW_FIELD_CONFIDENCE = 0.75;

/**
 * Fields the person must confirm before moving on. Uses `needs_confirmation` when the backend sends it;
 * otherwise falls back to fields with low `field_confidence`. Returns [] when neither is present.
 */
export function fieldsToConfirm(doc: ExtractedDocument): string[] {
  const keys = Object.keys(doc.fields ?? {});
  if (doc.needs_confirmation) return doc.needs_confirmation.filter((k) => keys.includes(k));
  if (!doc.field_confidence) return [];
  return keys.filter((k) => (doc.field_confidence?.[k] ?? 1) < LOW_FIELD_CONFIDENCE);
}

/** Apply a person's correction to a document field, and to the fact it feeds when the document supplied it. */
export function applyFieldEdit(doc: ExtractedDocument, key: string, value: FieldValue): ExtractedDocument {
  const fields = { ...doc.fields, [key]: value };
  const factKey = FIELD_TO_FACT[key];
  let facts_update = doc.facts_update;
  if (factKey && factKey in (doc.facts_update ?? {})) {
    let v: unknown = value;
    if (factKey === "school_enrollment_level" && typeof value === "string") {
      const norm = value.toLowerCase().replace(/[\s-]+/g, "_");
      v = ["full_time", "half_time", "less_than_half_time"].includes(norm) ? norm : value;
    }
    facts_update = { ...doc.facts_update, [factKey]: v };
  }
  return { ...doc, fields, facts_update };
}
