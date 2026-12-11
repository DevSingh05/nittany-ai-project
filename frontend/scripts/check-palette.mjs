// Fails when a banned colour appears in the source CSS, TS or TSX.
// Banned: violet, purple, indigo, fuchsia, lavender (and blue, whose Tailwind shades sit near violet),
// plus any hex, rgb, hsl or oklch colour with a visible hue between 255 and 300 degrees.
// Run with: pnpm check:palette
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, extname, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL("..", import.meta.url));
const DIRS = ["app", "components", "lib"];
const EXT = new Set([".css", ".ts", ".tsx"]);
const HUE_MIN = 255;
const HUE_MAX = 300;
const MIN_SATURATION = 0.12; // below this a colour reads as grey, whatever its hue

const WORDS = /\b(violet|purple|indigo|fuchsia|lavender|periwinkle|blue)(?=[-\s"'`:;)\]]|$)/gi;

function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p));
    else if (EXT.has(extname(p))) out.push(p);
  }
  return out;
}

function rgbToHsl(r, g, b) {
  r /= 255;
  g /= 255;
  b /= 255;
  const max = Math.max(r, g, b);
  const min = Math.min(r, g, b);
  const l = (max + min) / 2;
  const d = max - min;
  if (d === 0) return { h: 0, s: 0, l };
  const s = d / (1 - Math.abs(2 * l - 1));
  let h;
  if (max === r) h = ((g - b) / d) % 6;
  else if (max === g) h = (b - r) / d + 2;
  else h = (r - g) / d + 4;
  return { h: (h * 60 + 360) % 360, s, l };
}

const inRange = (h, s) => s >= MIN_SATURATION && h >= HUE_MIN && h <= HUE_MAX;

function hexHue(hex) {
  let h = hex.slice(1);
  if (h.length === 3 || h.length === 4) h = [...h].map((c) => c + c).join("");
  const n = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
  const c = rgbToHsl(...n);
  return { h: c.h, s: c.s };
}

const problems = [];
const report = (file, line, what) => problems.push(`${relative(root, file)}:${line}  ${what}`);

for (const dir of DIRS) {
  for (const file of walk(join(root, dir))) {
    const lines = readFileSync(file, "utf8").split("\n");
    lines.forEach((text, i) => {
      const n = i + 1;
      for (const m of text.matchAll(WORDS)) report(file, n, `banned colour word "${m[0]}"`);
      for (const m of text.matchAll(/#([0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{4}|[0-9a-f]{3})\b/gi)) {
        const { h, s } = hexHue(m[0]);
        if (inRange(h, s)) report(file, n, `hex ${m[0]} has hue ${Math.round(h)}`);
      }
      for (const m of text.matchAll(/rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)/gi)) {
        const c = rgbToHsl(+m[1], +m[2], +m[3]);
        if (inRange(c.h, c.s)) report(file, n, `${m[0]}) has hue ${Math.round(c.h)}`);
      }
      for (const m of text.matchAll(/hsla?\(\s*([\d.]+)(?:deg)?[\s,]+([\d.]+)%/gi)) {
        if (inRange(+m[1], +m[2] / 100)) report(file, n, `${m[0]} has hue ${m[1]}`);
      }
      for (const m of text.matchAll(/oklch\(\s*[\d.%]+\s+([\d.]+)\s+([\d.]+)/gi)) {
        if (+m[1] >= 0.03 && +m[2] >= HUE_MIN && +m[2] <= HUE_MAX) report(file, n, `${m[0]} has hue ${m[2]}`);
      }
    });
  }
}

if (problems.length) {
  console.error(`Palette check failed (${problems.length}):\n${problems.join("\n")}`);
  process.exit(1);
}
console.log("Palette check passed: no violet, purple, indigo, lavender or blue-violet colours in source.");
