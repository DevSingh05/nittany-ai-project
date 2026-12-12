// Run after `pnpm build`. Fails if a normal build contains the offline demo code (issue #81):
// the mock rules engine, the made-up documents, or the offline monthly roll-up.
// Usage: node scripts/check-bundle.mjs   (skipped when NEXT_PUBLIC_USE_MOCKS=true, where they are meant to ship)
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const out = fileURLToPath(new URL("../.next", import.meta.url));

// One string that exists only in each mock file and survives minifying.
const MARKERS = {
  "demo-2026.12": "lib/mock.ts rules engine (mockEvaluate)",
  "SHEETZ INC #0412": "lib/mock.ts made-up documents (mockExtract)",
  "entries cover more than": "lib/ring1-rollup-mock.ts (rollupLocal)",
};

if (process.env.NEXT_PUBLIC_USE_MOCKS === "true") {
  console.log("check-bundle: skipped, this is an offline demo build (NEXT_PUBLIC_USE_MOCKS=true).");
  process.exit(0);
}
if (!existsSync(out)) {
  console.error("check-bundle: no .next folder. Run `pnpm build` first.");
  process.exit(1);
}

function* files(dir) {
  for (const e of readdirSync(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    // cache and dev hold leftovers from other runs, not this build's output.
    if (e.isDirectory()) {
      if (dir === out && (e.name === "cache" || e.name === "dev")) continue;
      yield* files(p);
    } else if (/\.(js|mjs|cjs|html|rsc|json)$/.test(e.name)) yield p;
  }
}

let scanned = 0;
const hits = [];
for (const f of files(out)) {
  scanned++;
  const text = readFileSync(f, "utf8");
  for (const [marker, what] of Object.entries(MARKERS)) if (text.includes(marker)) hits.push(`${f}: ${what}`);
}

if (scanned === 0) {
  console.error("check-bundle: found no build output to scan.");
  process.exit(1);
}
if (hits.length) {
  console.error("check-bundle: offline demo code is in a normal build:\n  " + hits.join("\n  "));
  process.exit(1);
}
console.log(`check-bundle: ok, ${scanned} files scanned, no offline demo code in the build.`);
