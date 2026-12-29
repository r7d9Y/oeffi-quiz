"""Draw the app icons and the preview picture for shared links (public/*.png). Needs cairosvg.

The icon is the one of the original quiz: a white U on the colours of the five underground lines.
The preview shows the rapid-transit map of Vienna.
"""
import json, pathlib
import cairosvg
ROOT = pathlib.Path(__file__).resolve().parents[1]; PUBLIC = ROOT / "public"
COLORS = ["#e30613", "#a862a4", "#ef7c00", "#009640", "#9d6830"]

def icon(scale=1):
    """238 units wide; a smaller letter stays inside the circle that Android cuts out"""
    stripes = "".join(f'<rect x="{i * 47.6:.1f}" width="48.6" height="238" fill="{c}"/>' for i, c in enumerate(COLORS))
    move = 119 * (1 - scale)
    return f'{stripes}<g transform="translate({move} {move}) scale({scale})"><path d="M72.500 43V133a46.500 46.500 0 0 0 93 0V43" fill="none" stroke="#fff" stroke-width="33"/></g>'
def save(name, body, box, size):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{body}</svg>'
    cairosvg.svg2png(svg.encode(), write_to=str(PUBLIC / name), output_width=size[0], output_height=size[1])
for name, size, scale in (("icon-192.png", 192, 1), ("icon-512.png", 512, 1), ("icon-maskable.png", 512, .72), ("apple-touch-icon.png", 180, .9)):
    save(name, icon(scale), "0 0 238 238", (size, size))

vienna = json.loads((ROOT / "src/data/networks/vienna.json").read_text())["map"]
line = json.loads((ROOT / "src/data/extensions/vienna-badnerbahn.json").read_text())
positions = {**vienna["positions"], **line["positions"]}; shapes = {**vienna["stationShapes"], **line["stationShapes"]}
body = "".join(f'<path d="{a["path"]}" fill="#07283e" fill-rule="{a.get("fillRule", "nonzero")}"/>' for a in vienna["backgroundAreas"])
for s in sorted(vienna["segments"] + line["segments"], key=lambda s: s.get("layer", s["width"])):
    dash = f'stroke-dasharray="{" ".join(map(str, s["dash"]))}"' if s.get("dash") else ""
    paint = f'fill="{s["color"]}"' if s.get("filled") else f'fill="none" stroke="{s["color"]}" stroke-width="{s["width"]}" stroke-linecap="round" stroke-linejoin="round" {dash}'
    body += f'<path d="{s["path"]}" {paint}/>'
for i, p in positions.items():
    body += (f'<path d="{shapes[i]["path"]}" fill="#eee" stroke="#000" stroke-width="3"/>' if shapes.get(i, {}).get("interchange")
             else f'<circle cx="{p["x"]}" cy="{p["y"]}" r="9" fill="#eee" stroke="#000" stroke-width="2.6"/>')
save("preview.png", f"""<defs><linearGradient id="g"><stop offset="0" stop-color="#1a1a1a"/><stop offset=".42" stop-color="#1a1a1a" stop-opacity=".94"/><stop offset=".62" stop-color="#1a1a1a" stop-opacity="0"/></linearGradient></defs>
<rect width="1200" height="630" fill="#1a1a1a"/>
<g transform="translate(330 -330) scale(.52)">{body}</g>
<rect width="1200" height="630" fill="url(#g)"/>
<svg x="70" y="150" width="120" height="120" viewBox="0 0 238 238">{icon()}</svg>
<g font-family="Helvetica Neue, Helvetica, Arial, Liberation Sans, sans-serif" fill="#fff">
<text x="68" y="375" font-size="92" font-weight="bold">Öffi-Quiz</text>
<text x="72" y="435" font-size="36">Findest du jede Station?</text></g>""", "0 0 1200 630", (1200, 630))
