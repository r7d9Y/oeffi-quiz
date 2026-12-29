#!/usr/bin/env python3
"""Build src/data/lands/<land>.json: the railway map and the map with all buses of a Bundesland.

python3 scripts/build-land.py vorarlberg [--rail] [--trams] [--buses] [--draw]
See docs/BUNDESLAENDER.md.
"""
import collections, heapq, json, math, os, pickle, re, sys, time, urllib.parse, urllib.request
import numpy as np
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import substring
from shapely.affinity import translate
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/"
sys.path[:0] = [ROOT + "scripts/region", ROOT + "scripts/land"]
import data, exits, lakes, lanes, layout, streams
from config import LANDS
from tidy import tidy
from towns import split
KEY = sys.argv[1]; CFG = LANDS[KEY]; WORK = ROOT + "tmp/land/" + KEY; os.makedirs(WORK, exist_ok=True)
STOP, STATION, TRAM = 2.8, 5, 3.6
LANE = {"bahn": (6, 6.8, 10), "bim": (2.8, 3.2, 5), "alle": (2.8, 3.2, 5)} # width and distance of the lanes, radius of a station
slug = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower().translate(str.maketrans({"ä": "a", "ö": "o", "ü": "u", "ß": "ss"}))).strip("-")

def download():
    s, w, n, e = CFG["box"]; parts = [f'rel["boundary"="administrative"]["ISO3166-2"="{CFG["iso"]}"];out geom;']
    if CFG.get("river"): parts.append(f'way["waterway"="river"]["name"~"{CFG["river"][1]}"]({s},{w},{n},{e});out geom;')
    if CFG.get("lake"): parts.append(f'rel["natural"="water"]["name"~"{CFG["lake"][0]}"]({s},{w},{n},{e});out geom;')
    if CFG.get("towns"): parts.append(f'area["ISO3166-2"="{CFG["iso"]}"]->.a;rel(area.a)["boundary"="administrative"]["admin_level"="8"]["name"~" (am|an|bei|im|in) "];out geom;')
    request = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": "[out:json][timeout:80];" + "".join(parts)}).encode(), {"User-Agent": "transit-map-builder/1.0"})
    with urllib.request.urlopen(request, timeout=120) as answer, open(WORK + "/osm.json", "wb") as out: out.write(answer.read())

def octi(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; ax, ay = abs(dx), abs(dy); m = min(ax, ay)
    if min(ax, ay, abs(ax - ay)) < .15: return [a, b]
    return [a, (round(b[0] - math.copysign(m, dx), 1), round(b[1] - math.copysign(m, dy), 1)), b]

def build(tag, place, roads, town, lines, sections_, tracks_lines, bus_exits, rail_exits, land):
    """place: position of every stop; ("r", name) is a station, ("t", name) a stop of a tram, mountain railway or ship, a plain name a bus stop.
    sections_: (from, to) -> lines on rails or water, tracks_lines: line -> stops"""
    lanes.WIDTH, lanes.PITCH, lanes.BASE = LANE[tag]
    names = sorted(place, key=lambda n: (isinstance(n, tuple), n)); ix = {n: i for i, n in enumerate(names)}; ref = lambda n: ix[n]
    places = [place[n] for n in names]; size = [3 if not isinstance(n, tuple) else (LANE[tag][2] if tag == "bahn" else 5.2) if n[0] == "r" else 4 for n in names]
    keys = sorted(sections_, key=str); road = [(ref(a), ref(b)) for a, b in roads]; rail = [(ref(a), ref(b)) for a, b in keys]
    shown = {k: w for k, w in land.water.items() if k != "lake" or tag in CFG.get("lake_maps", (tag,))}; moved = places
    if CFG.get("apart"): # a part of the Land without a connection to the rest moves closer
        (low, west, high, east), up = CFG["apart"]; (x0, y0), (x1, y1) = land.flat(west, high), land.flat(east, low)
        moved = [(x, y - up[tag] * 110574) if x0 < x < x1 and y0 < y < y1 else (x, y) for x, y in places]
    stamp = f"{WORK}/{tag}.names"; same = not os.path.exists(stamp) or json.load(open(stamp)) == [str(n) for n in names] # an old layout only fits the stops it was made for
    if "--draw" in sys.argv and not same: print(tag, "andere Haltestellen, wird neu angeordnet", flush=True)
    P, R, ed, need, tracks, water = layout.arrange(moved, road, rail, shown, WORK, tag, size, reuse="--draw" in sys.argv and same, smooth=CFG.get("smooth", 55), fit=CFG.get("fit_river"))
    json.dump([str(n) for n in names], open(stamp, "w"), ensure_ascii=False)
    N = len(names); B = len(road); T = lambda i: (float(P[i][0]), float(P[i][1]))
    wat = [dict(path=lanes.text(w), width=25.6 if k == "river" else 6, **({"area": True} if k == "lake" else {})) for k, w in water.items()]
    banks = [(LineString(lanes.read(w["path"])), w["width"] / 2) for w in wat]; river = translate(LineString(water["river"]), .37, .21) if "river" in water else LineString([(1e7, 1e7), (1e7, 1e7 + 1)])
    tidy(P, [max(r, lanes.BASE) if isinstance(n, tuple) and tag == "bahn" else r for r, n in zip(R, names)], ed, B, need, len(P), list(range(N)), banks, octi, river, next((b for b in banks if b[1] > 12), (river, 0)))
    P = np.round(P, 1)
    if tag == "bahn" and "river" in water: # near its open ends a river may be too close to the stations: it starts a bit later there
        w = wat[list(water).index("river")]; line = LineString(lanes.read(w["path"])); size_ = line.length
        wet = [line.project(Point(T(i))) for i in range(N) if line.distance(Point(T(i))) < w["width"] / 2 + lanes.BASE + .6]
        first, last = max([0, *[x + 40 for x in wet if x < size_ * .15]]), min([size_, *[x - 40 for x in wet if x > size_ * .85]])
        if first or last < size_: w["path"] = lanes.text([(round(x, 1), round(y, 1)) for x, y in substring(line, first, last).coords]); print("Fluss gekürzt", round(first), round(size_ - last))
    if "lake" in water:
        lake = Polygon(water["lake"]).buffer(0); print("im See", [names[i] for i in range(N) if lake.contains(Point(T(i)))])
    tiles = collections.defaultdict(list)
    for a, b in ed[:B]:
        p = octi(T(a), T(b)); tiles[int((p[0][0] + p[-1][0]) // 1800), int((p[0][1] + p[-1][1]) // 1800)].append(p)
    sections = []
    for (a, b), c in zip(keys, tracks):
        way = []
        for x, y in zip(c, c[1:]):
            for q in octi(T(x), T(y)):
                while len(way) > 1 and abs((way[-1][0] - way[-2][0]) * (q[1] - way[-1][1]) - (way[-1][1] - way[-2][1]) * (q[0] - way[-1][0])) < .5 and (way[-1][0] - way[-2][0]) * (q[0] - way[-1][0]) + (way[-1][1] - way[-2][1]) * (q[1] - way[-1][1]) >= 0: way.pop()
                if not way or q != way[-1]: way.append(q)
        i = 1
        while i < len(way) - 1: # a tiny spike, where the track turns back for a few units, goes away
            (ax, ay), (bx, by), (cx, cy) = way[i - 1:i + 2]; near = min(math.dist(way[i - 1], way[i]), math.dist(way[i], way[i + 1]))
            if near < 13 and (bx - ax) * (cx - bx) + (by - ay) * (cy - by) < -.5 * math.dist(way[i - 1], way[i]) * math.dist(way[i], way[i + 1]): way[i:i + 1] = (octi(way[i + 1], way[i - 1]) if near == math.dist(way[i - 1], way[i]) else octi(way[i - 1], way[i + 1]))[1:-1] # the long leg stays
            i += 1
        ids = sorted(sections_[a, b]); sections.append((way, {kind(i) for i in ids}, ids))
    busstops = [[n, *T(i)] for i, n in enumerate(names) if not isinstance(n, tuple)]; stations = {n: T(i) for i, n in enumerate(names) if isinstance(n, tuple)}; big = {k for n, v in tracks_lines.items() if kind(n) not in "TFW" for k in v}; base = {n: TRAM for n in stations if n not in big and tag != "bahn"}
    roads_ = [p for t in tiles.values() for p in t]; points = [(x, y, STOP) for _, x, y in busstops] + [(*p, base.get(n, lanes.BASE)) for n, p in stations.items()]
    lane, track, sized = lanes.draw(sections, stations, points, roads_, river, kind, base=base)
    pack = dict(stops=busstops, stations=stations, known=list(stations), roads=[dict(path="".join(lanes.text(p) for p in t)) for _, t in sorted(tiles.items())])
    if roads_: split(pack, [[T(ref(a)), T(ref(b))] for a, b in town]) # draws town and regional roads apart
    ends = []; at = np.array([T(i) for i in range(N)]); pieces = [(p, q) for w in roads_ for p, q in zip(w, w[1:])] + [e for t in track for e in exits.polys(t["path"].replace("L", " "))]
    number = {n: i for i, n in enumerate([*[s[0] for s in busstops], *stations])}
    stubs = {}
    for _ in range(2): # the second time every line that leaves knows where the others go
        ends = []
        for source, bus in ((rail_exits, False), (bus_exits.items(), True)):
            for n, away in sorted(source, key=str):
                here = np.array(places[ref(n)]); real = np.mean([np.array(p) - here for _, p in away], 0); stubs.pop((n, bus), None)
                to, cost = exits.choose(T(ref(n)), real / np.hypot(*real), at, pieces + list(stubs.values()), 44 if bus else 6 * STATION * lanes.WIDTH ** .5, 9 if bus else 11); stubs[n, bus] = (T(ref(n)), tuple(to))
                ends.append(dict(stop=number[n], to=to, lines=sorted({r.split("|")[-1] if r[1:2] == "|" and not bus else r for r, _ in away}), **({"bus": True} if bus else {"kind": min({kind(r) for r, _ in away}, key=lanes.ORDER.index)})))
    for k, w in zip(water, wat):
        ways = CFG.get("beyond", {}).get(k, (0, 0)); line = lanes.read(w["path"]); far = 1500 if tag == "bahn" else 4000
        for dx, dy in ways if isinstance(ways[0], tuple) else [ways]:
            if k == "river" and (dx or dy):
                end = max((0, -1), key=lambda i: line[i][0] * dx + line[i][1] * dy)
                while len(line) > 2: # no hook where the last piece runs back
                    a, b = (line[1], line[0]) if end == 0 else (line[-2], line[-1])
                    if (b[0] - a[0]) * dx + (b[1] - a[1]) * dy > -.1: break
                    line.pop(end)
                q = (line[end][0] + dx * far, line[end][1] + dy * far)
                line = [q, *line] if end == 0 else [*line, q]
            elif dx or dy: # the cut edge moves out of sight
                area = Polygon(line).buffer(0); x0, y0, x1, y1 = area.bounds; e = 30 # from the cut on it goes on in full width
                strip = box(x0, y0, x0 + e, y1) if dx < 0 else box(x1 - e, y0, x1, y1) if dx > 0 else box(x0, y0, x1, y0 + e) if dy < 0 else box(x0, y1 - e, x1, y1)
                a0, b0, a1, b1 = area.intersection(strip).bounds; more = box(min(a0, a0 + dx * far), min(b0, b0 + dy * far), max(a1, a1 + dx * far), max(b1, b1 + dy * far))
                line = [(round(x, 1), round(y, 1)) for x, y in area.union(more).simplify(.5).exterior.coords]
        w["path"] = lanes.text(line)
    ships = collections.defaultdict(list); shapes = {k: v for k, v in lakes.load(land).items() if "lake" not in water or k != CFG["lake"][0]}
    for (a, b), (way, kinds, _) in zip(keys, sections):
        if "W" in kinds and shapes: ships[min(shapes, key=lambda k: shapes[k].distance(Point(place[a])))].append(way)
    dry = roads_ + [w for w, kinds, _ in sections if kinds != {"W"}]; radius = [STOP if not isinstance(n, tuple) else sized[n][2] for n in names]
    ponds = lakes.fit(shapes, places, [T(i) for i in range(N)], radius, dry, ships, 13 if tag == "bahn" else 6, (water["river"], 25.6, land.water["river"].coords if hasattr(land.water["river"], "coords") else land.water["river"]) if "river" in water else None)
    for g, _ in ponds.values():
        if g.area > 1500: wat.append(dict(path=lanes.text([(round(x, 1), round(y, 1)) for x, y in g.exterior.coords]), width=.5, area=True))
    print("Seen", {k: v for k, (_, v) in ponds.items()})
    waters = [(LineString(land.water["river"].coords) if hasattr(land.water["river"], "coords") else LineString(land.water["river"]), LineString(lanes.read(wat[list(water).index("river")]["path"])))] if "river" in water else []
    waters += [(shapes[k.split("~")[0]], g) for k, (g, _) in ponds.items() if g.area > 1500]
    for name, way in streams.fit(streams.load(land, CFG.get("rivers", ())), places, [T(i) for i in range(N)], radius, dry, waters, 1500 if tag == "bahn" else 4000): wat.append(dict(path=lanes.text(way), width=streams.WIDTH))
    x0, y0 = P.min(0) - 90; x1, y1 = P.max(0) + 90
    print(tag, "Halte", len(busstops), "Bahnhöfe", len(stations), "Karte", round(x1 - x0), "×", round(y1 - y0), "Enden", len(ends))
    return dict(laneWidth=lanes.WIDTH, viewBox=[round(float(v)) for v in (x0, y0, x1 - x0, y1 - y0)], stops=busstops, stations=[[k[1], *v] for k, v in sized.items()],
                routes=[[name, t, sorted({number[s] for s in list_})] for name, t, list_ in lines], trains=[[name, kind(name), [number[s] for s in list_], *([name.split("|")[1]] if "|" in name else [])] for name, list_ in sorted(tracks_lines.items())],
                roads=pack["roads"], rail=lane, tracks=track, water=wat, exits=ends)

def kind(name): return land.kinds[name]

def carry(edges, kept, place):
    """lines of edges that were dropped move to the way along the edges that are left"""
    near = collections.defaultdict(dict); out = collections.defaultdict(set)
    for a, b in kept: near[a][b] = near[b][a] = math.dist(place[a], place[b])
    def way(a, b):
        heap, best, back = [(0, 0, a)], {a: 0}, {}
        while heap:
            c, _, p = heapq.heappop(heap)
            if p == b: break
            if c > best[p]: continue
            for n, d in near[p].items():
                if c + d < best.get(n, 1e18): best[n] = c + d; back[n] = p; heapq.heappush(heap, (c + d, len(best), n))
        while b in back: yield pair(b, back[b]); b = back[b]
    for (a, b), r in edges.items():
        for e in [(a, b)] if (a, b) in kept else way(a, b): out[e] |= r
    return out

if not os.path.exists(WORK + "/osm.json"): download()
t0 = time.time(); land = data.Land(KEY, CFG, WORK); saved = WORK + "/timetable.pkl"; sources = [ROOT + "scripts/land/" + f for f in ("data.py", "config.py")]
if "--draw" in sys.argv and os.path.exists(saved) and os.path.getmtime(saved) > max(map(os.path.getmtime, sources)): read, extra = pickle.load(open(saved, "rb")); land.__dict__.update(extra)
else:
    read = data.buses(land), data.trains(land); pickle.dump((read, {k: getattr(land, k) for k in ("places", "stations", "kinds")}), open(saved, "wb"))
(routes, bus_lines, pos, edges, leaves), (rail_lines, rail_pos, rail_edges, rail_leaves) = read
# Fast trains leave from the last station before the border as well, even if they do not stop there.
for s, r, lat, lon in CFG.get("onward", ()): rail_leaves.setdefault(s, set()).add((r, land.flat(lon, lat)))
goals = [] # places beyond the border, whatever the platform
def goal(p):
    near = next((g for g in goals if math.dist(g, p) < 2500), None)
    if near is None: goals.append(p)
    return near or p
rail_leaves = {n: {(r, goal(p)) for r, p in v if r != "IC" or n in CFG.get("ic_exits", ()) or n not in {x for k, l in rail_lines.items() if k != "IC" for x in l}} for n, v in rail_leaves.items()}
near_, moved = collections.defaultdict(dict), collections.defaultdict(set)
for a, b in rail_edges: near_[a][b] = near_[b][a] = math.dist(rail_pos[a], rail_pos[b])
def track(a): # way along the rails to every station
    heap, best = [(0, a)], {a: 0}
    while heap:
        c, x = heapq.heappop(heap)
        if c > best[x]: continue
        for y, d in near_[x].items():
            if c + d < best.get(y, 1e18): best[y] = c + d; heapq.heappush(heap, (c + d, y))
    return best
for n, v in rail_leaves.items():
    way = track(n)
    for r, p in v: # only to a station on the way: Friedburg and Oberhofen both lead to Steindorf, but not one through the other
        moved[min((x for x in rail_leaves if any(p == q for _, q in rail_leaves[x]) and way.get(x, 1e18) + math.dist(rail_pos[x], p) < 1.4 * math.dist(rail_pos[n], p) + 1500), key=lambda x: (math.dist(rail_pos[x], p), x), default=n)].add((r, p))
rail_leaves = dict(moved)
# A bus stop at a station and the station are one place.
names = list(pos); tree = cKDTree([pos[n] for n in names]); joined = {}
for n, places in land.places.items(): # the timetables know which stops belong to a station
    for s, own in land.stations.items():
        if places & own and s in rail_pos and n in pos: joined[n] = s
plain = lambda n: re.sub(r" (Bahnhof|Bahnhaltestelle|Lokalbahn|S-Bahn)\b.*$", "", re.sub(r" \(.*\)$", "", n)) # "Steyr Bahnhof (Busterminal)" -> "Steyr"
for s, p in rail_pos.items():
    near = sorted((math.dist(pos[names[j]], p), names[j]) for j in tree.query_ball_point(p, 800) if names[j] not in joined)
    for d, n in near: # the same name, or a stop called station next to it with a shorter or longer name
        same = n == s or plain(n) == s and plain(n) != n and d < 330
        if same or d < 120 and s not in joined.values() and re.search("ahnhof(?![a-zß])|Bahnhaltestelle|Lokalbahn|S-Bahn", n) and "Abzweigung" not in n and (plain(n).startswith(s) or s.startswith(plain(n))): joined[n] = s
print("Bahnhof mit Bushalt", len(joined), "ohne", sorted(set(rail_pos) - set(joined.values())), "| Bahnhof im Namen ohne Bahn", [n for n in pos if n.endswith("Bahnhof") and n not in joined])
# A station far from the stop of the same name says that it is one.
other = {s: s + " Bahnhof" for s in rail_pos if s in pos and joined.get(s) != s}
new = lambda s: other.get(s, s); print("Bahnhof und Halt mit gleichem Namen", sorted(other))
rail_pos = {new(s): p for s, p in rail_pos.items()}; rail_edges = {(new(a), new(b)): r for (a, b), r in rail_edges.items()}; rail_leaves = {new(s): v for s, v in rail_leaves.items()}
rail_lines = {n: {new(s): None for s in v} for n, v in rail_lines.items()}; joined = {n: new(s) for n, s in joined.items()}
trams = {r for r in bus_lines if routes[r][2]}; tramstops = {s for r in trams for s in bus_lines[r]}
to = lambda n: ("r", joined[n]) if n in joined else ("t", n) if n in tramstops else n
place = {**{to(n): p for n, p in pos.items() if n not in joined}, **{("r", n): p for n, p in rail_pos.items()}}
pair = lambda a, b: tuple(sorted((a, b), key=str))
# Trains, trams, mountain railways and ships are drawn as lines of their own.
rails = {pair(("r", a), ("r", b)): set(r) for (a, b), r in rail_edges.items()}; rail_stops = {n: [("r", s) for s in v] for n, v in rail_lines.items()}
tram_used = collections.defaultdict(set); used = collections.defaultdict(set); tram_lines = collections.defaultdict(dict)
for (a, b), r in edges.items():
    if to(a) == to(b): continue
    if r & trams: tram_used[pair(to(a), to(b))] |= {"t|" + routes[x][0] for x in r & trams}
    if r - trams: used[pair(to(a), to(b))] |= r - trams
for r in trams: tram_lines["t|" + routes[r][0]].update({to(s): None for s in bus_lines[r]}); land.kinds["t|" + routes[r][0]] = "T"
def thin(edges):
    code = {k: i for i, k in enumerate(sorted(place, key=str))}; back = list(code)
    return [(back[a], back[b]) for a, b in layout.thin([tuple(sorted((code[a], code[b]))) for a, b in edges], [place[k] for k in back])]
tram_edges = carry(tram_used, set(thin(tram_used)) - {pair(to(a), to(b)) for a, b in CFG.get("tram_skip", ())}, place) if tram_used else {}
# Mountain railways and ships: scripts/land/special/<land>.json, a stop near an existing one is the same stop.
special_edges, special_lines, rack_edges, rack_lines = collections.defaultdict(set), {}, collections.defaultdict(set), {}
special = ROOT + f"scripts/land/special/{KEY}.json"
if os.path.exists(special):
    away = collections.defaultdict(set); known = list(place); at = cKDTree([place[k] for k in known]); label = {k[1] if isinstance(k, tuple) else k: k for k in known}; grown = set()
    for line in json.load(open(special)):
        way = []
        for name, lat, lon in line["stops"]:
            p = land.flat(lon, lat)
            if not land.has(p): way.append(p); continue # goes on beyond the border
            d, i = at.query(p); k = label.get(name) or (known[i] if d < 60 else None) or ("t", name)
            if k in place and math.dist(place[k], p) > 1500: raise SystemExit(f"{name}: two places with one name")
            if k not in place: place[k] = p; label[name] = k
            if not isinstance(k, tuple): grown.add(k)
            way.append(k)
        name = "f|" + line["name"]; land.kinds[name] = {"ship": "W", "train": "R", "tram": "T"}.get(line["kind"], "F"); targets = [(special_edges, special_lines)] + ([(rack_edges, rack_lines)] if line["kind"] in ("rack", "train") else [])
        for e, l in targets:
            inside = [k for k in way if k in place]
            if len(set(inside)) > 1: l[name] = list(dict.fromkeys(inside))
            for a, b in zip(way, way[1:]):
                if a in place and b in place:
                    if a != b: e[pair(a, b)].add(name)
                elif a in place or b in place: away[a if a in place else b].add((name, b if a in place else a))
    # A bus stop with a mountain railway or ship becomes a stop of the bigger kind.
    up = lambda k: ("t", k) if k in grown else k
    old = to; to = lambda n: up(old(n)); place = {up(k): p for k, p in place.items()}
    used = collections.defaultdict(set, {pair(up(a), up(b)): r for (a, b), r in used.items()})
    lift = lambda e: collections.defaultdict(set, {pair(up(a), up(b)): r for (a, b), r in e.items()})
    special_edges, rack_edges = lift(special_edges), lift(rack_edges); special_lines, rack_lines = ({n: [up(k) for k in v] for n, v in x.items()} for x in (special_lines, rack_lines))
def together(*parts):
    out = collections.defaultdict(set)
    for part in parts:
        for e, r in part.items(): out[e] |= r
    return dict(out)
roads = thin(used); town = [e for e, r in used.items() if any(routes[x][1] for x in r)]
everything = together(rails, tram_edges, special_edges); land.kinds.update({"b|town": "TB", "b|regional": "RB"})
townset = set(town); beside = [e for e in roads if e in everything] # a bus on the way of a tram or train gets a lane next to it
for e in beside: everything[e].add("b|town" if e in townset else "b|regional")
roads = [e for e in roads if e not in everything]; town = [e for e in town if e not in everything]
lines = collections.defaultdict(dict)
for r, s in bus_lines.items():
    if r in trams: continue
    name, t, _ = routes[r]; key = (CFG["lines"].get(name, name), t)
    # The same number in two towns is two lines, the same number run by two companies on one road is one.
    same = next((k for k in lines if k[:2] == key and (key[0] == "Schulbus" or set(lines[k]) & {to(x) for x in s})), (*key, r)); lines[same].update({to(x): None for x in s})
lines = [(k[0], k[1], list(v)) for k, v in sorted(lines.items())]
print("Straßen", len(used), "→", len(roads), "Linien", len(lines), "Bims", len(tram_lines), "Halte", len(tramstops), "Abschnitte", len(tram_edges), "Bus daneben", len(beside), "Bergbahnen und Schiffe", len(special_lines), round(time.time() - t0), "s", flush=True)
twice = [n for n, c in collections.Counter(k[1] if isinstance(k, tuple) else k for k in place).items() if c > 1]
if twice: raise SystemExit(f"two stops with one name: {twice}")
out = dict(name=CFG["name"], source=dict(name="; ".join(["Mobilitätsverbünde Österreich OG, Fahrplan 2027", "OpenStreetMap", *CFG.get("sources", ())]), url="https://data.mobilitaetsverbuende.at/"))
stations = {("r", k): v for k, v in rail_leaves.items()}; beyond = {up(k): v for k, v in away.items()} if os.path.exists(special) else {}
leaving = lambda *parts: [(k, v) for x in parts for k, v in x.items()]
if beyond: special_lines.update({n: [k for k, v in beyond.items() if any(m == n for m, _ in v)] for v in beyond.values() for n, _ in v if n not in special_lines})
only = lambda *l: {k: place[k] for x in l for v in x.values() for k in v}
pick = [x for x in ("--rail", "--trams", "--buses") if x in sys.argv] or ["--rail", "--trams", "--buses"]
# A tram that the timetable counts as a railway (Traunseetram) is not on the railway map.
trains = {n: v for n, v in rail_stops.items() if land.kinds[n] != "T"}; tracks = {e: own for e, r in rails.items() if (own := {x for x in r if land.kinds[x] != "T"})}
on = {k for e in tracks for k in e} | {k for v in trains.values() for k in v}
if "--rail" in pick: out["rapid"] = build("bahn", {**{("r", n): p for n, p in rail_pos.items() if ("r", n) in on}, **only(rack_lines)}, [], [], [], together(tracks, rack_edges), {**trains, **rack_lines}, {}, leaving(stations), land)
if "--trams" in pick and tram_lines: out["trams"] = build("bim", {**{("r", n): p for n, p in rail_pos.items()}, **only(tram_lines, special_lines)}, [], [], [], together(rails, tram_edges, special_edges), {**rail_stops, **{n: list(v) for n, v in tram_lines.items()}, **special_lines}, {}, leaving(stations, beyond), land)
if "--buses" in pick: out["buses"] = build("alle", place, roads, town, lines, everything, {**rail_stops, **{n: list(v) for n, v in tram_lines.items()}, **special_lines}, {to(k): v for k, v in leaves.items()}, leaving(stations, beyond), land)
for m in ("rapid", "trams", "buses"):
    if m in out:
        ids = {routes[r][0] for e in leaves.values() for r, _ in e}
        for e in out[m]["exits"]: e["lines"] = sorted({CFG["lines"].get(routes[r][0], routes[r][0]) if r in routes else r for r in e["lines"]})
os.makedirs(ROOT + "src/data/lands", exist_ok=True); path = ROOT + f"src/data/lands/{KEY}.json"
if os.path.exists(path): out = {**json.load(open(path)), **out} # --rail and --buses keep the other map
json.dump(out, open(path, "w"), ensure_ascii=False, separators=(",", ":")); print(round(os.path.getsize(path) / 1e6, 2), "MB", round(time.time() - t0), "s")
