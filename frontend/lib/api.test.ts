// Proves the fail-closed property from issue #81:
//   (a) in a normal build a failed request rejects with a typed ApiError and no mock code is loaded or called;
//   (b) with NEXT_PUBLIC_USE_MOCKS=true the mocks answer and the network is never touched;
//   (c) no file outside the mock files can reach the mock code except through the one gated import in lib/api.ts.
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Facts, ProgramResult } from "./types";

const facts: Facts = { programs: ["medicaid", "snap"], age: 30, monthly_work_hours: 100 };
const results: ProgramResult[] = [];
const draftReq = { facts, results, documents: [], lang: "en" as const };
const bundleReq = { ...draftReq, include: ["summary" as const], document_indexes: null, redact: false };
const packetReq = { facts, results, documents: [], lang: "en" as const, name: null };

const MOCK_NAMES = [
  "mockEvaluate",
  "mockExtract",
  "mockInsights",
  "mockInterview",
  "mockPacket",
  "mockPersonas",
  "mockExplain",
  "mockWhatIf",
  "mockBundle",
  "mockDraft",
  "rollupLocal",
] as const;

/** Load the client modules fresh, with the flag set as given and the mock door replaced by spies. */
async function loadWithSpies(flag: string | undefined) {
  vi.resetModules();
  if (flag === undefined) vi.stubEnv("NEXT_PUBLIC_USE_MOCKS", undefined as unknown as string);
  else vi.stubEnv("NEXT_PUBLIC_USE_MOCKS", flag);
  const spies = Object.fromEntries(MOCK_NAMES.map((n) => [n, vi.fn(() => ({ fromMock: n }))]));
  const loads = { count: 0 };
  vi.doMock("./offline-demo", () => {
    loads.count++;
    return spies;
  });
  const api = await import("./api");
  const ring2 = await import("./ring2");
  const ring1 = await import("./ring1-api");
  const pack = await import("./policyPack");
  // Every function in the app that makes a request.
  const calls: Record<string, () => Promise<unknown>> = {
    getPersonas: () => api.getPersonas(),
    extractDocument: () => api.extractDocument(new File(["x"], "my-paystub.png", { type: "image/png" })),
    interview: () => api.interview({ messages: [], facts, lang: "en" }),
    evaluate: () => api.evaluate({ facts }),
    explain: () => api.explain(facts),
    whatIf: () => api.whatIf(facts, { monthly_work_hours: 10 }),
    buildPacket: () => api.buildPacket(packetReq),
    getScript: () => api.getScript(packetReq),
    getInsights: () => api.getInsights(),
    previewDraft: () => ring2.previewDraft("appeal", draftReq),
    downloadDraft: () => ring2.downloadDraft("clinician-letter", draftReq),
    previewBundle: () => ring2.previewBundle(bundleReq),
    downloadBundle: () => ring2.downloadBundle(bundleReq),
    rollup: () => ring1.rollup({ entries: [{ kind: "shift", date: "2027-01-05", hours: 90, pay: 900 }] }),
    getPolicyPack: () => pack.getPolicyPack(),
    getServerInfo: () => api.getServerInfo(),
  };
  return { api, calls, spies, loads };
}

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.doUnmock("./offline-demo");
  vi.resetModules();
});

const FAILURES: { name: string; fetch: () => Promise<Response>; kind: string; status?: number }[] = [
  // What the browser reports when the server is down, or when a host's 413 has no CORS headers.
  { name: "network error", fetch: () => Promise.reject(new TypeError("Failed to fetch")), kind: "network" },
  ...[400, 404, 413, 422, 429, 500, 501, 503].map((status) => ({
    name: `HTTP ${status}`,
    fetch: () => Promise.resolve(new Response("upstream said no", { status })),
    kind: "http",
    status,
  })),
  { name: "200 with a body that is not JSON", fetch: () => Promise.resolve(new Response("<html>", { status: 200 })), kind: "bad_response", status: 200 },
];

describe("normal build (NEXT_PUBLIC_USE_MOCKS not 'true')", () => {
  for (const flag of [undefined, "", "false", "1", "TRUE"]) {
    it(`has no way to load mocks when the flag is ${JSON.stringify(flag)}`, async () => {
      const { api } = await loadWithSpies(flag);
      expect(api.USE_MOCKS).toBe(false);
      expect(api.loadMocks).toBeNull();
    });
  }

  for (const failure of FAILURES) {
    it(`${failure.name}: every request rejects with an ApiError and no mock is loaded or called`, async () => {
      const { api, calls, spies, loads } = await loadWithSpies(undefined);
      const fetchSpy = vi.fn(failure.fetch);
      vi.stubGlobal("fetch", fetchSpy);
      for (const [name, call] of Object.entries(calls)) {
        // Blob downloads read any 2xx body, so "not JSON" is not a failure for them.
        if (failure.kind === "bad_response" && ["buildPacket", "downloadDraft", "downloadBundle"].includes(name)) continue;
        const outcome = await call().then(
          (value) => ({ resolved: value }),
          (error: unknown) => ({ error }),
        );
        expect(outcome, `${name} must reject`).toHaveProperty("error");
        const error = (outcome as { error: unknown }).error;
        expect(error, name).toBeInstanceOf(api.ApiError);
        expect((error as InstanceType<typeof api.ApiError>).kind, name).toBe(failure.kind);
        expect((error as InstanceType<typeof api.ApiError>).status, name).toBe(failure.status);
      }
      expect(fetchSpy).toHaveBeenCalled();
      expect(loads.count, "the mock module must not even be loaded").toBe(0);
      for (const n of MOCK_NAMES) expect(spies[n], n).not.toHaveBeenCalled();
    });
  }

  it("a failed load is retried, not remembered (insights, policy pack and server setup)", async () => {
    const { calls } = await loadWithSpies(undefined);
    const fetchSpy = vi.fn(() => Promise.reject(new TypeError("Failed to fetch")));
    vi.stubGlobal("fetch", fetchSpy);
    for (const name of ["getInsights", "getPolicyPack", "getServerInfo"]) {
      fetchSpy.mockClear();
      await expect(calls[name]()).rejects.toThrow();
      await expect(calls[name]()).rejects.toThrow();
      expect(fetchSpy, name).toHaveBeenCalledTimes(2);
    }
  });

  it("returns the API's answer, marked as not mocked, when the request works", async () => {
    const { calls, loads } = await loadWithSpies(undefined);
    const body = { results: [], rules_version: "from-the-api" };
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(Response.json(body))));
    await expect(calls.evaluate()).resolves.toEqual({ data: body, mocked: false });
    expect(loads.count).toBe(0);
  });
});

describe("offline demo build (NEXT_PUBLIC_USE_MOCKS=true)", () => {
  it("answers every request from the mocks and never touches the network", async () => {
    const { api, calls, spies, loads } = await loadWithSpies("true");
    const fetchSpy = vi.fn(() => Promise.reject(new TypeError("the network must not be used")));
    vi.stubGlobal("fetch", fetchSpy);
    expect(api.USE_MOCKS).toBe(true);
    // These three have no mock: the offline demo hides them, or says "offline demo" instead.
    await expect(calls.getScript()).resolves.toBeNull();
    await expect(calls.getPolicyPack()).resolves.toBeNull();
    await expect(calls.getServerInfo()).resolves.toBeNull();
    for (const [name, call] of Object.entries(calls)) {
      if (name === "getScript" || name === "getPolicyPack" || name === "getServerInfo") continue;
      await expect(call(), name).resolves.toMatchObject({ mocked: true });
    }
    expect(loads.count).toBeGreaterThan(0);
    for (const n of MOCK_NAMES) expect(spies[n], n).toHaveBeenCalled();
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("really runs the TypeScript demo rules behind the flag", async () => {
    vi.resetModules();
    vi.stubEnv("NEXT_PUBLIC_USE_MOCKS", "true");
    vi.stubGlobal("fetch", vi.fn(() => Promise.reject(new TypeError("the network must not be used"))));
    const api = await import("./api");
    const res = await api.evaluate({ facts });
    expect(res.mocked).toBe(true);
    expect(res.data.rules_version).toBe("demo-2026.12");
    expect(res.data.results.map((r) => r.program)).toEqual(["medicaid", "snap"]);
  });
});

describe("the mock code has one door", () => {
  const root = join(dirname(fileURLToPath(import.meta.url)), "..");
  const MOCK_FILES = [
    "lib/mock.ts",
    "lib/mock-explain.ts",
    "lib/mock-interview.ts",
    "lib/interview-engine.ts",
    "lib/ring2-mock.ts",
    "lib/ring1-rollup-mock.ts",
    "lib/offline-demo.ts",
  ];
  const mockModule = /(^|\/)(mock|mock-explain|mock-interview|interview-engine|ring2-mock|ring1-rollup-mock|offline-demo)$/;

  function sources(dir: string): string[] {
    return readdirSync(join(root, dir), { withFileTypes: true }).flatMap((e) => {
      const rel = `${dir}/${e.name}`;
      if (e.isDirectory()) return sources(rel);
      return /\.(ts|tsx|mts|mjs|js|jsx)$/.test(e.name) && !/\.test\.tsx?$/.test(e.name) ? [rel] : [];
    });
  }

  /** Every module path a file names in an import, export-from, require or dynamic import. */
  function imported(src: string): string[] {
    const found: string[] = [];
    const re = /(?:\bfrom\s*|\bimport\s*\(\s*|\brequire\s*\(\s*|\bimport\s+)["']([^"']+)["']/g;
    for (let m = re.exec(src); m; m = re.exec(src)) found.push(m[1]);
    return found;
  }

  it("only lib/api.ts refers to the mock files, and only to lib/offline-demo.ts", () => {
    const offenders: string[] = [];
    for (const file of ["app", "components", "lib"].flatMap(sources)) {
      if (MOCK_FILES.includes(file)) continue;
      for (const path of imported(readFileSync(join(root, file), "utf8"))) {
        if (!mockModule.test(path)) continue;
        if (file === "lib/api.ts" && path === "./offline-demo") continue;
        offenders.push(`${file} imports ${path}`);
      }
    }
    expect(offenders).toEqual([]);
  });

  it("lib/api.ts reaches lib/offline-demo.ts only through the gated dynamic import", () => {
    const src = readFileSync(join(root, "lib/api.ts"), "utf8");
    const refs = src.match(/.*["']\.\/offline-demo["'].*/g) ?? [];
    expect(refs.map((l) => l.trim()).sort()).toEqual([
      'if (process.env.NEXT_PUBLIC_USE_MOCKS === "true") mockLoader = () => import("./offline-demo");',
      'type OfflineDemo = typeof import("./offline-demo");',
    ]);
  });

  it("every mock file says it is for the offline demo only", () => {
    for (const file of MOCK_FILES) {
      const head = readFileSync(join(root, file), "utf8").split("\n").slice(0, 3).join("\n");
      expect(head, relative(root, join(root, file))).toMatch(/OFFLINE DEMO ONLY/);
    }
    expect(readFileSync(join(root, "lib/mock.ts"), "utf8")).toMatch(/must never be used for a real person/);
  });
});
