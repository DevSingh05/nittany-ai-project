// What to say under a status chip: which rule to name, its own reason, and any caveat.
// Wording only. The status and every rule result come from the rules engine and are not changed here.
import type { Program, ProgramResult, RuleHit, SourceStatus } from "./types";

/** Short program names for a sentence: "the Medicaid work rule", "the SNAP work rule". */
export const PROGRAM_SHORT: Record<Program, string> = { medicaid: "Medicaid", snap: "SNAP" };

/** The first `n` sentences of a rule explanation. A new sentence starts after . ! or ? and a capital letter. */
export function leadSentences(text: string, n = 1): string {
  const trimmed = text.trim();
  const breaks = /[.!?]\s+(?=[A-Z])/g;
  let count = 0;
  let match: RegExpExecArray | null;
  while ((match = breaks.exec(trimmed)) !== null) {
    count += 1;
    if (count === n) return trimmed.slice(0, match.index + 1);
  }
  return trimmed;
}

export type VerdictView =
  // A rule decided it: say the answer, then the rule's reason, with the link to its source.
  | { kind: "exempt" | "compliant"; hit: RuleHit; reason: string }
  // At risk because a rule that must pass did not (the SNAP college student rules).
  | { kind: "at_risk_gate"; hit: RuleHit; reason: string }
  // At risk or not known yet: name the way of meeting the rule that is still open.
  | { kind: "at_risk" | "needs_info"; hit: RuleHit }
  // No single rule to name: the caller shows the status's short help sentence.
  | { kind: "plain" };

export function verdictView(result: ProgramResult): VerdictView {
  const met = result.hits.filter((h) => h.met === true);
  if (result.status === "exempt" || result.status === "compliant") {
    const wanted = result.status === "exempt" ? /-(EX|SCOPE)-/ : /-CE-/;
    const hit = met.find((h) => wanted.test(h.rule_id));
    return hit ? { kind: result.status, hit, reason: leadSentences(hit.explanation) } : { kind: "plain" };
  }
  if (result.status === "at_risk") {
    const gate = result.hits.find((h) => h.met === false && h.rule_id.startsWith("SNAP-STUDENT-"));
    if (gate) return { kind: "at_risk_gate", hit: gate, reason: leadSentences(gate.explanation, 2) };
  }
  const open = result.hits.find((h) => h.met !== true && h.rule_id.includes("-CE-"));
  return open ? { kind: result.status, hit: open } : { kind: "plain" };
}

const UNSETTLED: SourceStatus[] = ["contested", "state-discretionary"];

/** The unsettled source statuses to flag under a result. The rules engine sets them. */
export function verdictCaveats(result: ProgramResult): SourceStatus[] {
  return UNSETTLED.filter((s) => (result.caveats ?? []).includes(s));
}

/** The i18n key of the one line shown for an unsettled source, or null for a settled one. */
export function caveatKey(status: SourceStatus | undefined): "caveatContested" | "caveatState" | null {
  if (status === "contested") return "caveatContested";
  if (status === "state-discretionary") return "caveatState";
  return null;
}
