// The state policy pack panel: metadata about the rules, never about a person.
import { readJson, request } from "./api";
import type { Lang } from "./types";

export interface PackMetadata {
  state: string;
  state_name: string;
  as_of: string; // ISO date
  pack_version: string;
  programs: string[];
  field_count: number;
  verified_count: number;
  all_verified: boolean;
  unverified_fields: string[];
  fields: { path: string; verified: boolean; source_url: string }[];
  sources: { id: string; title: string; url: string }[];
}

let packPromise: Promise<PackMetadata | null> | null = null;

/**
 * Fetched once per page load. Rejects with an ApiError when the load fails, and a failed load is not kept,
 * so the next call (a retry) asks the server again. There is no mock: an offline demo build resolves to null.
 */
export function getPolicyPack(): Promise<PackMetadata | null> {
  if (!packPromise) {
    const attempt = request<PackMetadata | null>("/api/policy-pack", { method: "GET" }, readJson, () => null).then(
      (r) => r.data,
    );
    packPromise = attempt;
    attempt.catch(() => {
      if (packPromise === attempt) packPromise = null;
    });
  }
  return packPromise;
}

const en = {
  title: "Policy pack",
  summary: "{state}, as of {date}: {verified} of {total} fields verified",
  intro:
    "The numbers, dates and sources behind the rules for this state. Rules for each exemption live in tested code, and this pack holds the figures they use.",
  asOf: "As of",
  verified: "Verified",
  unverified: "Not verified yet",
  programs: "Programs",
  sources: "Sources",
  fields: "Fields",
  opensNewTab: "(opens in a new tab)",
  addState:
    "Adding another state requires sourced and tested rules, not just a file. A state pack with an unverified field never gives a final answer.",
  loading: "Loading the policy pack",
  unverifiedNoticeTitle: "Some rule numbers are not verified yet",
  unverifiedNotice:
    "This answer is not final because these figures in the state pack are not verified: {fields}. Please confirm with your County Assistance Office.",
} as const;

export type PackKey = keyof typeof en;

const es: Record<PackKey, string> = {
  title: "Paquete de políticas",
  summary: "{state}, al {date}: {verified} de {total} campos verificados",
  intro:
    "Los números, las fechas y las fuentes detrás de las reglas de este estado. La lógica de cada exención está en código probado, y este paquete guarda las cifras que usa.",
  asOf: "Al",
  verified: "Verificado",
  unverified: "Aún sin verificar",
  programs: "Programas",
  sources: "Fuentes",
  fields: "Campos",
  opensNewTab: "(se abre en una pestaña nueva)",
  addState:
    "Agregar otro estado requiere reglas con fuentes y probadas, no solo un archivo. Un paquete con un campo sin verificar nunca da una respuesta final.",
  loading: "Cargando el paquete de políticas",
  unverifiedNoticeTitle: "Algunos números de las reglas aún no están verificados",
  unverifiedNotice:
    "Esta respuesta no es final porque estas cifras del paquete del estado no están verificadas: {fields}. Confirme con su Oficina de Asistencia del Condado.",
};

const dict: Record<Lang, Record<PackKey, string>> = { en, es };

export function pt(lang: Lang, key: PackKey, vars?: Record<string, string | number>): string {
  let s = dict[lang][key];
  for (const [k, v] of Object.entries(vars ?? {})) s = s.replaceAll(`{${k}}`, String(v));
  return s;
}
