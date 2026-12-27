"""Timetables, border and water of one Bundesland."""
import collections, csv, glob, io, json, math, os, re, zipfile
import numpy as np
from multiprocessing import Pool
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
from shapely.prepared import prep
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/"
KIND = re.compile(r"(CJX|REX|R|S)\d*")

class Land:
    def __init__(self, key, cfg, work):
        self.key, self.cfg, self.work = key, cfg, work
        self.kx = math.cos(math.radians(cfg["lat"])) * 111320
        self.osm = json.load(open(work + "/osm.json"))["elements"]
        flat = lambda e: LineString([self.flat(p["lon"], p["lat"]) for p in e["geometry"]])
        area = lambda e: unary_union(list(polygonize(unary_union([flat(m) for m in e["members"] if m["type"] == "way" and m["role"] != "inner"]))))
        self.border = area(next(e for e in self.osm if e["tags"].get("ISO3166-2") == cfg["iso"]))
        self.inside = prep(self.border.buffer(30)); self.water = {}
        if cfg.get("lake"):
            name, s, n, w, e = cfg["lake"]
            lake = area(next(x for x in self.osm if x["type"] == "relation" and name in x["tags"].get("name", "")))
            lake = lake.intersection(box(*self.flat(w, n), *self.flat(e, s))).buffer(900).buffer(-2100).buffer(1200) # without moles and narrow bays
            self.water["lake"] = max(getattr(lake, "geoms", [lake]), key=lambda g: g.area)
        if cfg.get("river"):
            _, pattern, (south, north) = cfg["river"]
            line = join([flat(e) for e in self.osm if e["type"] == "way" and re.search(pattern, e["tags"]["name"])])
            line = line.intersection(box(-1e9, -north * 110574, 1e9, -south * 110574))
            if "lake" in self.water: line = line.difference(self.water["lake"])
            self.water["river"] = max(getattr(line, "geoms", [line]), key=lambda g: g.length)
    def __getstate__(self): return dict(cfg=self.cfg, kx=self.kx, border=self.border) # what the readers of the files need
    def __setstate__(self, state): self.__dict__.update(state); self.inside = prep(self.border.buffer(30))
    def flat(self, lon, lat): return lon * self.kx, -lat * 110574
    def has(self, p): return self.inside.contains(Point(p))
    def full(self, n):
        names = self.cfg["names"]
        if n in names: return names[n]
        for p, q in self.cfg.get("rules", ()): n = re.sub(p, q, n)
        for p, q in ((r"\bAbzw\.", "Abzweigung"), (r"\bHbf\b\.?", "Hauptbahnhof"), (r"\bBhf\b\.?|\bBf\.", "Bahnhof"), (r"([a-zäöüß])str\.?(?=\W|$)", r"\1straße"), (r"\bStr\.?(?=\W|$)", "Straße"),
                     (r"\bi\. ?M\.", "im Montafon"), (r"\ba\. ?A\.", "am Arlberg"), (r"\bGh\b\.?", "Gasthaus"), (r"\bFa\.", "Firma"), (r"\bSt\.(?=[A-ZÄÖÜ])", "St. "), (r"\bSen\.", "Senioren")):
            n = re.sub(p, q, n)
        return re.sub(r"\s+", " ", n).strip()

def join(pieces):
    """one line out of the pieces of a river, across small gaps in the map data"""
    todo = [list(p.coords) for p in pieces]; line = todo.pop(max(range(len(todo)), key=lambda i: len(todo[i])))
    while todo:
        d, i, end, turn = min((math.dist(line[-end], p[-turn]), i, end, turn) for i, p in enumerate(todo) for end in (0, 1) for turn in (0, 1))
        if d > 2500: break
        p = todo.pop(i); p = p[::-1] if turn == end else p
        line = line + p if end else p + line
    return LineString(line)

def rows(z, name): return csv.DictReader(io.TextIOWrapper(z.open(name + ".txt"), encoding="utf-8-sig"))
def newest(pattern): return sorted(glob.glob(ROOT + pattern))[-1]
def area(stop_id): return ":".join(stop_id.split(":")[:3]) if re.match(r"[a-z]{2}:\d+:\d+", stop_id) else stop_id

def read_stops(z, land):
    """platform -> (name of its place, place, position). Platforms like "Bus + SEV" take the name of the stop they belong to."""
    out = [s for s in rows(z, "stops") if s["stop_lat"]]; names = collections.defaultdict(collections.Counter)
    main = {s["stop_id"]: s["stop_name"] for s in out if s.get("location_type") == "1"}
    for s in out: names[area(s["stop_id"])][s["stop_name"]] += 1
    def name(s):
        own, place = s["stop_name"], area(s["stop_id"]); parent = main.get(s.get("parent_station") or "") or main.get(place)
        return parent or own
    return {s["stop_id"]: (land.full(name(s)), area(s["stop_id"]), land.flat(float(s["stop_lon"]), float(s["stop_lat"]))) for s in out}

def patterns(z, keep):
    """(route, stops) -> [trips, shape] for all trips of the year"""
    trips = {t["trip_id"]: (t["route_id"], t.get("shape_id")) for t in rows(z, "trips") if t["route_id"] in keep}
    calls = collections.defaultdict(list)
    for c in rows(z, "stop_times"):
        if c["trip_id"] in trips and c["stop_id"]: calls[c["trip_id"]].append((int(c["stop_sequence"]), c["stop_id"]))
    out = {}
    for t, c in calls.items():
        r, shape = trips[t]; out.setdefault((r, tuple(s for _, s in sorted(c))), [0, shape])[0] += 1
    return out

_state = {}
def _follow(item):
    """edges along the drawn way of a trip, including every platform it passes"""
    (seq, shape, tram) = item; P, names, tree, shapes, idx = (_state[k] for k in ("P", "names", "tree", "shapes", "idx")); ids = [idx[s] for s in seq]; L = shapes.get(shape)
    if L is None or len(L) < 3: return list(zip(ids, ids[1:]))
    L = L[np.r_[True, np.hypot(*(L[1:] - L[:-1]).T) > .01]]; A = L[:-1]; D = L[1:] - A; ln = np.hypot(*D.T); cum = np.r_[0, np.cumsum(ln)]
    def proj(p):
        t = np.clip(((p - A) * D).sum(1) / ln ** 2, 0, 1); q = A + D * t[:, None]; return np.hypot(*(q - p).T), cum[:-1] + t * ln
    pos, low = [], 0
    for i in ids:
        d, at = proj(P[i]); ok = at >= low - 30; near = d[ok].min() if ok.any() else 1e9
        if near < 300: low = at[np.where(ok & (d < near + 8))[0][0]]
        pos.append(low)
    s = np.linspace(0, cum[-1], int(cum[-1] // 15) + 2); pts = np.c_[np.interp(s, cum, L[:, 0]), np.interp(s, cum, L[:, 1])]; passing = []
    for c in sorted({j for x in tree.query_ball_point(pts, 26) for j in x}):
        d, at = proj(P[c]); last = -1e9
        for k in np.where(d < 18)[0]:
            if at[k] - last > 150: passing.append((at[k], c)); last = at[k]
    if tram: passing = [x for x in passing if x[1] in _state["tram"]] # trams do not pass through stops of buses
    passing.sort(); out = []
    for a, pa, b, pb in zip(ids, pos, ids[1:], pos[1:]):
        way = [a, *[c for q, c in passing if pa + 20 < q < pb - 20 and names[c] not in (names[a], names[b])], b]; out += list(zip(way, way[1:]))
    return out

def _feed(job):
    """the bus lines of one file inside the border"""
    land, pattern, k = job; cfg = land.cfg; z = zipfile.ZipFile(newest(pattern)); agency = {a["agency_id"]: a["agency_name"] for a in rows(z, "agency")}; pre = f"{k}|"
    routes = {r["route_id"]: (r["route_short_name"] or r["route_long_name"], bool(re.search(cfg["town"], f'{agency[r["agency_id"]]} | {r["route_short_name"]} | {r["route_long_name"]}') or cfg.get("town_lines") and re.search(cfg["town_lines"], r["route_short_name"] + " " + r["route_long_name"])), r["route_type"] == "0")
              for r in rows(z, "routes") if (r["route_type"] in ("3", "715") or r["route_type"] == "0" and not re.fullmatch(cfg.get("not_tram", ""), r["route_short_name"])) and not re.search("Schienenersatz|Ersatzverkehr|Anrufsammel", r["route_long_name"]) and not (cfg.get("skip") and re.fullmatch(cfg["skip"], r["route_short_name"]))}
    stops = read_stops(z, land); inside = {s for s, (_, _, p) in stops.items() if land.has(p)}
    runs, leaves = collections.defaultdict(set), collections.defaultdict(set)
    for (r, seq), (_, shape) in patterns(z, routes).items():
        run = []; here = pre + r
        for i, s in enumerate((*seq, None)):
            if s in inside:
                if i and not run and seq[i - 1] not in inside: leaves[s].add((here, stops[seq[i - 1]][2]))
                run.append(s); continue
            if run:
                runs[tuple(run), pre + (shape or "")].add(here)
                if s: leaves[run[-1]].add((here, stops[s][2]))
            run = []
    want = {sh for _, sh in runs}; raw = collections.defaultdict(list)
    for p in rows(z, "shapes"):
        if pre + p["shape_id"] in want: raw[pre + p["shape_id"]].append((int(p["shape_pt_sequence"]), *land.flat(float(p["shape_pt_lon"]), float(p["shape_pt_lat"]))))
    used = {s for seq, _ in runs for s in seq}
    return {pre + r: v for r, v in routes.items()}, {s: stops[s] for s in used}, dict(runs), dict(leaves), {k: np.array([q[1:] for q in sorted(v)]) for k, v in raw.items()}

def _osm(land, file):
    """bus lines that no Verbund publishes: scripts/land/special/<file>"""
    routes, stops, runs, leaves = {}, {}, collections.defaultdict(set), collections.defaultdict(set)
    for i, line in enumerate(json.load(open(ROOT + "scripts/land/special/" + file))["lines"]):
        r = f"{file}|{i}"; routes[r] = (line["name"], True, False); run = []; before = None
        for name, lat, lon in (*line["stops"], (None, 0, 0)):
            p = land.flat(lon, lat); s = f"{file}|{name}|{lat}"
            if name and land.has(p):
                stops[s] = (land.full(name), f"{file}|{name}", p)
                if not run and before: leaves[s].add((r, before))
                run.append(s); before = None; continue
            if run:
                runs[tuple(run), ""].add(r)
                if name: leaves[run[-1]].add((r, p))
            run = []; before = p
    return routes, stops, dict(runs), dict(leaves), {}

def buses(land):
    """bus and tram lines of all files, as number -> (name, town bus, tram); a place that several files know keeps the name of the first one"""
    files = [land.cfg["gtfs"]] if isinstance(land.cfg["gtfs"], str) else land.cfg["gtfs"]
    with Pool(min(4, len(files))) as pool: feeds = pool.map(_feed, [(land, p, k) for k, p in enumerate(files)], chunksize=1)
    feeds += [_osm(land, f) for f in land.cfg.get("osm_lines", ())]
    routes, stops, runs, leaving, shapes, first = {}, {}, collections.defaultdict(set), collections.defaultdict(set), {}, {}
    for r, st, ru, le, sh in feeds:
        known = {place: n for place, n in first.items()}
        for s, (n, place, p) in st.items():
            n = known.get(place, n); first.setdefault(place, n); stops.setdefault(s, (n, p))
        routes.update(r); shapes.update(sh)
        for k, v in ru.items(): runs[k] |= v
        for k, v in le.items(): leaving[k] |= v
    leaves = collections.defaultdict(set)
    for s, v in leaving.items(): leaves[stops[s][0]] |= v
    land.places = collections.defaultdict(set)
    for place, n in first.items(): land.places[n].add(place)
    used = sorted({s for (seq, _) in runs for s in seq}); idx = {s: i for i, s in enumerate(used)}; P = np.array([stops[s][1] for s in used]); names = [stops[s][0] for s in used]
    _state.update(P=P, names=names, tree=cKDTree(P), idx=idx, shapes=shapes)
    items = [(*k, any(routes[r][2] for r in v)) for k, v in runs.items()]; _state["tram"] = {idx[s] for k in items if k[2] for s in k[0]}
    with Pool(5) as pool: ways = pool.map(_follow, items, chunksize=20)
    edges = collections.defaultdict(set); lines = collections.defaultdict(dict)
    for item, way in zip(items, ways):
        for r in runs[item[:2]]:
            for s in item[0]: lines[r].setdefault(stops[s][0])
            for a, b in way:
                if names[a] != names[b]: edges[tuple(sorted((names[a], names[b])))].add(r)
    at = collections.defaultdict(list)
    for n, p in zip(names, P): at[n].append(p)
    far = {n: round(max(math.dist(a, b) for a in p for b in p)) for n, p in at.items()}
    print("Buslinien", len(lines), "Halte", len(at), "Kanten", len(edges), "weit auseinander", {n: v for n, v in far.items() if v > 600})
    return routes, lines, {n: tuple(np.mean(p, 0)) for n, p in at.items()}, edges, leaves

def trains(land):
    """lines, stations, sections and border crossings; land.kinds says how each line is drawn"""
    extra = land.cfg.get("rail_gtfs", {}); files = {"*_gtfs_evu_*.zip": {}, **(extra if isinstance(extra, dict) else {p: {} for p in extra})}; runs = collections.Counter(); leaves = collections.defaultdict(set); where = collections.defaultdict(list); land.kinds, land.stations = {}, collections.defaultdict(set)
    feeds = []
    for pattern, own in files.items():
        z = zipfile.ZipFile(newest(pattern)); stops = read_stops(z, land)
        routes = {r["route_id"]: r["route_short_name"] for r in rows(z, "routes") if r["route_type"] == "2" and own.get(r["route_short_name"], ()) is not None}
        feeds.append((own, stops, routes, {k: v for k, v in patterns(z, routes).items() if any(land.has(stops[s][2]) for s in k[1])}))
    # "Leonding Lokalbahn" and the ÖBB station Leonding are two stations, elsewhere the addition is not needed.
    short = lambda n: re.sub(r" (Bahnhof|Bahnhaltestelle|Bahnhst|Bahnst|Haltestelle)$", "", n); raw = {(short(stops[s][0]), stops[s][1], stops[s][2]) for _, stops, _, pats in feeds for _, seq in pats for s in seq if land.has(stops[s][2])}
    bare = collections.defaultdict(list)
    for n, _, p in raw: bare[re.sub(r" Lokalbahn$", "", n)].append((n, p))
    alone = {b for b, v in bare.items() if len({n for n, _ in v}) == 1 or max(math.dist(p, q) for _, p in v for _, q in v) < 300}
    def station(n):
        n = short(n); b = re.sub(r" Lokalbahn$", "", n); return b if b in alone else n
    for own, stops, routes, pats in feeds:
        for (r, seq), (n, _) in pats.items():
            name, kind = own.get(routes[r]) or ((routes[r], KIND.fullmatch(routes[r])[1]) if KIND.fullmatch(routes[r]) else ("IC", "IC")); land.kinds[name] = kind; run = []; seq = [s for s in seq if not re.search(land.cfg.get("no_stop", "^$"), stops[s][0])]
            for i, s in enumerate((*seq, None)):
                if s and land.has(stops[s][2]):
                    here = station(stops[s][0]); where[here].append(stops[s][2]); land.stations[here].add(stops[s][1])
                    if i and not run and not land.has(stops[seq[i - 1]][2]): leaves[here].add((name, stops[seq[i - 1]][2]))
                    run.append(here); continue
                if run:
                    runs[name, tuple(run)] += n
                    if s: leaves[run[-1]].add((name, stops[s][2]))
                run = []
    where = {n: sorted(set(p)) for n, p in where.items()}
    pos = {n: tuple(np.mean(p, 0)) for n, p in where.items()}
    # Express trains follow the stopping trains: long edges go if short ones lead the same way.
    edges = {tuple(sorted(e)) for _, r in runs for e in zip(r, r[1:]) if e[0] != e[1]}; near = collections.defaultdict(dict)
    for a, b in edges: near[a][b] = near[b][a] = math.dist(pos[a], pos[b])
    only = collections.defaultdict(set) # long-distance trains have no tracks of their own
    for name, r in runs:
        for e in zip(r, r[1:]): only[tuple(sorted(e))].add(name)
    def way(a, b, skip, limit):
        import heapq
        heap, seen = [(0, a, (a,))], set()
        while heap:
            c, p, path = heapq.heappop(heap)
            if p == b: return path
            if p in seen: continue
            seen.add(p)
            for n, d in near[p].items():
                if not (skip and {p, n} == {a, b}) and c + d <= limit: heapq.heappush(heap, (c + d, n, (*path, n)))
    for a, b in sorted(edges, key=lambda e: -near[e[0]][e[1]]):
        d = near[a][b]
        far = only[a, b] <= {"IC"}
        if way(a, b, True, d * 2.2 + 2000 if far else d * 1.12 + 300): del near[a][b], near[b][a]
    out, lines = collections.defaultdict(set), collections.defaultdict(dict)
    for (name, run), n in sorted(runs.items()):
        for s in run: lines[name].setdefault(s)
        for a, b in zip(run, run[1:]):
            if a != b:
                path = way(a, b, False, near[a].get(b, math.dist(pos[a], pos[b]) * 3 + 5000))
                for e in zip(path, path[1:]): out[tuple(sorted(e))].add(name)
    for name, a, b in land.cfg.get("through", ()):
        path = way(a, b, False, 1e9)
        for e in zip(path, path[1:]): out[tuple(sorted(e))].add(name)
    # Long-distance trains only appear where no local train runs.
    local = {s for k, v in lines.items() if k != "IC" for s in v}
    for e, k in out.items():
        if len(k) > 1: k.discard("IC")
    if "IC" in lines:
        rest = {s for e, k in out.items() if "IC" in k for s in e}; lines["IC"] = {s: None for s in lines["IC"] if s in rest}
        if not lines["IC"]: del lines["IC"]
    leaves = {k: v for k, v in leaves.items() if (k in land.cfg.get("ic_exits", ()) or not ({n for n, _ in v} <= {"IC"} and k in local)) and not any(k == a for _, a, _ in land.cfg.get("through", ()))}
    print("Bahn", {k: len(v) for k, v in lines.items()}, "Abschnitte", len(out), "nur Fernzug", sorted(set(pos) - local))
    return lines, pos, out, leaves
