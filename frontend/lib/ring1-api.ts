import { postJson, readJson, request } from "./api";
import type { RollupRequest, RollupResponse } from "./ring1-rollup";

/**
 * Monthly totals from the server. Fails closed like lib/api.ts: the offline twin in lib/ring1-rollup-mock.ts
 * runs only in an offline demo build (NEXT_PUBLIC_USE_MOCKS=true).
 */
export function rollup(req: RollupRequest) {
  return request<RollupResponse>("/api/rollup", postJson(req), readJson, (m) => m.rollupLocal(req));
}

/** Save a Blob through a temporary link. Nothing is uploaded. */
export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
