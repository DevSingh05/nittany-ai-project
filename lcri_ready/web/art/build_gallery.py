"""Rebuild gallery.html from the SVG files in this folder.

Usage: python build_gallery.py
The SVGs are inlined (not loaded with <img>) so that stroke="currentColor"
follows the page theme. Standard library only.
"""
from pathlib import Path

HERE = Path(__file__).parent
NAMES = ["hero", "drop", "pipe-section", "house-line", "school",
         "magnifier", "calendar", "checklist", "empty-state", "shield-check"]

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LCRI-Ready art gallery</title>
<style>
:root{--art-accent:#c2570c}
*{box-sizing:border-box}
body{margin:0;font:15px/1.5 Georgia,"Times New Roman",serif;background:#f4efe4;color:#24323a}
header{padding:28px 32px 8px}
h1{font-size:22px;font-weight:normal;margin:0 0 4px}
p.note{margin:0;max-width:60ch;opacity:.75}
.bar{display:flex;gap:20px;align-items:center;padding:12px 32px;font:13px system-ui,sans-serif}
.bar button{font:inherit;padding:4px 12px;border:1px solid currentColor;background:none;color:inherit;border-radius:3px;cursor:pointer}
.panel{padding:24px 32px 36px}
.panel.light{background:#f4efe4;color:#24323a}
.panel.dark{background:#16222a;color:#e6ece9;--art-accent:#f09a54}
.panel h2{font:12px system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;opacity:.6;margin:0 0 16px}
.hero{max-width:900px;margin-bottom:28px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:28px 24px}
.card{font:12px system-ui,sans-serif}
.card .name{opacity:.6;margin-bottom:8px}
.row{display:flex;align-items:flex-end;gap:20px}
.big svg{width:220px;height:auto;display:block}
.small svg{width:80px;height:auto;display:block}
svg{overflow:visible}
body.still svg *{animation:none!important;stroke-dasharray:none!important;stroke-dashoffset:0!important}
</style>
</head>
<body>
<header>
<h1>LCRI-Ready hairline illustrations</h1>
<p class="note">Stroke only, one accent colour, drawn in with CSS. The accent marks the one thing to look at. Nothing here implies that water is safe.</p>
</header>
<div class="bar">
<label><input type="checkbox" id="still"> Reduced motion (show final drawings)</label>
<button type="button" onclick="location.reload()">Replay</button>
</div>
@@PANELS@@
<script>
document.getElementById('still').addEventListener('change',function(e){document.body.classList.toggle('still',e.target.checked)});
</script>
</body>
</html>
"""


def cards(svgs):
    out = []
    for n in NAMES[1:]:
        out.append(f'<div class="card"><div class="name">{n}.svg</div>'
                   f'<div class="row"><div class="big">{svgs[n]}</div><div class="small">{svgs[n]}</div></div></div>')
    return "\n".join(out)


def main():
    svgs = {n: (HERE / f"{n}.svg").read_text(encoding="utf-8") for n in NAMES}
    panels = ""
    for theme in ("light", "dark"):
        panels += (f'<section class="panel {theme}"><h2>{theme} background</h2>'
                   f'<div class="hero"><div class="name">hero.svg</div>{svgs["hero"]}</div>'
                   f'<div class="grid">{cards(svgs)}</div></section>\n')
    (HERE / "gallery.html").write_text(PAGE.replace("@@PANELS@@", panels), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
