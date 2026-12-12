// OFFLINE DEMO ONLY (see lib/mock.ts). Reached only through lib/offline-demo.ts when NEXT_PUBLIC_USE_MOCKS=true.
// A small offline copy of the rules engine's "what is still missing" logic, used only by the
// offline interview in lib/mock-interview.ts so it asks the same questions as the real backend
// (backend/app/rules/medicaid.py, snap.py and engine.py). It decides nothing the person sees:
// the results screen still comes from the evaluate call.
// backend/tests/test_interview_flow.py and the frontend check in scripts are the guard that this
// stays in step with the backend.

import type { Facts, Program, Status } from "./types";

type Tri = boolean | null;
type Kind = "exemption" | "compliance" | "gate" | "soft_gate";

interface Rule {
  kind: Kind;
  facts: string[];
  met: (f: Facts, snap: Status | null) => Tri;
  missing?: (f: Facts) => string[];
}

const WORK_HOURS = 80;
const INCOME_580 = 580;
const SNAP_WORK30_HOURS = 129;
const SNAP_WORK30_INCOME = 935.25;
const MAX_MEALS = 10;
const MEDICAID_AGE: [number, number] = [19, 64];
const SNAP_AGE: [number, number] = [18, 64];
const STUDENT_AGE: [number, number] = [18, 49];

const val = (f: Facts, k: string): unknown => (f as Record<string, unknown>)[k] ?? null;
const flag = (k: string) => (f: Facts): Tri => (val(f, k) as boolean | null) ?? null;

function anyTrue(...v: Tri[]): Tri {
  if (v.some((x) => x === true)) return true;
  if (v.every((x) => x === false)) return false;
  return null;
}
const atLeast = (n: number | null | undefined, t: number): Tri => (n == null ? null : n >= t);

function hoursAtLeast(f: Facts, t: number): Tri {
  const parts = [f.monthly_work_hours, f.monthly_volunteer_hours, f.monthly_job_training_hours];
  const total = parts.reduce<number>((s, p) => s + (p ?? 0), 0);
  if (total >= t) return true;
  return parts.every((p) => p != null) ? false : null;
}

function halfTimeOrMore(f: Facts): Tri {
  const level = f.school_enrollment_level;
  if (f.enrolled_in_school === false) return false;
  if (level === "half_time" || level === "full_time") return true;
  if (level === "less_than_half_time") return false;
  if (f.higher_education_student === true) return true;
  return null;
}

const ageOut = (range: [number, number]) => (f: Facts): Tri =>
  f.age == null ? null : !(range[0] <= f.age && f.age <= range[1]);

function isStudent(f: Facts): Tri {
  if (f.higher_education_student != null) return f.higher_education_student;
  return halfTimeOrMore(f) !== false ? null : false;
}

function studentApplies(f: Facts): Tri {
  if (f.age != null && !(STUDENT_AGE[0] <= f.age && f.age <= STUDENT_AGE[1])) return false;
  const s = isStudent(f);
  if (s === false) return false;
  if (f.higher_education_student === true && f.age != null) return true;
  return null;
}

const noYoungChildren = (f: Facts) => f.parent_of_child_under_14 === false || f.parent_of_child_under_18 === false;
function kid(f: Facts, name: string): Tri {
  const v = val(f, name) as boolean | null;
  return v == null && noYoungChildren(f) ? false : v;
}
function singleParent(f: Facts): Tri {
  const single = kid(f, "single_parent_child_under_12");
  if (single !== true) return single;
  const level = f.school_enrollment_level;
  return level == null ? null : level === "full_time";
}
const childAny = (f: Facts): Tri =>
  anyTrue(kid(f, "child_under_6"), kid(f, "child_6_to_11_without_care"), singleParent(f));

const ANY_SCHOOL_PROGRAMS = [
  "trio_upward_bound",
  "gear_up",
  "elect",
  "title_ii_adult_basic_education",
  "chafee_etg",
  "act_101",
  "fostered",
];

function studentRuleOk(f: Facts): Tri {
  const applies = studentApplies(f);
  if (applies === false) return true;
  const exemption = anyTrue(
    f.work_study ?? null,
    atLeast(f.monthly_work_hours, WORK_HOURS),
    f.medically_frail ?? null,
    f.has_disability ?? null,
    childAny(f),
  );
  // PA approves some programs at named schools only (SNAP Handbook 514 Appendix A). This
  // offline copy never says exempt on a program: it only counts programs with no school limit
  // and leaves the rest unknown. The backend engine checks the school.
  const program = f.ce_program == null ? null : ANY_SCHOOL_PROGRAMS.includes(f.ce_program);
  if (exemption === true || f.receiving_tanf === true || program === true) return true;
  if (f.in_approved_ce_program === true && program !== false) return null;
  if (exemption === false && applies === true) return false;
  return null;
}

function studentMissing(f: Facts): string[] {
  const out = ["age", "higher_education_student"].filter((n) => val(f, n) == null);
  out.push(...["work_study", "monthly_work_hours", "medically_frail", "has_disability"].filter((n) => val(f, n) == null));
  if (f.parent_of_child_under_14 == null && !noYoungChildren(f)) out.push("parent_of_child_under_14");
  else if (f.parent_of_child_under_14 === true) {
    out.push(
      ...["child_under_6", "child_6_to_11_without_care", "single_parent_child_under_12"].filter((n) => val(f, n) == null),
    );
  }
  return out;
}

const mealPlanOk = (f: Facts): Tri => {
  if (isStudent(f) === false) return true;
  const m = f.meal_plan_meals_per_week;
  return m == null ? null : m <= MAX_MEALS;
};

const medicaidPregnant = (f: Facts): Tri => (f.pregnant === true ? true : (f.pregnant_or_postpartum ?? null));
const snapPregnant = (f: Facts): Tri => {
  if (f.pregnant != null) return f.pregnant;
  return f.pregnant_or_postpartum === false ? false : null;
};
const snapChild = (f: Facts): Tri =>
  f.parent_of_child_under_14 == null && f.parent_of_child_under_18 === false ? false : (f.parent_of_child_under_14 ?? null);
const veteran = (f: Facts): Tri => {
  if (f.va_total_disability != null) return f.va_total_disability;
  if (f.veteran === false) return false;
  if (f.veteran === true && f.has_disability === false) return false;
  return null;
};
const unfit = (f: Facts): Tri => anyTrue(f.medically_frail ?? null, f.has_disability ?? null);

const MEDICAID: Rule[] = [
  { kind: "exemption", facts: ["age"], met: (f) => ageOut(MEDICAID_AGE)(f) },
  { kind: "exemption", facts: ["parent_of_child_under_14"], met: (f) => flag("parent_of_child_under_14")(f) },
  { kind: "exemption", facts: ["caregiver_of_disabled_person"], met: (f) => flag("caregiver_of_disabled_person")(f) },
  { kind: "exemption", facts: ["pregnant_or_postpartum"], met: (f) => medicaidPregnant(f) },
  { kind: "exemption", facts: ["medically_frail", "has_disability"], met: (f) => unfit(f) },
  { kind: "exemption", facts: ["in_sud_treatment"], met: (f) => flag("in_sud_treatment")(f) },
  { kind: "exemption", facts: ["va_total_disability"], met: (f) => veteran(f) },
  { kind: "exemption", facts: ["tribal_member"], met: (f) => flag("tribal_member")(f) },
  { kind: "exemption", facts: ["recently_incarcerated"], met: (f) => flag("recently_incarcerated")(f) },
  { kind: "exemption", facts: ["former_foster_youth_under_26"], met: (f) => flag("former_foster_youth_under_26")(f) },
  { kind: "exemption", facts: ["recent_hospital_or_inpatient"], met: (f) => flag("recent_hospital_or_inpatient")(f) },
  { kind: "exemption", facts: [], met: (f, snap) => (f.programs?.includes("snap") ? snap === "compliant" : false) },
  {
    kind: "compliance",
    facts: ["monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours"],
    met: (f) => hoursAtLeast(f, WORK_HOURS),
  },
  { kind: "compliance", facts: ["monthly_earned_income"], met: (f) => atLeast(f.monthly_earned_income, INCOME_580) },
  { kind: "compliance", facts: ["enrolled_in_school", "school_enrollment_level"], met: (f) => halfTimeOrMore(f) },
];

const SNAP: Rule[] = [
  { kind: "exemption", facts: ["age"], met: (f) => ageOut(SNAP_AGE)(f) },
  { kind: "exemption", facts: ["medically_frail", "has_disability"], met: (f) => unfit(f) },
  { kind: "exemption", facts: ["parent_of_child_under_14"], met: (f) => snapChild(f) },
  { kind: "exemption", facts: ["pregnant"], met: (f) => snapPregnant(f) },
  { kind: "exemption", facts: ["tribal_member"], met: (f) => flag("tribal_member")(f) },
  { kind: "exemption", facts: ["caregiver_of_disabled_person"], met: (f) => flag("caregiver_of_disabled_person")(f) },
  { kind: "exemption", facts: ["receiving_unemployment"], met: (f) => flag("receiving_unemployment")(f) },
  { kind: "exemption", facts: ["in_sud_treatment"], met: (f) => flag("in_sud_treatment")(f) },
  {
    kind: "exemption",
    facts: ["monthly_work_hours", "monthly_earned_income"],
    met: (f) => anyTrue(atLeast(f.monthly_work_hours, SNAP_WORK30_HOURS), atLeast(f.monthly_earned_income, SNAP_WORK30_INCOME)),
  },
  { kind: "exemption", facts: ["enrolled_in_school", "school_enrollment_level"], met: (f) => halfTimeOrMore(f) },
  {
    kind: "compliance",
    facts: ["monthly_work_hours", "monthly_volunteer_hours", "monthly_job_training_hours"],
    met: (f) => hoursAtLeast(f, WORK_HOURS),
  },
  { kind: "gate", facts: [], met: (f) => studentRuleOk(f), missing: studentMissing },
  { kind: "soft_gate", facts: ["meal_plan_meals_per_week"], met: (f) => mealPlanOk(f) },
];

function status(results: [Rule, Tri][]): [Status, boolean] {
  const of = (k: Kind) => results.filter(([r]) => r.kind === k).map(([, m]) => m);
  let s: Status;
  if (of("exemption").some((m) => m === true)) s = "exempt";
  else if (of("compliance").some((m) => m === true)) s = "compliant";
  else if (results.some(([r, m]) => ["exemption", "compliance", "gate"].includes(r.kind) && m === null)) s = "needs_info";
  else s = "at_risk";
  const gates = of("gate");
  if ([...gates, ...of("soft_gate")].some((g) => g === false)) return ["at_risk", false];
  if (gates.some((g) => g === null) && (s === "exempt" || s === "compliant")) return ["needs_info", true];
  return [s, false];
}

function run(f: Facts, program: Program, snap: Status | null): { status: Status; missing: string[] } {
  const rules = program === "snap" ? SNAP : MEDICAID;
  const results = rules.map((r): [Rule, Tri] => [r, r.met(f, snap)]);
  const [st, gateOnly] = status(results);
  const missing: string[] = [];
  if (st === "needs_info") {
    for (const [rule, met] of results) {
      if (!["exemption", "compliance", "gate"].includes(rule.kind)) continue;
      if (met === null && (rule.kind === "gate" || !gateOnly)) {
        const ask = rule.missing ? rule.missing(f) : rule.facts.filter((n) => val(f, n) == null);
        for (const n of ask) if (!missing.includes(n)) missing.push(n);
      }
    }
  }
  return { status: st, missing };
}

/** Per program: the status and the facts still missing, the way the backend engine works them out. */
export function engineView(f: Facts): { program: Program; status: Status; missing: string[] }[] {
  const programs: Program[] = f.programs?.length ? f.programs : ["medicaid"];
  const snap = programs.includes("snap") ? run(f, "snap", null) : null;
  const out: { program: Program; status: Status; missing: string[] }[] = [];
  if (programs.includes("medicaid")) out.push({ program: "medicaid", ...run(f, "medicaid", snap?.status ?? null) });
  if (snap) out.push({ program: "snap", ...snap });
  return out;
}

/** Facts still missing across the programs the engine cannot decide yet. */
export function engineMissing(f: Facts): string[] {
  const out: string[] = [];
  for (const r of engineView(f)) if (r.status === "needs_info") for (const n of r.missing) if (!out.includes(n)) out.push(n);
  return out;
}
