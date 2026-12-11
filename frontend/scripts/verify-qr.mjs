// Decodes lib/qr.ts output with a real QR reader to prove the poster code scans.
//
// The reader is not a project dependency. Install it in a temp folder and point at it:
//   mkdir /tmp/qr-check && cd /tmp/qr-check && npm init -y && npm install jsqr
//   QR_DECODER_DIR=/tmp/qr-check node frontend/scripts/verify-qr.mjs
// Needs Node 22.6 or newer (runs the TypeScript encoder directly).

import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const dir = process.env.QR_DECODER_DIR;
if (!dir) {
  console.error("Set QR_DECODER_DIR to a folder where `npm install jsqr` was run.");
  process.exit(2);
}
const jsQR = createRequire(join(dir, "noop.js"))("jsqr");
const { encodeQr } = await import(pathToFileURL(join(import.meta.dirname, "../lib/qr.ts")).href);

/** Render modules to an RGBA bitmap with a 4-module quiet zone, like the printed poster. */
function render(modules, scale = 6, quiet = 4) {
  const n = modules.length + quiet * 2;
  const px = n * scale;
  const data = new Uint8ClampedArray(px * px * 4).fill(255);
  for (let y = 0; y < modules.length; y++)
    for (let x = 0; x < modules.length; x++) {
      if (!modules[y][x]) continue;
      for (let dy = 0; dy < scale; dy++)
        for (let dx = 0; dx < scale; dx++) {
          const i = (((y + quiet) * scale + dy) * px + (x + quiet) * scale + dx) * 4;
          data[i] = data[i + 1] = data[i + 2] = 0;
        }
    }
  return { data, px };
}

const samples = [
  "https://example.org/intake",
  "https://coveragekeeper.example/intake?site=Campus%20Advocacy%20Office&lang=es&track=student",
  "https://a.example/intake?site=" + "x".repeat(60) + "&lang=en&track=general",
  "Tilde: ñ and accents: áéíóú ñ",
  "A".repeat(100),
  "B".repeat(150),
  "C".repeat(213), // largest size supported (version 10)
  "",
];
// Every length from 1 to 213 bytes, so every version and block layout from 1 to 10 is exercised.
for (let n = 1; n <= 213; n++) samples.push(Array.from({ length: n }, (_, i) => String.fromCharCode(33 + ((i * 7 + n * 13) % 90))).join(""));
let failed = 0;
for (const text of samples) {
  const modules = encodeQr(text);
  const { data, px } = render(modules);
  const found = jsQR(data, px, px);
  const ok = found?.data === text;
  if (!ok) failed++;
  if (!ok || text.length <= 30 || text.length % 50 === 0) console.log(`${ok ? "ok  " : "FAIL"} v${(modules.length - 17) / 4} ${text.length} chars  ${JSON.stringify(text.slice(0, 40))}`);
}
console.log(`${samples.length - failed} of ${samples.length} decoded correctly`);
process.exit(failed ? 1 : 0);
