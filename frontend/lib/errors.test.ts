import { describe, expect, it } from "vitest";
import { ApiError } from "./api";
import { errorMessage } from "./errors";
import { t } from "./i18n";

describe("errorMessage", () => {
  it("says the photo may be too large when an upload hits a 413 or a network failure", () => {
    for (const lang of ["en", "es"] as const) {
      const expected = t(lang, "uploadTooLarge");
      expect(errorMessage(lang, new ApiError("network"), "upload")).toBe(expected);
      expect(errorMessage(lang, new ApiError("http", { status: 413 }), "upload")).toBe(expected);
      expect(errorMessage(lang, new ApiError("http", { status: 413, detail: "File is too large (max 20 MB)." }), "upload")).toBe(expected);
    }
    expect(t("en", "uploadTooLarge")).toMatch(/too large/);
    expect(t("en", "uploadTooLarge")).toMatch(/smaller photo/);
    expect(t("es", "uploadTooLarge")).toMatch(/foto más pequeña/);
  });

  it("uses plain words for the other failures", () => {
    expect(errorMessage("en", new ApiError("network"))).toBe(t("en", "networkError"));
    expect(errorMessage("en", new ApiError("http", { status: 503 }))).toBe(t("en", "serverError"));
    expect(errorMessage("en", new ApiError("bad_response", { status: 200 }))).toBe(t("en", "serverError"));
    expect(errorMessage("en", new ApiError("http", { status: 415, detail: "Upload a PNG, JPG, WEBP image or a PDF." }), "upload")).toBe(
      `${t("en", "genericError")} (Upload a PNG, JPG, WEBP image or a PDF.)`,
    );
    expect(errorMessage("es", new ApiError("http", { status: 404 }))).toBe(t("es", "genericError"));
    expect(errorMessage("en", new Error("anything else"))).toBe(t("en", "genericError"));
  });
});
