// WCAG 2.1 contrast check for the design tokens declared in src/styles.css.
// Reads hex custom properties from the stylesheet and tests each pair we use.
import { readFileSync } from 'node:fs'

const css = readFileSync(new URL('../src/styles.css', import.meta.url), 'utf8')
const tok = {}
for (const m of css.matchAll(/--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\s*;/g)) tok[m[1]] = m[2]

const lum = (hex) => {
  const c = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4))
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
}
const ratio = (a, b) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p)
  return (x + 0.05) / (y + 0.05)
}

// [foreground, background, minimum ratio, what]
const pairs = [
  ['ink', 'paper', 4.5, 'body text'],
  ['ink-soft', 'paper', 4.5, 'secondary text'],
  ['ink-soft', 'paper-deep', 4.5, 'secondary text on tint'],
  ['accent', 'paper', 4.5, 'accent text and lines'],
  ['accent', 'paper-deep', 4.5, 'accent on tint'],
  ['paper', 'ink', 4.5, 'inverted text'],
  ['paper', 'accent', 4.5, 'text on accent button'],
  ['rule-strong', 'paper', 3, 'input borders (non text)'],
  ['focus', 'paper', 3, 'focus ring'],
  ['focus', 'paper-deep', 3, 'focus ring on tint'],
  ['warn', 'paper', 4.5, 'unverified label text'],
  ['warn', 'paper-deep', 4.5, 'unverified label text on tint'],
]
let bad = 0
for (const [f, b, min, what] of pairs) {
  if (!tok[f] || !tok[b]) {
    console.log(`MISSING token ${f} or ${b}`)
    bad++
    continue
  }
  const r = ratio(tok[f], tok[b])
  const ok = r >= min
  if (!ok) bad++
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${r.toFixed(2)}:1 (min ${min})  ${f} on ${b}  ${what}`)
}
process.exit(bad ? 1 : 0)
