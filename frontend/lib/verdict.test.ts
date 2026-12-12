import { describe, expect, it } from "vitest";
import { statusLabels, t } from "./i18n";
import { LEGAL } from "./legal";
import { evaluateMedicaid } from "./mock";
import type { ProgramResult, RuleHit } from "./types";
import { caveatKey, leadSentences, verdictCaveats, verdictView } from "./verdict";

const hit = (rule_id: string, met: boolean | null, explanation: string, extra: Partial<RuleHit> = {}): RuleHit => ({
  rule_id,
  title: `Title of ${rule_id}`,
  met,
  explanation,
  citation_url: `https://example.org/${rule_id}`,
  evidence_needed: [],
  ...extra,
});

const result = (status: ProgramResult["status"], hits: RuleHit[], extra: Partial<ProgramResult> = {}): ProgramResult => ({
  program: "medicaid",
  status,
  hits,
  missing_facts: [],
  ...extra,
});

const HEDGE = /appear|looks|seems|\bmay\b|based on what you told us|parece|puede que|según lo que nos dijo|posible/i;

describe("verdict wording", () => {
  it("chips are short and definite in both languages", () => {
    expect(Object.values(statusLabels.en).map((s) => s.label)).toEqual([
      "Exempt",
      "Meets the rule",
      "At risk",
      "Need more info",
    ]);
    expect(Object.values(statusLabels.es).map((s) => s.label)).toEqual([
      "Exento/a",
      "Cumple la regla",
      "En riesgo",
      "Falta información",
    ]);
  });

  it("exempt and compliant copy does not hedge and does not repeat the DHS line", () => {
    for (const lang of ["en", "es"] as const) {
      const lines = [
        statusLabels[lang].exempt.label,
        statusLabels[lang].exempt.help,
        statusLabels[lang].compliant.label,
        statusLabels[lang].compliant.help,
        t(lang, "verdictExempt", { program: "Medicaid" }),
        t(lang, "verdictCompliant", { program: "SNAP" }),
      ];
      for (const line of lines) {
        expect(line).not.toMatch(HEDGE);
        expect(line).not.toMatch(/DHS/);
      }
      for (const key of ["verdictAtRisk", "whyListNote", "whyEngineNote", "decidedHelp", "footerProto"] as const) {
        expect(t(lang, key)).not.toMatch(/DHS/);
      }
    }
    expect(t("en", "verdictExempt", { program: "Medicaid" })).toBe("You are exempt from the Medicaid work rule.");
    expect(t("en", "verdictCompliant", { program: "SNAP" })).toBe("You meet the SNAP work rule.");
  });

  it("says once that DHS has the final say, and the badge says no AI made the call", () => {
    expect(t("en", "goodToKnowBody")).toBe(
      "This answer follows the written rules and what you told us. DHS makes the final decision, so keep your proof.",
    );
    expect(t("es", "goodToKnowBody")).toContain("El DHS toma la decisión final");
    expect(t("en", "decidedBadge")).toBe("Decided by the written rules, not AI");
    expect(t("es", "decidedBadge")).toBe("Lo decidieron las reglas escritas, no la IA");
  });

  it("terms say: a definite answer, not legal advice, DHS has the final say, you can appeal", () => {
    const en = JSON.stringify(LEGAL.terms.en);
    for (const phrase of [
      "definite answer under the written rules",
      "based on what you tell us",
      "not legal advice",
      "DHS makes the final decision",
      "you can appeal",
      "Legal aid can help",
    ]) {
      expect(en).toContain(phrase);
    }
    expect(en).not.toMatch(/appears to apply/);
    const es = JSON.stringify(LEGAL.terms.es);
    expect(es).toContain("toma la decisión final");
    expect(es).toContain("puede apelar");
    expect(es).not.toMatch(/parece aplicarse/);
  });
});

describe("the sentence under the chip", () => {
  it("names the deciding rule and gives its own first sentence", () => {
    const res = result("exempt", [
      hit("MA-CE-HOURS", false, "You told us about 0 hours."),
      hit("MA-EX-CAREGIVER", true, "You give regular care to a person with a disability. Caregivers like you are exempt."),
    ]);
    const view = verdictView(res);
    expect(view).toMatchObject({ kind: "exempt", reason: "You give regular care to a person with a disability." });
    expect("hit" in view && view.hit.citation_url).toBe("https://example.org/MA-EX-CAREGIVER");
  });

  it("uses a way of meeting the rule for compliant, and the age rule counts for exempt", () => {
    const ok = result("compliant", [
      hit("MA-EX-PARENT", false, "No."),
      hit("MA-CE-INCOME", true, "Your household's income is about $580 a month. That is enough."),
    ]);
    expect(verdictView(ok)).toMatchObject({ kind: "compliant", reason: "Your household's income is about $580 a month." });
    const age = result("exempt", [hit("MA-SCOPE-AGE", true, "The Medicaid work rule is only for adults 19 to 64. You are 70.")]);
    expect(verdictView(age).kind).toBe("exempt");
  });

  it("at risk names the open way to meet the rule, or the student rule that did not pass", () => {
    const risk = result("at_risk", [hit("MA-EX-PARENT", false, "No."), hit("MA-CE-HOURS", false, "You told us about 0 hours.")]);
    expect(verdictView(risk)).toMatchObject({ kind: "at_risk", hit: { rule_id: "MA-CE-HOURS" } });
    const gate = result(
      "at_risk",
      [
        hit("SNAP-CE-HOURS", true, "You work 90 hours."),
        hit("SNAP-STUDENT-MEALPLAN", false, "Your meal plan gives 14 meals a week. In Pennsylvania that stops SNAP. A smaller plan helps."),
      ],
      { program: "snap" },
    );
    expect(verdictView(gate)).toMatchObject({
      kind: "at_risk_gate",
      reason: "Your meal plan gives 14 meals a week. In Pennsylvania that stops SNAP.",
    });
  });

  it("falls back to the plain help line when no rule can be named", () => {
    expect(verdictView(result("exempt", [])).kind).toBe("plain");
    expect(verdictView(result("needs_info", [])).kind).toBe("plain");
  });

  it("keeps money, percents and abbreviations inside one sentence", () => {
    expect(leadSentences("You earn at least $217.50 a week (about $935.25 a month). People like you are exempt.")).toBe(
      "You earn at least $217.50 a week (about $935.25 a month).",
    );
    expect(leadSentences("Since H.R. 1, you are exempt. More.")).toBe("Since H.R. 1, you are exempt.");
    expect(leadSentences("One. Two. Three.", 2)).toBe("One. Two.");
    expect(leadSentences("Only one sentence.")).toBe("Only one sentence.");
  });
});

describe("uncertainty only where it is real", () => {
  it("shows a caveat only when the engine flagged the result", () => {
    expect(verdictCaveats(result("exempt", []))).toEqual([]);
    expect(verdictCaveats(result("exempt", [], { caveats: ["contested"] }))).toEqual(["contested"]);
    expect(verdictCaveats(result("exempt", [], { caveats: ["state-discretionary", "contested"] }))).toEqual([
      "contested",
      "state-discretionary",
    ]);
  });

  it("has one specific line for each unsettled status, in both languages", () => {
    expect(caveatKey("current")).toBeNull();
    expect(caveatKey(undefined)).toBeNull();
    expect(t("en", caveatKey("contested")!)).toBe(
      "This rule is being challenged in court. Check with legal aid before you rely on it. Call the PHLP Helpline at 1-800-274-3258.",
    );
    expect(t("en", caveatKey("state-discretionary")!)).toBe("Pennsylvania chooses to allow this. It can change.");
    expect(t("es", "caveatContested")).toContain("1-800-274-3258");
    expect(t("es", "caveatState")).not.toBe(t("en", "caveatState"));
  });

  it("offline demo rules flag the health exemption only when nothing settled also decides", () => {
    const base = { age: 40, monthly_work_hours: 0, monthly_earned_income: 0 };
    expect(evaluateMedicaid({ ...base, medically_frail: true }).caveats).toEqual(["contested"]);
    expect(evaluateMedicaid({ ...base, medically_frail: true, caregiver_of_disabled_person: true }).caveats).toEqual([]);
    expect(evaluateMedicaid({ ...base, caregiver_of_disabled_person: true }).caveats).toEqual([]);
  });
});
