import type { ExplainResponse, WhatIfResponse } from "./explain-types";
import { mockExplain, mockWhatIf } from "./mock-explain";
import { mockEvaluate, mockExtract, mockInsights, mockInterview, mockPacket, mockPersonas } from "./mock";
import type {
  EvaluateRequest,
  EvaluateResponse,
  Facts,
  ExtractedDocument,
  InsightsResponse,
  InterviewRequest,
  InterviewResponse,
  PacketRequest,
  Persona,
  ScriptResponse,
} from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");
export const MOCKS_FORCED = process.env.NEXT_PUBLIC_USE_MOCKS === "true";

/** `mocked` is true when the answer came from lib/mock.ts instead of the API. */
export interface ApiResult<T> {
  data: T;
  mocked: boolean;
}

export class ApiError extends Error {
  constructor(
    message: string,
    public status?: number,
  ) {
    super(message);
  }
}

// 501 = endpoint not built yet; 404 = route missing. Both mean "fall back to demo data".
const FALLBACK_STATUSES = new Set([404, 501]);

async function call<T>(
  path: string,
  init: RequestInit,
  parse: (res: Response) => Promise<T>,
  mock: () => Promise<T>,
): Promise<ApiResult<T>> {
  if (MOCKS_FORCED) return { data: await mock(), mocked: true };
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, init);
  } catch {
    // Network error: the API isn't running or can't be reached.
    return { data: await mock(), mocked: true };
  }
  if (FALLBACK_STATUSES.has(res.status)) return { data: await mock(), mocked: true };
  if (!res.ok) {
    let detail = `${res.status}`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* body wasn't JSON */
    }
    throw new ApiError(detail, res.status);
  }
  return { data: await parse(res), mocked: false };
}

const json = <T>(res: Response) => res.json() as Promise<T>;
const post = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export function getPersonas() {
  return call<Persona[]>("/api/personas", { method: "GET" }, json, mockPersonas);
}

export function extractDocument(file: File) {
  const form = new FormData();
  form.append("file", file);
  return call<ExtractedDocument>(
    "/api/documents/extract",
    { method: "POST", body: form },
    json,
    () => mockExtract(file),
  );
}

export function interview(req: InterviewRequest) {
  return call<InterviewResponse>("/api/interview", post(req), json, () => mockInterview(req));
}

export function evaluate(req: EvaluateRequest) {
  return call<EvaluateResponse>("/api/evaluate", post(req), json, () => mockEvaluate(req));
}

/** "What to tell DHS" script. No mock: on any failure this resolves to null and the card stays hidden. */
export async function getScript(req: PacketRequest): Promise<ScriptResponse | null> {
  if (MOCKS_FORCED) return null;
  try {
    const res = await fetch(`${API_URL}/api/script`, post(req));
    if (!res.ok) return null;
    const data = (await res.json()) as ScriptResponse;
    return Array.isArray(data?.scripts) ? data : null;
  } catch {
    return null;
  }
}

/** Decision trace for the same facts as evaluate(). Falls back to the offline mock when the API is unreachable. */
export function explain(facts: Facts) {
  return call<ExplainResponse>("/api/explain", post({ facts }), json, () => mockExplain(facts));
}

/** Re-run the rules with changed facts. Falls back to the offline mock when the API is unreachable. */
export function whatIf(facts: Facts, changes: Record<string, unknown>) {
  return call<WhatIfResponse>("/api/whatif", post({ facts, changes }), json, () => mockWhatIf(facts, changes));
}

export function buildPacket(req: PacketRequest) {
  return call<Blob>("/api/packet", post(req), (res) => res.blob(), () => mockPacket(req));
}

// Read-only, precomputed public data: fetch once per page load and share it between placements.
// Any failure (e.g. 503 when the backend hasn't built the data) falls back to the same numbers in lib/mock.ts.
let insightsPromise: Promise<ApiResult<InsightsResponse>> | null = null;
export function getInsights() {
  insightsPromise ??= call<InsightsResponse>("/api/insights", { method: "GET" }, json, mockInsights).catch(async () => ({
    data: await mockInsights(),
    mocked: true,
  }));
  return insightsPromise;
}
