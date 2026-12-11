"use client";

import { useEffect, useSyncExternalStore } from "react";
import type { Lang } from "./types";

// The chosen language lives in memory for the length of the page visit, shared by the app, the footer
// and the legal pages. Nothing is written to cookies or storage. A link can carry it as ?lang=es.

let current: Lang | null = null;
const listeners = new Set<() => void>();

function fromUrl(): Lang {
  if (typeof window === "undefined") return "en";
  return new URLSearchParams(window.location.search).get("lang") === "es" ? "es" : "en";
}

export function getLang(): Lang {
  current ??= fromUrl();
  return current;
}

export function setLang(lang: Lang) {
  if (lang === current) return;
  current = lang;
  listeners.forEach((l) => l());
}

function subscribe(cb: () => void) {
  listeners.add(cb);
  return () => {
    listeners.delete(cb);
  };
}

/** Current language and a setter. Renders "en" on the server, then the real value after hydration. */
export function useLang(): [Lang, (lang: Lang) => void] {
  const lang = useSyncExternalStore(subscribe, getLang, () => "en" as Lang);
  return [lang, setLang];
}

/** Keeps <html lang> in step with the chosen language, for screen readers. */
export function useHtmlLang(lang: Lang) {
  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);
}

/** Appends ?lang=es to an internal link when Spanish is chosen, so the next page opens in Spanish. */
export function withLang(href: string, lang: Lang): string {
  if (lang !== "es") return href;
  const [path, hash] = href.split("#");
  return `${path}${path.includes("?") ? "&" : "?"}lang=es${hash ? `#${hash}` : ""}`;
}
