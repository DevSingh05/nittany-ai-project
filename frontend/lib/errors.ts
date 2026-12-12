// Turns a failed request into one plain sentence for the person. Used by every screen that shows an error.
import { ApiError } from "./api";
import { t } from "./i18n";
import type { Lang } from "./types";

/** "upload" is a photo or PDF being sent; everything else is "request". */
export type ErrorContext = "upload" | "request";

export function errorMessage(lang: Lang, e: unknown, context: ErrorContext = "request"): string {
  if (!(e instanceof ApiError)) return t(lang, "genericError");
  // A photo over the host's body limit comes back as a 413, or as a plain network failure when the
  // host's 413 carries no CORS headers. Either way the most useful thing to say is "try a smaller photo".
  if (context === "upload" && (e.kind === "network" || e.status === 413)) return t(lang, "uploadTooLarge");
  if (e.kind === "network") return t(lang, "networkError");
  if (e.kind === "bad_response" || (e.status ?? 0) >= 500) return t(lang, "serverError");
  return e.detail ? `${t(lang, "genericError")} (${e.detail})` : t(lang, "genericError");
}
