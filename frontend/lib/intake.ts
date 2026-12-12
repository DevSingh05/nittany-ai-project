// Intake mode for partner sites (a campus advocacy office, a food bank, a clinic).
// Everything here is driven by URL query parameters and is validated, then shown as plain text.
// Nothing is stored, counted or sent anywhere. The partner site sees nothing.

import type { Lang } from "./types";

export type IntakeTrack = "student" | "general";

export interface IntakeParams {
  /** Partner name to show, or "" when none was given or it did not pass validation. */
  site: string;
  lang: Lang;
  track: IntakeTrack;
}

export const SITE_MAX = 60;

/**
 * Keep letters (any language), digits, spaces and a few name punctuation marks. Everything else is
 * dropped, including < > " & = / : @ # and control characters, so a name can never carry markup or a
 * link. Whitespace is collapsed and the result is cut to SITE_MAX characters.
 */
export function cleanSiteName(raw: string | null | undefined): string {
  if (!raw) return "";
  // Markup, braces, backslashes, control characters and anything link-like: reject the whole name
  // rather than show a mangled one.
  if (/[<>{}\\\u0000-\u001f\u007f]|https?:|www\./i.test(raw)) return "";
  return raw
    .normalize("NFC")
    .replace(/[^\p{L}\p{N}\p{M} .,'’()-]/gu, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, SITE_MAX)
    .trim();
}

export function parseIntakeParams(search: string): IntakeParams {
  const q = new URLSearchParams(search);
  const lang = q.get("lang") === "es" ? "es" : "en";
  const track = q.get("track") === "student" ? "student" : "general";
  return { site: cleanSiteName(q.get("site")), lang, track };
}

/** The link a poster's QR code opens. `origin` is where the app is hosted, without a path. */
export function buildIntakeUrl(origin: string, p: IntakeParams): string {
  const q = new URLSearchParams();
  if (p.site) q.set("site", p.site);
  q.set("lang", p.lang);
  q.set("track", p.track);
  return `${origin.replace(/\/+$/, "")}/intake?${q.toString()}`;
}

/** Accept only an http(s) origin. Returns "" for anything else. */
export function cleanOrigin(raw: string): string {
  try {
    const u = new URL(raw.trim());
    return u.protocol === "https:" || u.protocol === "http:" ? u.origin : "";
  } catch {
    return "";
  }
}

// ---------- kiosk timing ----------

/** Seconds with no touch, key or pointer activity before the screen clears. */
export const IDLE_SECONDS = 180;
/** Shorter limit once the result screen is showing, so the next person is not left looking at it. */
export const RESULT_IDLE_SECONDS = 90;
/** In the last seconds the countdown turns into a warning with a "Still here" button. */
export const WARN_SECONDS = 30;

// ---------- copy ----------

const en = {
  eyebrowAt: "Offered by {site}",
  eyebrowDefault: "Free benefits check",
  title: "Check your Medicaid and SNAP work rules",
  introGeneral:
    "Find out if Pennsylvania's new work rules affect your Medicaid or SNAP, and build your proof if they do. It takes a few minutes.",
  introStudent:
    "Students have special SNAP rules. Find out if the new work rules affect your Medicaid or SNAP, and build your proof if they do.",
  start: "Start",
  privacyTitle: "Private on this screen",
  privacy1: "{who} sees nothing you enter.",
  privacy2: "Nothing is stored. There are no accounts and no tracking.",
  privacy3: "Your answers stay in this browser tab. They are erased when you finish or after a few minutes of no activity.",
  privacy4: "Photos you add are read by our server to fill in your answers. CoverageKeeper does not save them.",
  staffFallback: "The staff here",
  langLabel: "Language",
  notGov: "CoverageKeeper is a student project. It is not a government website and is not part of PA DHS.",
  kioskIdle: "This screen clears in {time} if no one touches it.",
  kioskResult: "Results clear in {time}. Download or print your packet first.",
  kioskWarn: "Still here? This screen clears in {time}.",
  kioskStillHere: "I am still here",
  kioskClearNow: "Clear this screen now",
  kioskTimerLabel: "Time before this screen clears",
  kioskCleared: "The screen was cleared for the next person.",
  // poster
  posterSetup: "Make a poster",
  posterSetupIntro: "Fill in the details, then print this page. The code is made in your browser. Nothing is sent or saved.",
  fieldSite: "Site name",
  fieldSiteHelp: "You can skip this. Use only letters, numbers and simple marks like commas. Up to {max} characters.",
  fieldLang: "Language people see first",
  fieldTrack: "Who is it for",
  trackGeneral: "General",
  trackStudent: "Students",
  fieldOrigin: "Web address of this app",
  fieldOriginHelp: "Starts with https. Change it if the app is hosted somewhere else.",
  print: "Print the poster",
  posterTitle: "Check your Medicaid and SNAP work rules",
  posterScan: "Scan with your phone camera",
  posterNoPhone: "No phone? Ask the staff here to open this link on a screen.",
  posterPrivacy: "We see nothing. Nothing is stored. No accounts, no tracking.",
  posterAt: "At {site}",
  posterAlt: "QR code that opens CoverageKeeper at this location",
  posterBadOrigin: "Enter a web address that starts with https to make the code.",
  posterTooLong: "That link is too long for the code. Shorten the site name.",
  linkLabel: "Link in the code",
} as const;

export type IntakeKey = keyof typeof en;

const es: Record<IntakeKey, string> = {
  eyebrowAt: "Ofrecido por {site}",
  eyebrowDefault: "Revisión gratuita de beneficios",
  title: "Revise las reglas de trabajo de su Medicaid y SNAP",
  introGeneral:
    "Averigüe si las nuevas reglas de trabajo de Pensilvania afectan su Medicaid o SNAP, y arme su comprobante si es así. Toma unos minutos.",
  introStudent:
    "Los estudiantes tienen reglas especiales de SNAP. Averigüe si las nuevas reglas de trabajo afectan su Medicaid o SNAP, y arme su comprobante si es así.",
  start: "Empezar",
  privacyTitle: "Privado en esta pantalla",
  privacy1: "{who} no ve nada de lo que usted escribe.",
  privacy2: "No se guarda nada. No hay cuentas ni rastreo.",
  privacy3:
    "Sus respuestas se quedan en esta pestaña del navegador. Se borran cuando termina o tras unos minutos sin actividad.",
  privacy4: "Nuestro servidor lee las fotos que agrega para llenar sus respuestas. CoverageKeeper no las guarda.",
  staffFallback: "El personal de aquí",
  langLabel: "Idioma",
  notGov: "CoverageKeeper es un proyecto estudiantil. No es un sitio del gobierno ni forma parte de PA DHS.",
  kioskIdle: "Esta pantalla se borra en {time} si nadie la toca.",
  kioskResult: "Los resultados se borran en {time}. Primero descargue o imprima su paquete.",
  kioskWarn: "¿Sigue aquí? Esta pantalla se borra en {time}.",
  kioskStillHere: "Sigo aquí",
  kioskClearNow: "Borrar esta pantalla ahora",
  kioskTimerLabel: "Tiempo antes de que se borre esta pantalla",
  kioskCleared: "La pantalla se borró para la siguiente persona.",
  posterSetup: "Hacer un cartel",
  posterSetupIntro:
    "Llene los datos y luego imprima esta página. El código se crea en su navegador. No se envía ni se guarda nada.",
  fieldSite: "Nombre del lugar",
  fieldSiteHelp: "Puede saltar esto. Use solo letras, números y signos simples como comas. Hasta {max} letras o signos.",
  fieldLang: "Idioma que se ve primero",
  fieldTrack: "Para quién es",
  trackGeneral: "General",
  trackStudent: "Estudiantes",
  fieldOrigin: "Dirección web de esta aplicación",
  fieldOriginHelp: "Empieza con https. Cámbiela si la aplicación está en otro lugar.",
  print: "Imprimir el cartel",
  posterTitle: "Revise las reglas de trabajo de su Medicaid y SNAP",
  posterScan: "Escanee con la cámara de su teléfono",
  posterNoPhone: "¿Sin teléfono? Pida al personal que abra este enlace en una pantalla.",
  posterPrivacy: "No vemos nada. No se guarda nada. Sin cuentas ni rastreo.",
  posterAt: "En {site}",
  posterAlt: "Código QR que abre CoverageKeeper en este lugar",
  posterBadOrigin: "Escriba una dirección web que empiece con https para crear el código.",
  posterTooLong: "Ese enlace es muy largo para el código. Acorte el nombre del lugar.",
  linkLabel: "Enlace del código",
};

const dict: Record<Lang, Record<IntakeKey, string>> = { en, es };

export function it(lang: Lang, key: IntakeKey, vars?: Record<string, string | number>): string {
  let s = dict[lang][key];
  for (const [k, v] of Object.entries(vars ?? {})) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}

export function formatClock(totalSeconds: number): string {
  const s = Math.max(0, Math.ceil(totalSeconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
