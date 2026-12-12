// Client for the next-step drafts: POST /api/appeal, /api/clinician-letter, /api/bundle and the
// matching /preview routes. Fails closed like lib/api.ts: lib/ring2-mock.ts is used only in an offline demo build.
import { postJson, readBlob, readJson, request } from "./api";
import type { ExtractedDocument, Facts, Lang, ProgramResult } from "./types";

export type SectionKey = "summary" | "rules" | "checklist" | "documents" | "appeal" | "clinician";
export const SECTION_KEYS: SectionKey[] = ["summary", "rules", "checklist", "documents", "appeal", "clinician"];

export interface DraftRequest {
  facts: Facts;
  results: ProgramResult[];
  documents: ExtractedDocument[];
  lang: Lang;
}

export interface BundleRequest extends DraftRequest {
  name?: string | null;
  include: SectionKey[];
  /** Indexes into `documents`. null means all of them. */
  document_indexes: number[] | null;
  redact: boolean;
}

export type DraftBlock = [kind: string, text: string];

export interface DraftPreview {
  filename: string;
  size_bytes: number;
  pages: number;
  suggested: boolean;
  deadline: string | null;
  blocks: DraftBlock[];
  included: string[];
  left_out: string[];
}

export type DraftKind = "appeal" | "clinician-letter";

const send = <T>(path: string, body: unknown, parse: (res: Response) => Promise<T>, mock: Parameters<typeof request<T>>[3]) =>
  request<T>(path, postJson(body), parse, mock);

export function previewDraft(kind: DraftKind, req: DraftRequest) {
  return send<DraftPreview>(`/api/${kind}/preview`, req, readJson, async (m) => (await m.mockDraft(kind, req)).preview);
}

export function downloadDraft(kind: DraftKind, req: DraftRequest) {
  return send<Blob>(`/api/${kind}`, req, readBlob, async (m) => (await m.mockDraft(kind, req)).pdf);
}

export function previewBundle(req: BundleRequest) {
  return send<DraftPreview>("/api/bundle/preview", req, readJson, async (m) => (await m.mockBundle(req)).preview);
}

export function downloadBundle(req: BundleRequest) {
  return send<Blob>("/api/bundle", req, readBlob, async (m) => (await m.mockBundle(req)).pdf);
}
