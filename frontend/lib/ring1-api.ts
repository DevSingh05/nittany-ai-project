import { API_URL, ApiError, MOCKS_FORCED, type ApiResult } from "./api";
import { rollupLocal, type RollupRequest, type RollupResponse } from "./ring1-rollup";

/**
 * Same fallback rule as lib/api.ts: use the server, and use the offline twin when mocks are forced,
 * the server cannot be reached, or the route is missing (404 or 501).
 */
export async function rollup(req: RollupRequest): Promise<ApiResult<RollupResponse>> {
  const local = () => ({ data: rollupLocal(req), mocked: true });
  if (MOCKS_FORCED) return local();
  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/rollup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
  } catch {
    return local();
  }
  if (res.status === 404 || res.status === 501) return local();
  if (!res.ok) {
    let detail = `${res.status}`;
    try {
      const body = await res.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      /* body was not JSON */
    }
    throw new ApiError(detail, res.status);
  }
  return { data: (await res.json()) as RollupResponse, mocked: false };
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
