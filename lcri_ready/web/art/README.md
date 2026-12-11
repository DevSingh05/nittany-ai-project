# LCRI-Ready art

Hairline doodle illustrations that draw themselves in. Plain SVG, no build step, no libraries, no raster images.
Subject: water, pipes, homes, schools, inspection and deadlines. Tone: calm, warm, trustworthy.
Nothing here may imply that any water is "safe". The shield means "verified against a cited source" only.

Review everything in `gallery.html` (open it in a browser). It shows each file at two sizes on light and dark
backgrounds, with a reduced-motion toggle and a Replay button. `gallery-preview.png` is a screenshot of it.

## Files and intended use

| File | Use | Accessibility |
|---|---|---|
| `hero.svg` | Page header. Street cross-section, water main, a service line to each building, one line circled in the accent | `role="img"` with title and desc |
| `drop.svg` | Brand mark, loading and small accents. Has a gentle ripple loop | decorative, `aria-hidden` |
| `pipe-section.svg` | Explaining lead versus non-lead material. Hatched half is the lead side | `role="img"` with title and desc |
| `house-line.svg` | A residential service line record | decorative, `aria-hidden` |
| `school.svg` | School or childcare priority sites | decorative, `aria-hidden` |
| `magnifier.svg` | Inspection, the "inspect first" ranking | decorative, `aria-hidden` |
| `calendar.svg` | Deadlines and due dates | decorative, `aria-hidden` |
| `checklist.svg` | Task and report checklists | decorative, `aria-hidden` |
| `empty-state.svg` | Nothing loaded yet. Has a slow bobbing drop loop | `role="img"` with title and desc |
| `shield-check.svg` | Verified against a source, never "safe" | `role="img"` with title and desc |
| `build_gallery.py` | Optional helper. Rebuilds `gallery.html` from the SVGs (`python build_gallery.py`) | |

## Using them

Inline the SVG in the page (or fetch and inject it). With an `<img>` tag the SVG cannot see the page colour, so
`currentColor` falls back to black. Set `color` on a parent for the line colour and `--art-accent` for the accent:

```css
.art { color: #24323a; --art-accent: #c2570c; }
```

If you inline a decorative SVG, keep its `aria-hidden="true"`. For meaningful ones keep `role="img"` and the title.
If you inline the same file twice on one page that is fine, the CSS is identical and class based.

## Style guide

- **Stroke.** Stroke only, `fill="none"`, `stroke="currentColor"`, width 1, round caps and joins,
  `vector-effect: non-scaling-stroke` so the line stays a hairline at any size.
- **Wobble.** No perfect geometry. Straight runs bow by up to about 1.5 units and endpoints drift by a third of a
  unit. Circles are sampled and smoothed with a small radius jitter. Corners stay a little off true.
- **Whitespace.** Generous margins. Prefer fewer lines. Detail should still read at 80px wide.
- **Palette.** One accent only, `var(--art-accent, #c2570c)`, used on the one thing to inspect or finish
  (the lead side, the open checklist item, the circled date, the service line). Everything else is `currentColor`.
  Never use the accent for decoration or for anything that looks like a pass or fail verdict.
- **Animation.** CSS only, inside each SVG's own `<style>`. Each line draws in with `stroke-dasharray` and
  `stroke-dashoffset`, staggered with `--d` (delay in seconds) and `--t` (duration). Ground first, then buildings,
  then pipes, then the accent last. `--n` is a per-path dash length in screen pixels (roughly 1.7 times the path
  length) and the final keyframe switches the dash off, so paths always finish complete at any render size.
  Optional loops (`.loop`) must be slow and soft: opacity or a few pixels of movement only.
- **Reduced motion.** `@media (prefers-reduced-motion: reduce)` removes all animation and shows the finished drawing.
- **Accessibility.** Meaningful art has `role="img"` plus `<title>` and `<desc>`. Decorative art has
  `aria-hidden="true"` and keeps a `<title>` for tooling. Never rely on colour alone, the accent always sits on a shape
  that is also distinct (hatching, a ring, an open box).

## Adding a new illustration

1. Copy a similar file. Keep the `<style>` block, the `.l` and `.a` classes, and the `lcri-draw` keyframes.
2. Draw with `<path class="l">` elements. Add `class="l a"` for the accent line. Give each path
   `style="--n:<px>;--d:<delay>;--t:<duration>"` where `--n` is about 1.7 times the approximate length of the path in
   viewBox units.
3. Add a `<title>` and `<desc>` in plain words, with no claim about safety.
4. Add its name to `NAMES` in `build_gallery.py`, run it, and check the gallery in light, dark and reduced motion.
5. Add a row to the table above.
