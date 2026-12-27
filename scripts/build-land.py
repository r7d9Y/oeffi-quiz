#!/usr/bin/env python3
"""Build src/data/lands/<land>.json: the railway map and the map with all buses of a Bundesland.

python3 scripts/build-land.py vorarlberg [--rail | --buses] [--draw]
See docs/BUNDESLAENDER.md.
"""
import collections, json, math, os, re, sys, time, urllib.parse, urllib.request
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon
from shapely.affinity import translate
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
sys.path[:0] = [ROOT + "scripts/region", ROOT + "scripts/land"]
import data, exits, lanes, layout
from config import LANDS
from tidy import tidy
from towns import split
KEY = sys.argv[1]; CFG = LANDS[KEY]; WORK = ROOT + "tmp/land/" + KEY; os.makedirs(WORK, exist_ok=True)
STOP, STATION = 2.8, 5
LANE = {"bahn": (6, 6.8, 10), "alle": (2.8, 3.2, 5)} # width and distance of the lanes, radius of a station
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower().translate(str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss"}))).strip("-")

def download():
    s, w, n, e = CFG["box"]; parts = [f'rel["boundary"="administrative"]["ISO3166-2"="{CFG["iso"]}"];out geom;']
    if CFG.get("river"): parts.append(f'way["waterway"="river"]["name"~"{CFG["river"][1]}"]({s},{w},{n},{e});out geom;')
    if CFG.get("lake"): parts.append(f'rel["natural"="water"]["name"~"{CFG["lake"][0]}"]({s},{w},{n},{e});out geom;')
    request = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": "[out:json][timeout:80];" + "".join(parts)}).encode(), {"User-Agent": "transit-map-builder/1.0"})
    with urllib.request.urlopen(request, timeout=120) as answer, open(WORK + "/osm.json", "wb") as out: out.write(answer.read())

def octi(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; ax, ay = abs(dx), abs(dy); m = min(ax, ay)
    if min(ax, ay, abs(ax - ay)) < .15: return [a, b]
    return [a, (round(b[0] - math.copysign(m, dx), 1), round(b[1] - math.copysign(m, dy), 1)), b]

def build(tag, stops, roads, town, lines, rail_pos, rail_edges, rail_lines, bus_exits, rail_exits, land):
    """stops: bus stops without a station of their own; ('r', name) is a station, a plain name a bus stop"""
    lanes.WIDTH, lanes.PITCH, lanes.BASE = LANE[tag]
    names = [*sorted(stops), *[("r", n) for n in sorted(rail_pos)]]; ix = {n: i for i, n in enumerate(names)}; ref = lambda n: ix[n]
    places = [rail_pos[n[1]] if isinstance(n, tuple) else stops[n] for n in names]; size = [5.2 if isinstance(n, tuple) else 3 for n in names]
    road = [(ref(a), ref(b)) for a, b in roads]; rail = [(ref(("r", a)), ref(("r", b))) for a, b in sorted(rail_edges)]
    P, R, ed, need, tracks, water = layout.arrange(places, road, rail, land.water, WORK, tag, size, reuse="--draw" in sys.argv)
    N = len(names); B = len(road); T = lambda i: (float(P[i][0]), float(P[i][1]))
    wat = [dict(path=lanes.text(w), width=25.6 if k == "river" else 6, **({"area": True} if k == "lake" else {})) for k, w in water.items()]
    banks = [(LineString(lanes.read(w["path"])), w["width"] / 2) for w in wat]; river = translate(LineString(water["river"]), .37, .21) if "river" in water else LineString([(1e7, 1e7), (1e7, 1e7 + 1)])
    tidy(P, R, ed, B, need, len(P), list(range(N)), banks, octi, river, next((b for b in banks if b[1] > 12), (river, 0)))
    P = np.round(P, 1)
    if "lake" in water:
        lake = Polygon(water["lake"]).buffer(0); print("im See", [names[i] for i in range(N) if lake.contains(Point(T(i)))])
    tiles = collections.defaultdict(list)
    for a, b in ed[:B]:
        p = octi(T(a), T(b)); tiles[int((p[0][0] + p[-1][0]) // 1800), int((p[0][1] + p[-1][1]) // 1800)].append(p)
    sections = []
    for (a, b), c in zip(sorted(rail_edges), tracks):
        way = []
        for x, y in zip(c, c[1:]):
            for q in octi(T(x), T(y)):
                while len(way) > 1 and abs((way[-1][0] - way[-2][0]) * (q[1] - way[-1][1]) - (way[-1][1] - way[-2][1]) * (q[0] - way[-1][0])) < .5 and (way[-1][0] - way[-2][0]) * (q[0] - way[-1][0]) + (way[-1][1] - way[-2][1]) * (q[1] - way[-1][1]) >= 0: way.pop()
                if not way or q != way[-1]: way.append(q)
        ids = sorted(rail_edges[a, b]); sections.append((way, {kind(i) for i in ids}, ids))
    busstops = [[n, *T(i)] for i, n in enumerate(names) if not isinstance(n, tuple)]; stations = {n[1]: T(i) for i, n in enumerate(names) if isinstance(n, tuple)}
    roads_ = [p for t in tiles.values() for p in t]; points = [(x, y, STOP) for _, x, y in busstops] + [(x, y, lanes.BASE) for x, y in stations.values()]
    lane, track, sized = lanes.draw(sections, stations, points, roads_, river, kind)
    pack = dict(stops=busstops, stations=stations, known=list(stations), roads=[dict(path="".join(lanes.text(p) for p in t)) for _, t in sorted(tiles.items())])
    if roads_: split(pack, [[T(ref(a)), T(ref(b))] for a, b in town]) # draws town and regional roads apart
    ends = []; at = np.array([T(i) for i in range(N)]); pieces = [(p, q) for w in roads_ for p, q in zip(w, w[1:])] + [e for t in track for e in exits.polys(t["path"].replace("L", " "))]
    number = {n: i for i, n in enumerate([*[s[0] for s in busstops], *[("r", k) for k in stations]])}
    for source, bus in ((rail_exits, False), (bus_exits, True)):
        for n, away in sorted(source.items(), key=str):
            here = np.array(places[ref(n)]); real = np.mean([np.array(p) - here for _, p in away], 0)
            to, cost = exits.choose(T(ref(n)), real / np.hypot(*real), at, pieces, 44 if bus else 6 * STATION * lanes.WIDTH ** .5, 9 if bus else 11)
            ends.append(dict(stop=number[n], to=to, lines=sorted({r for r, _ in away}), **({"bus": True} if bus else {"kind": min({kind(r) for r, _ in away}, key=lanes.ORDER.index)}))); pieces.append((T(ref(n)), tuple(to)))
    for k, w in zip(water, wat):
        dx, dy = CFG.get("beyond", {}).get(k, (0, 0)); line = lanes.read(w["path"]); far = 1500 if tag == "bahn" else 4000
        if k == "river" and (dx or dy):
            end = max((0, -1), key=lambda i: line[i][0] * dx + line[i][1] * dy); q = (line[end][0] + dx * far, line[end][1] + dy * far)
            line = [q, *line] if end == 0 else [*line, q]
        elif dx or dy: # the cut edge moves out of sight
            ring = line[:-1]; edge = max(x * dx + y * dy for x, y in ring); out_ = [x * dx + y * dy > edge - 90 for x, y in ring]; new = []
            for i, (x, y) in enumerate(ring):
                if not out_[i]: new.append((x, y)); continue
                j = next((j for j in ((i + 1) % len(ring), i - 1) if not out_[j]), None)
                if j is not None: new.append((x + dx * far, ring[j][1]) if dx else (ring[j][0], y + dy * far))
            line = [*new, new[0]]
        w["path"] = lanes.text(line)
    x0, y0 = P.min(0) - 90; x1, y1 = P.max(0) + 90
    print(tag, "Halte", len(busstops), "Bahnhöfe", len(stations), "Karte", round(x1 - x0), "×", round(y1 - y0), "Enden", len(ends))
    return dict(laneWidth=lanes.WIDTH, viewBox=[round(float(v)) for v in (x0, y0, x1 - x0, y1 - y0)], stops=busstops, stations=[[k, *v] for k, v in sized.items()],
                routes=[[name, t, sorted({number[s] for s in list_})] for name, t, list_ in lines], trains=[[name, kind(name), [number["r", s] for s in list_]] for name, list_ in sorted(rail_lines.items())],
                roads=pack["roads"], rail=lane, tracks=track, water=wat, exits=ends)

def kind(name): return re.match("CJX|REX|R|S|IC", name)[0]

if not os.path.exists(WORK + "/osm.json"): download()
t0 = time.time(); land = data.Land(KEY, CFG, WORK); routes, bus_lines, pos, edges, leaves = data.buses(land); rail_lines, rail_pos, rail_edges, rail_leaves = data.trains(land)
# A bus stop at a station and the station are one place.
names = list(pos); tree = cKDTree([pos[n] for n in names]); joined = {}
for s, p in rail_pos.items():
    near = [(math.dist(pos[names[j]], p), names[j]) for j in tree.query_ball_point(p, 330) if "ahnhof" in names[j] and names[j] not in joined]
    same = [n for n in names if n == s and math.dist(pos[n], p) < 800] # a stop with exactly the name of the station
    near = [x for x in near if x[1].replace(" Bahnhof", "").startswith(s.split()[0].split("-")[0][:6]) or x[0] < 120]
    if near: joined[min(near)[1]] = s
    for n in same: joined[n] = s
print("Bahnhof mit Bushalt", len(joined), "ohne", sorted(set(rail_pos) - set(joined.values())), "| Bahnhof im Namen ohne Bahn", [n for n in pos if n.endswith("Bahnhof") and n not in joined])
to = lambda n: ("r", joined[n]) if n in joined else n
place = {**{n: p for n, p in pos.items() if n not in joined}, **{("r", n): p for n, p in rail_pos.items()}}
used = collections.defaultdict(set)
for (a, b), r in edges.items():
    if to(a) != to(b): used[tuple(sorted((to(a), to(b)), key=str))] |= r
code = {k: i for i, k in enumerate(sorted(place, key=str))}; back = list(code)
roads = [(back[a], back[b]) for a, b in layout.thin([tuple(sorted((code[a], code[b]))) for a, b in used], [place[k] for k in back])]
town = [e for e, r in used.items() if any(routes[x][1] for x in r)]
lines = collections.defaultdict(dict)
for r, s in bus_lines.items():
    name, t = routes[r]; key = (CFG["lines"].get(name, name), t)
    # The same number in two towns is two lines, the same number run by two companies on one road is one.
    same = next((k for k in lines if k[:2] == key and (key[0] == "Schulbus" or set(lines[k]) & {to(x) for x in s})), (*key, r)); lines[same].update({to(x): None for x in s})
lines = [(k[0], k[1], list(v)) for k, v in sorted(lines.items())]
print("Straßen", len(used), "→", len(roads), "Linien", len(lines), round(time.time() - t0), "s", flush=True)
out = dict(name=CFG["name"], source=dict(name="Mobilitätsverbünde Österreich OG, Fahrplan 2027; OpenStreetMap", url="https://data.mobilitaetsverbuende.at/"))
stations = {("r", k): v for k, v in rail_leaves.items()}
if "--buses" not in sys.argv: out["rapid"] = build("bahn", {}, [], [], [], rail_pos, rail_edges, rail_lines, {}, stations, land)
if "--rail" not in sys.argv: out["buses"] = build("alle", {k: v for k, v in place.items() if not isinstance(k, tuple)}, roads, town, lines, rail_pos, rail_edges, rail_lines, {to(k): v for k, v in leaves.items()}, stations, land)
for m in ("rapid", "buses"):
    if m in out:
        ids = {routes[r][0] for e in leaves.values() for r, _ in e}
        for e in out[m]["exits"]: e["lines"] = sorted({CFG["lines"].get(routes[r][0], routes[r][0]) if r in routes else r for r in e["lines"]})
os.makedirs(ROOT + "src/data/lands", exist_ok=True); path = ROOT + f"src/data/lands/{KEY}.json"
if os.path.exists(path): out = {**json.load(open(path)), **out} # --rail and --buses keep the other map
json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":")); print(round(os.path.getsize(path) / 1e6, 2), "MB", round(time.time() - t0), "s")
