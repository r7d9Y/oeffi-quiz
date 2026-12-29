"""Draw S, REX, CJX and R side by side, as on the regional rail map.

Input is one path per railway section.  Sections that come too close to each other get a new
way first; then every kind of train becomes a lane of its own.
Alone: python3 scripts/region/lanes.py single.json region-buses.json
"""
import collections, heapq, json, math, os, re, sys
from shapely import STRtree
from shapely.geometry import LineString, Point
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/"
ORDER = ["S", "REX", "CJX", "R", "IC", "BB", "F", "T", "TB", "RB", "W"] # F mountain railway, T tram, TB and RB town and regional bus on the same way, W ship
WIDTH, PITCH, GRID = 2.8, 3.2, 6
BASE = 5 # radius of a station
half = lambda kinds: 1.3 if kinds == {"BB"} else (len(kinds) * PITCH - (PITCH - WIDTH)) / 2
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]

def read(path): return [tuple(map(float, p.split())) for p in path[1:].split("L")]
def text(points): return "M" + "L".join(f"{x:.2f}".rstrip("0").rstrip(".") + " " + f"{y:.2f}".rstrip("0").rstrip(".") for x, y in points)

def clashes(sections):
    """pairs of sections that would touch, away from a station they share"""
    lines = [LineString(q) for q, _, _ in sections]; tree = STRtree(lines); out = []
    for i, (q, k, _) in enumerate(sections):
        for j in map(int, tree.query(lines[i].buffer(16))):
            if j <= i: continue
            o, l, _ = sections[j]; part = lines[i].buffer(half(k) + half(l) + .6).intersection(lines[j])
            for c in {q[0], q[-1]} & {o[0], o[-1]}: part = part.difference(Point(c).buffer(14))
            if part.length > 14: out.append((part.length, i, j))
    return sorted(out, reverse=True)

# The rail map has a junction without a station west of Wiener Neustadt; here all trains pass Anemonensee.
MISSING = [("wiener-neustadt-hauptbahnhof", "wiener-neustadt-anemonensee", ("R97", "R98", "REX97")),
           ("wiener-neustadt-anemonensee", "bad-fischau-bahnhof", ("R97", "REX97"))]

def reroute(i, sections, stops, roads, river, room=90, wet=False):
    """shortest calm way on the grid that keeps clear of stops and of other railways"""
    q, k, _ = sections[i]; a, b = q[0], q[-1]; old = LineString(q); w = half(k)
    if old.intersects(river) and not wet or any((b[t] - a[t]) % GRID for t in (0, 1)): return None
    area = old.buffer(room); near = [(Point(p), r) for *p, r in stops if tuple(p) not in (a, b) and area.contains(Point(p))]
    others = [(LineString(o), half(l), [Point(c) for c in {a, b} & {o[0], o[-1]}]) for n, (o, l, _) in enumerate(sections) if n != i and area.intersects(LineString(o))]
    crossing = [LineString(r) for r in roads if area.intersects(LineString(r))]; tree = STRtree(crossing) if crossing else None
    memo = {}
    def step(p, n):
        key = (min(p, n), max(p, n))
        if key in memo: return memo[key]
        line = LineString([p, n]); cost = line.length + .12 * old.distance(Point(n)) * GRID / 6
        if not area.contains(line) or line.distance(river) < 17 + w: cost = None
        elif any(line.distance(s) < r + w + .5 for s, r in near): cost = None
        else:
            for o, h, shared in others:
                if line.distance(o) < w + h + .6 and not any(line.distance(c) < 14 for c in shared): cost = None; break
            if cost is not None and tree is not None:
                for r in tree.query(line):
                    if crossing[r].intersects(line): cost += 5
                    if crossing[r].buffer(1).intersection(line).length > 4: cost += 25
        memo[key] = cost; return cost
    taken = set() # directions in which other railways leave the two stations
    for o, _, shared in others:
        c = list(o.coords)
        for u, v in ((c[0], c[1]), (c[-1], c[-2])):
            if u in (a, b): m = max(abs(v[0] - u[0]), abs(v[1] - u[1])) or 1; taken.add((u, (round((v[0] - u[0]) / m), round((v[1] - u[1]) / m))))
    heap = [(0, a, None)]; best = {(a, None): 0}; back = {}
    while heap:
        c, p, d = heapq.heappop(heap)
        if c > best[p, d]: continue
        if p == b:
            points = [p]; s = (p, d)
            while s in back: s = back[s]; points.append(s[0])
            points.reverse(); out = points[:1]
            for x, y, z in zip(points, points[1:], points[2:]):
                if (y[0] - x[0], y[1] - x[1]) != (z[0] - y[0], z[1] - y[1]): out.append(y)
            return c, out + [b]
        for n, e in enumerate(DIRS):
            turn = 0 if d is None else min((n - d) % 8, (d - n) % 8)
            if turn > 2: continue
            t = (p[0] + e[0] * GRID, p[1] + e[1] * GRID)
            if p == a and (a, e) in taken or t == b and (b, (-e[0], -e[1])) in taken: continue
            s = step(p, t)
            if s is None: continue
            s += c + (0, 10, 26)[turn]
            if s < best.get((t, n), 1e9): best[t, n] = s; back[t, n] = (p, d); heapq.heappush(heap, (s, t, n))
    return None

def offset(points, d, before=None, after=None):
    """parallel line at distance d; `before` and `after` are the neighbouring points beyond the ends"""
    full = ([before] if before else []) + points + ([after] if after else []); out = []
    unit = lambda p, q: ((q[0] - p[0]) / math.dist(p, q), (q[1] - p[1]) / math.dist(p, q))
    for p in points:
        i = full.index(p, 1 if before and p == points[0] else 0); u = unit(full[i - 1], p) if i else None; v = unit(p, full[i + 1]) if i + 1 < len(full) else None
        u, v = u or v, v or u; n = (-u[1] - v[1], u[0] + v[0]); m = n[0] ** 2 + n[1] ** 2
        if m < .6: n, m = (-v[1], v[0]), 1; f = d
        else: f = 2 * d / m
        out.append((p[0] + n[0] * f, p[1] + n[1] * f))
    return out

def lanes(rail, stations, stops, roads, water, log=print):
    region = json.load(open(ROOT + "src/data/networks/ostregion.json"))
    names = {r["id"]: r["name"] for r in region["routes"] if r["mode"] == "rail"}
    kind = lambda i: m[0] if (m := re.match("BB|CJX|REX|R|S", names[i])) else "R" # excursion trains have a name
    # Every train that passes a section, whether it stops there or not, as on the rail map.
    passing, station = collections.defaultdict(set), {v: k for k, v in stations.items()}
    for g in region["map"]["segments"]:
        if g.get("stopIds"):
            ends = frozenset(k if k in stations else "city" for k in g["stopIds"])
            passing[ends] |= {i for i in g["routeIds"] if i in names}
    sections = []
    for x in rail:
        q = read(x["path"]); ids = sorted(passing[frozenset(station.get(c, "city") for c in (q[0], q[-1]))] | set(x["routes"]))
        sections.append((q, {kind(i) for i in ids}, ids))
    points = [(x, y, 2.8) for _, x, y in stops] + [(x, y, 5) for x, y in stations.values()]
    river = LineString(max((read(w["path"].replace(",", " ")) for w in water if w["width"] > 20), key=len))
    # Both stations on the same bank, but the way between them cuts a bend of the river.
    bed = max(w["width"] for w in water) / 2
    for i, (q, k, r) in enumerate(sections):
        line = LineString(q); cut = line.intersection(river)
        if line.distance(river) < bed + half(k) and len(getattr(cut, "geoms", [] if cut.is_empty else [cut])) % 2 == 0:
            way = reroute(i, sections, points, roads, river, 150, True)
            log("Bahn im Fluss", [station.get(c) for c in (q[0], q[-1])], "neu" if way else "bleibt")
            if way: sections[i] = (way[1], k, r)
    find = lambda slug: next(v for k, v in stations.items() if k.endswith(":" + slug))
    for u, v, lines in MISSING:
        ids = sorted(i for i, n in names.items() if n in lines)
        sections.append(([find(u), find(v)], {kind(i) for i in ids}, ids))
        way = reroute(len(sections) - 1, sections, points, roads, river, 150)
        if not way: raise SystemExit(f"no way {u} – {v}")
        sections[-1] = (way[1], *sections[-1][1:])
    return draw(sections, stations, points, roads, river, kind, log)

def draw(sections, stations, points, roads, river, kind, log=print, base={}):
    """sections: (points, kinds, routes); returns the lanes, the tracks below them and the stations with their size;
    base: radius of stations that are smaller than BASE"""
    for _ in range(4):
        found = clashes(sections); log("Bahnen zu nah", [round(c[0]) for c in found])
        done = set()
        for _, i, j in found:
            if done & {i, j}: continue
            options = [(r[0] - LineString(sections[k][0]).length, k, r[1]) for k in (i, j) if (r := reroute(k, sections, points, roads, river))]
            if options: _, k, way = min(options); sections[k] = (way, *sections[k][1:]); done.add(k)
        if not done: break
    # Neighbouring sections of a line run in the same direction, so that lanes keep their side.
    at = collections.defaultdict(list)
    for i, (q, _, _) in enumerate(sections): at[q[0]].append((i, 0)); at[q[-1]].append((i, 1))
    pair = {}
    for c, ends in at.items():
        options = []
        for x in range(len(ends)):
            for y in range(x):
                (i, s), (j, t) = ends[x], ends[y]; p = sections[i][0][-2 if s else 1]; q = sections[j][0][-2 if t else 1]
                straight = -((p[0] - c[0]) * (q[0] - c[0]) + (p[1] - c[1]) * (q[1] - c[1])) / math.dist(p, c) / math.dist(q, c)
                if straight > -.5: options.append((len(set(sections[i][2]) & set(sections[j][2])) + straight, (i, s), (j, t)))
        for _, x, y in sorted(options, reverse=True):
            if x not in pair and y not in pair: pair[x] = y; pair[y] = x
    flip = {}
    for i in range(len(sections)):
        if i in flip: continue
        flip[i] = False; todo = [i]
        while todo:
            a = todo.pop()
            for s in (0, 1):
                if (a, s) in pair and pair[a, s][0] not in flip: b, t = pair[a, s]; flip[b] = flip[a] ^ (s == t); todo.append(b)
    out = []
    for i, (q, kinds, routes) in enumerate(sections):
        beyond = lambda s: (lambda e: sections[e[0]][0][-2 if e[1] else 1] if e else None)(pair.get((i, s)))
        before, after = beyond(0), beyond(1); r = q
        if flip[i]: r = q[::-1]; before, after = after, before
        row = [k for k in ORDER if k in kinds]
        for n, k in enumerate(row):
            d = (n - (len(row) - 1) / 2) * PITCH
            out.append(dict(kind=k, path=text(offset(r, d, before, after)), routes=[x for x in routes if kind(x) == k]))
    size = {}
    for c, ends in at.items():
        h = max(half(sections[i][1]) for i, _ in ends)
        size[c] = h
    return out, [dict(path=text(q), half=round(half(k), 2), routes=r) for q, k, r in sections], {k: [*v, round(h + .4, 1) if (h := size.get(tuple(v), 0)) > base.get(k, BASE) else base.get(k, BASE)] for k, v in stations.items()}

def apply(pack):
    roads = [read("M" + p) for t in pack["roads"] for p in t["path"][1:].split("M")]
    pack["rail"], pack["tracks"], pack["stations"] = lanes(pack["rail"], {k: tuple(v[:2]) for k, v in pack["stations"].items()}, pack["stops"], roads, pack["water"])
    return pack
if __name__ == "__main__":
    json.dump(apply(json.load(open(sys.argv[1]))), open(sys.argv[2], "w"), ensure_ascii=False, separators=(",", ":"))
