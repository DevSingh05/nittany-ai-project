// The notice above the upload box: where a document goes, in words that match how this server is set up.
//
// The server says how it is set up at GET /health (backend/app/main.py): `provider` is the AI company it is
// configured for ("anthropic" or "gemini") and `demo_mode` is true when it calls no model at all
// (backend/app/ai/extract.py returns before any provider call in demo mode).
//
// We name the company and link its own data terms. We do not print a number of days: the companies can
// change it. The terms we read, with the date we read them, are in docs/product/data-map.md.
import { t, type MessageKey } from "./i18n";
import type { Lang, ServerInfo } from "./types";

export const PROVIDERS: Record<string, { name: string; termsUrl: string }> = {
  anthropic: {
    name: "Anthropic",
    termsUrl: "https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data",
  },
  gemini: { name: "Google", termsUrl: "https://aistudio.google.com/docs/terms" },
};

export interface UploadNotice {
  /** Which case this is. "unknown" until /health answers, and when it fails. */
  kind: "offline" | "demo" | "live" | "unknown";
  /** One or two short paragraphs. */
  paragraphs: string[];
  /** The AI company's own page about what it keeps, when we know which company it is. */
  terms?: { label: string; href: string };
}

/**
 * @param info What /health returned, or null while it loads or if it failed.
 * @param offline True in an offline demo build, where no request leaves the browser (lib/api.ts).
 */
export function uploadNotice(lang: Lang, info: ServerInfo | null, offline: boolean): UploadNotice {
  const say = (key: MessageKey, vars?: Record<string, string>) => t(lang, key, vars);
  if (offline) return { kind: "offline", paragraphs: [say("consentOffline")] };
  if (!info) return { kind: "unknown", paragraphs: [say("consentUnknown")] };
  if (info.demo_mode) return { kind: "demo", paragraphs: [say("consentDemo")] };
  const provider = PROVIDERS[info.provider];
  // A provider this page does not know: say what we do know and name no one.
  if (!provider) return { kind: "unknown", paragraphs: [say("consentUnknown")] };
  const paragraphs = [say("consentLive", { provider: provider.name })];
  // The server cannot tell a free Gemini key from a paid one, so the warning shows for every Gemini server.
  if (info.provider === "gemini") paragraphs.push(say("consentGeminiFree"));
  return {
    kind: "live",
    paragraphs,
    terms: { label: say("consentProviderTerms", { provider: provider.name }), href: provider.termsUrl },
  };
}
