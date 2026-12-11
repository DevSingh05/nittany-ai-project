// Client for the next-step drafts: POST /api/appeal, /api/clinician-letter, /api/bundle and the
// matching /preview routes. Falls back to lib/ring2-mock.ts when the API is missing or offline.
import { API_URL, ApiError, MOCKS_FORCED, type ApiResult } from "./api";
import { mockBundle, mockDraft } from "./ring2-mock";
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

async function send<T>(
  path: string,
  body: unknown,
  parse: (res: Response) => Promise<T>,
  mock: () => Promise<T>,
): Promise<ApiResult<T>> {
  if (MOCKS_FORCED) return { data: await mock(), mocked: true };
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    return { data: await mock(), mocked: true };
  }
  if (res.status === 404 || res.status === 501) return { data: await mock(), mocked: true };
  if (!res.ok) throw new ApiError(`${res.status}`, res.status);
  return { data: await parse(res), mocked: false };
}

const json = <T>(res: Response) => res.json() as Promise<T>;
const blob = (res: Response) => res.blob();

export function previewDraft(kind: DraftKind, req: DraftRequest) {
  return send<DraftPreview>(`/api/${kind}/preview`, req, json, async () => (await mockDraft(kind, req)).preview);
}

export function downloadDraft(kind: DraftKind, req: DraftRequest) {
  return send<Blob>(`/api/${kind}`, req, blob, async () => (await mockDraft(kind, req)).pdf);
}

export function previewBundle(req: BundleRequest) {
  return send<DraftPreview>("/api/bundle/preview", req, json, async () => (await mockBundle(req)).preview);
}

export function downloadBundle(req: BundleRequest) {
  return send<Blob>("/api/bundle", req, blob, async () => (await mockBundle(req)).pdf);
}
