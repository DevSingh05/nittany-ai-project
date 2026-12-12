import { describe, expect, it } from "vitest";
import { confirmPending, nextPending, pendingKey } from "./facts";
import { t } from "./i18n";
import type { Facts, PendingFact } from "./types";

const hours: PendingFact = { field: "monthly_work_hours", value: 120, reason: "not_in_messages" };
const care: PendingFact = { field: "caregiver_of_disabled_person", value: true, reason: "answer_unclear" };

describe("held facts from the live interviewer", () => {
  it("are not facts until the person says yes", () => {
    const facts: Facts = { age: 30 };
    expect(nextPending([], [hours], facts, new Set())).toEqual([hours]);
    expect(facts.monthly_work_hours).toBeUndefined();
    expect(confirmPending(facts, hours)).toEqual({ age: 30, monthly_work_hours: 120 });
  });

  it("keeps a confirmed no or zero", () => {
    expect(confirmPending({ age: 30 }, { ...care, value: false }).caregiver_of_disabled_person).toBe(false);
    expect(confirmPending(null, { ...hours, value: 0 }).monthly_work_hours).toBe(0);
  });

  it("keeps waiting ones, and a newer proposal for the same fact replaces the older", () => {
    const newer = { ...hours, value: 90 };
    expect(nextPending([hours, care], [newer], {}, new Set())).toEqual([care, newer]);
    expect(nextPending([hours], undefined, {}, new Set())).toEqual([hours]);
  });

  it("never asks again after a no, and drops what the facts now hold", () => {
    expect(nextPending([], [hours, care], {}, new Set([pendingKey(hours)]))).toEqual([care]);
    expect(nextPending([hours], [], { monthly_work_hours: 120 }, new Set())).toEqual([]);
  });

  it("has the confirm row in English and Spanish", () => {
    expect(t("en", "pendingTitle")).toBe("Did we get this right?");
    expect(t("es", "pendingTitle")).toBe("¿Entendimos bien?");
    for (const key of ["pendingHelp", "pendingYes", "pendingNo", "pendingSaved", "pendingRemoved"] as const) {
      expect(t("es", key)).not.toBe(t("en", key));
    }
  });
});
