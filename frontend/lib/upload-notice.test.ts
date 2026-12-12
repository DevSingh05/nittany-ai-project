// The upload notice must match how the server is set up (issue #86): name the AI company in live mode,
// say that nothing reaches an AI company in demo mode, and never say the documents are simply "gone".
import { describe, expect, it } from "vitest";
import { uploadNotice } from "./upload-notice";
import type { ServerInfo } from "./types";

const info = (over: Partial<ServerInfo>): ServerInfo => ({
  status: "ok",
  provider: "anthropic",
  key_set: true,
  demo_mode: false,
  rules_version: "test",
  ...over,
});

describe("upload notice", () => {
  it("names Anthropic and links its data terms when the server uses Claude", () => {
    const n = uploadNotice("en", info({ provider: "anthropic" }), false);
    expect(n.kind).toBe("live");
    expect(n.paragraphs).toHaveLength(1);
    expect(n.paragraphs[0]).toContain("sends them to Anthropic");
    expect(n.paragraphs[0]).toContain("Anthropic keeps them for a limited time under its own terms");
    expect(n.paragraphs[0]).not.toContain("{provider}");
    expect(n.terms?.href).toMatch(/^https:\/\/privacy\.claude\.com\//);
  });

  it("names Google and adds the free plan warning when the server uses Gemini", () => {
    const n = uploadNotice("en", info({ provider: "gemini" }), false);
    expect(n.kind).toBe("live");
    expect(n.paragraphs[0]).toContain("sends them to Google");
    expect(n.paragraphs[1]).toContain("free plan");
    expect(n.paragraphs[1]).toContain("made-up sample documents");
    expect(n.terms?.href).toBe("https://aistudio.google.com/docs/terms");
  });

  it("says nothing goes to an AI company in demo mode, whatever provider is configured", () => {
    for (const provider of ["anthropic", "gemini"]) {
      const n = uploadNotice("en", info({ provider, demo_mode: true }), false);
      expect(n.kind).toBe("demo");
      expect(n.paragraphs.join(" ")).toContain("not sent to any AI company");
      expect(n.paragraphs.join(" ")).not.toMatch(/Anthropic|Google/);
      expect(n.terms).toBeUndefined();
    }
  });

  it("does not claim demo mode or name one company before the server has answered", () => {
    const n = uploadNotice("en", null, false);
    expect(n.kind).toBe("unknown");
    expect(n.paragraphs[0]).toContain("may send them to an AI company (Anthropic or Google)");
    expect(n.terms).toBeUndefined();
    expect(uploadNotice("en", info({ provider: "something-new" }), false).kind).toBe("unknown");
  });

  it("says files stay on the device in an offline demo build", () => {
    const n = uploadNotice("en", null, true);
    expect(n.kind).toBe("offline");
    expect(n.paragraphs[0]).toContain("stay on this device");
  });

  it("never says the documents are gone when the page closes, in either language", () => {
    const cases = [
      uploadNotice("en", info({}), false),
      uploadNotice("en", info({ provider: "gemini" }), false),
      uploadNotice("en", null, false),
      uploadNotice("es", info({}), false),
      uploadNotice("es", info({ provider: "gemini" }), false),
      uploadNotice("es", null, false),
    ];
    for (const n of cases) {
      const text = n.paragraphs.join(" ");
      expect(text).not.toMatch(/they're gone|se borran/);
      expect(text).toMatch(/limited time|tiempo limitado/);
    }
  });

  it("has Spanish for every case", () => {
    expect(uploadNotice("es", info({}), false).paragraphs[0]).toContain("los envía a Anthropic");
    expect(uploadNotice("es", info({ demo_mode: true }), false).paragraphs[0]).toContain("modo de demostración");
    expect(uploadNotice("es", null, true).paragraphs[0]).toContain("sin conexión");
  });
});
