// Every request to the CoverageKeeper API goes through request() in this file.
//
// It fails closed (issue #81). In a normal build a network error or any non-2xx answer is thrown as an
// ApiError, and the screen shows an error with a retry. Nothing is made up. The fixture data and the small
// TypeScript rules in lib/mock.ts are used only when the build sets NEXT_PUBLIC_USE_MOCKS=true (an offline
// demo), and they are loaded through one dynamic import so a normal build does not ship them at all.
import type { ExplainResponse, WhatIfResponse } from "./explain-types";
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
  ServerInfo,
} from "./types";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/$/, "");

/** True only in an offline demo build. Every screen then shows the "Offline demo" banner. */
export const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS === "true";

type OfflineDemo = typeof import("./offline-demo");

/**
 * The only way to reach the mock code. Null in a normal build.
 * next.config.ts always gives NEXT_PUBLIC_USE_MOCKS a value at build time, so the bundler turns this check into
 * a constant and leaves lib/offline-demo.ts out of a normal build. scripts/check-bundle.mjs checks that.
 */
let mockLoader: (() => Promise<OfflineDemo>) | null = null;
if (process.env.NEXT_PUBLIC_USE_MOCKS === "true") mockLoader = () => import("./offline-demo");
export const loadMocks = mockLoader;

/** `mocked` is true only in an offline demo build, where the answer came from lib/mock.ts instead of the API. */
export interface ApiResult<T> {
  data: T;
  mocked: boolean;
}

/**
 * Why a request failed.
 * - network: fetch itself failed. The server is down or unreachable, or the browser hid the answer
 *   (a 413 from a proxy with no CORS headers looks exactly like this).
 * - http: the server answered with a status outside 200-299.
 * - bad_response: the server answered 2xx but the body could not be read.
 */
export type ApiErrorKind = "network" | "http" | "bad_response";

export class ApiError extends Error {
  readonly kind: ApiErrorKind;
  readonly status?: number;
  /** The server's own `detail` text, when it sent one. */
  readonly detail?: string;

  constructor(kind: ApiErrorKind, opts: { status?: number; detail?: string } = {}) {
    super(opts.detail ?? (opts.status ? `HTTP ${opts.status}` : kind));
    this.name = "ApiError";
    this.kind = kind;
    this.status = opts.status;
    this.detail = opts.detail;
  }
}

/**
 * One request. In a normal build `mock` is never called: the result is the API's answer or a thrown ApiError.
 * In an offline demo build the network is never touched.
 */
export async function request<T>(
  path: string,
  init: RequestInit,
  parse: (res: Response) => Promise<T>,
  mock: (m: OfflineDemo) => T | Promise<T>,
): Promise<ApiResult<T>> {
  if (loadMocks) return { data: await mock(await loadMocks()), mocked: true };
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, init);
  } catch {
    throw new ApiError("network");
  }
  if (!res.ok) {
    let detail: string | undefined;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* body wasn't JSON */
    }
    throw new ApiError("http", { status: res.status, detail });
  }
  try {
    return { data: await parse(res), mocked: false };
  } catch {
    throw new ApiError("bad_response", { status: res.status });
  }
}

export const readJson = <T>(res: Response) => res.json() as Promise<T>;
export const readBlob = (res: Response) => res.blob();
export const postJson = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

/**
 * How the server is set up: which AI company it is configured for and whether it is in demo mode.
 * The upload notice uses it (lib/upload-notice.ts). There is no mock: an offline demo build resolves to null
 * and never touches the network. Fetched once per page load. A failed load is not kept.
 */
let serverInfoPromise: Promise<ServerInfo | null> | null = null;
export function getServerInfo(): Promise<ServerInfo | null> {
  if (!serverInfoPromise) {
    const attempt = request<ServerInfo | null>("/health", { method: "GET" }, readJson, () => null).then((r) => {
      const d = r.data;
      if (d !== null && (typeof d.provider !== "string" || typeof d.demo_mode !== "boolean")) {
        throw new ApiError("bad_response");
      }
      return d;
    });
    serverInfoPromise = attempt;
    attempt.catch(() => {
      if (serverInfoPromise === attempt) serverInfoPromise = null;
    });
  }
  return serverInfoPromise;
}

export function getPersonas() {
  return request<Persona[]>("/api/personas", { method: "GET" }, readJson, (m) => m.mockPersonas());
}

export function extractDocument(file: File) {
  const form = new FormData();
  form.append("file", file);
  return request<ExtractedDocument>("/api/documents/extract", { method: "POST", body: form }, readJson, (m) =>
    m.mockExtract(file),
  );
}

export function interview(req: InterviewRequest) {
  return request<InterviewResponse>("/api/interview", postJson(req), readJson, (m) => m.mockInterview(req));
}

export function evaluate(req: EvaluateRequest) {
  return request<EvaluateResponse>("/api/evaluate", postJson(req), readJson, (m) => m.mockEvaluate(req));
}

/** "What to tell DHS" script. There is no mock for it: an offline demo build resolves to null and the card stays hidden. */
export async function getScript(req: PacketRequest): Promise<ScriptResponse | null> {
  const { data } = await request<ScriptResponse | null>("/api/script", postJson(req), readJson, () => null);
  if (data !== null && !Array.isArray(data.scripts)) throw new ApiError("bad_response");
  return data;
}

/** Decision trace for the same facts as evaluate(). */
export function explain(facts: Facts) {
  return request<ExplainResponse>("/api/explain", postJson({ facts }), readJson, (m) => m.mockExplain(facts));
}

/** Re-run the rules with changed facts. */
export function whatIf(facts: Facts, changes: Record<string, unknown>) {
  return request<WhatIfResponse>("/api/whatif", postJson({ facts, changes }), readJson, (m) =>
    m.mockWhatIf(facts, changes),
  );
}

export function buildPacket(req: PacketRequest) {
  return request<Blob>("/api/packet", postJson(req), readBlob, (m) => m.mockPacket(req));
}

// Read-only, precomputed public data: fetch once per page load and share it between placements.
// A failed load is not kept, so the next call (a retry) asks the server again.
let insightsPromise: Promise<ApiResult<InsightsResponse>> | null = null;
export function getInsights() {
  if (!insightsPromise) {
    const attempt = request<InsightsResponse>("/api/insights", { method: "GET" }, readJson, (m) => m.mockInsights());
    insightsPromise = attempt;
    attempt.catch(() => {
      if (insightsPromise === attempt) insightsPromise = null;
    });
  }
  return insightsPromise;
}
