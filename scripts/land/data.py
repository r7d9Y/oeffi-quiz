"""Timetables, border and water of one Bundesland."""
import collections, csv, glob, heapq, io, json, math, os, re, urllib.parse, urllib.request, zipfile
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
        # Municipalities whose stops get the full name: "St. Martin" is one near Lofer and another in the Tennengebirge.
        self.towns = []
        for e in self.osm if cfg.get("towns") else ():
            full = e["tags"].get("name", "").replace("Sankt ", "St. ")
            if e["tags"].get("admin_level") == "8" and re.match(rf"({cfg['towns']}) (am|an|bei|im|in) ", full): self.towns.append((re.split(" (?:am|an|bei|im|in) ", full)[0], full, area(e).buffer(1200)))
        self.inside = prep(self.border.buffer(30)); self.water = {}
        if cfg.get("lake"):
            name, s, n, w, e, *fine = cfg["lake"]; r = fine[0] if fine else 1200 # radius of what is smoothed away, less for a narrow lake
            lake = area(next(x for x in self.osm if x["type"] == "relation" and name in x["tags"].get("name", "")))
            lake = lake.intersection(box(*self.flat(w, n), *self.flat(e, s))).buffer(.75 * r).buffer(-1.75 * r).buffer(r) # without moles and narrow bays
            self.water["lake"] = max(getattr(lake, "geoms", [lake]), key=lambda g: g.area)
        if cfg.get("river"):
            _, pattern, (south, north) = cfg["river"]
            low, high = -north * 110574, -south * 110574; pieces = [flat(e) for e in self.osm if e["type"] == "way" and re.search(pattern, e["tags"]["name"])]; parts = [[]]
            for x, y in LineString(join([p for p in pieces if any(low <= y <= high for _, y in p.coords)])).coords: # an intersection would cut the river where two pieces overlap
                if low <= y <= high: parts[-1].append((x, y))
                elif parts[-1]: parts.append([])
            line = LineString(max(parts, key=len))
            if "lake" in self.water: line = line.difference(self.water["lake"])
            self.water["river"] = max(getattr(line, "geoms", [line]), key=lambda g: g.length)
    def __getstate__(self): return dict(cfg=self.cfg, kx=self.kx, border=self.border, towns=self.towns) # what the readers of the files need
    def __setstate__(self, state): self.__dict__.update(state); self.inside = prep(self.border.buffer(30))
    def flat(self, lon, lat): return lon * self.kx, -lat * 110574
    def has(self, p): return self.inside.contains(Point(p))
    def town(self, n, p):
        for short, full, land in self.towns:
            if (n == short or n.startswith(short + " ")) and not n.startswith(full) and land.contains(Point(p)): return full + n[len(short):]
        return n
    def full(self, n):
        names = self.cfg["names"]
        if n in names: return names[n]
        for p, q in self.cfg.get("rules", ()): n = re.sub(p, q, n)
        for p, q in ((r"\bAbzw\.", "Abzweigung"), (r"\bHbf\b\.?", "Hauptbahnhof"), (r"\bBhf\b\.?|\bBf\.", "Bahnhof"), (r"([a-zäöüß])str\.?(?=\W|$)", r"\1straße"), (r"\bStr\.?(?=\W|$)", "Straße"),
                     (r"\bi\. ?M\.", "im Montafon"), (r"\ba\. ?A\.", "am Arlberg"), (r"\bG[hH]\b\.?", "Gasthaus"), (r"\bVS\b", "Volksschule"), (r"\bNMS\b", "Neue Mittelschule"), (r"\bBH\b", "Bezirkshauptmannschaft"), (r"\bEKZ\b", "Einkaufszentrum"), (r"\bvlg\b\.?", "vulgo"), (r"\bFa\.", "Firma"), (r"\bSt\.(?=[A-ZÄÖÜ])", "St. "), (r"\bSen\.", "Senioren")):
            n = re.sub(p, q, n)
        return re.sub(r"\s+", " ", n).strip()

def join(pieces):
    """the longest way along the pieces of a river, across small gaps in the map data and without its side arms"""
    code = {}; near = collections.defaultdict(dict); key = lambda p: code.setdefault((round(p[0]), round(p[1])), len(code))
    for p in pieces:
        a, b = key(p.coords[0]), key(p.coords[-1])
        if a != b and p.length < near[a].get(b, (1e18,))[0]: near[a][b] = (p.length, list(p.coords)); near[b][a] = (p.length, list(p.coords)[::-1])
    at = {i: p for p, i in code.items()}
    for a, p in at.items():
        for b, q in at.items():
            if a != b and b not in near[a] and math.dist(p, q) < 2500: near[a][b] = (20 * math.dist(p, q), [p, q])
    def run(start):
        heap, best, back = [(0, start)], {start: 0}, {}
        while heap:
            d, x = heapq.heappop(heap)
            if d > best[x]: continue
            for y, (w, _) in near[x].items():
                if d + w < best.get(y, 1e18): best[y] = d + w; back[y] = x; heapq.heappush(heap, (d + w, y))
        far = max(best, key=lambda x: math.dist(at[x], at[start])); way = [far]
        while way[-1] in back: way.append(back[way[-1]])
        return way
    ways = [run(run(p)[0]) for p in {run(x)[0] for x in at}]; way = max(ways, key=lambda w: math.dist(at[w[0]], at[w[-1]]))
    line = [at[way[0]]]
    for a, b in zip(way, way[1:]): line += near[a][b][1][1:]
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
    at = {s["stop_id"]: land.flat(float(s["stop_lon"]), float(s["stop_lat"])) for s in out}
    own = land.cfg.get("platforms", {}) # one stop of the timetable that is several places in reality
    return {i: (own[i], i, p) if i in own else (land.town(land.full(name(s)), p), area(i), p) for s in out for i in [s["stop_id"]] for p in [at[i]]}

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
    def number(r):
        text = f'{agency[r["agency_id"]]} | {r["route_short_name"]} | {r["route_long_name"]}'
        for pattern, name in cfg.get("line_names", ()):
            if re.fullmatch(pattern, text): return re.fullmatch(pattern, text).expand(name)
        return r["route_short_name"] or r["route_long_name"]
    routes = {r["route_id"]: (number(r), bool(re.search(cfg["town"], f'{agency[r["agency_id"]]} | {r["route_short_name"]} | {r["route_long_name"]}') or cfg.get("town_lines") and re.search(cfg["town_lines"], r["route_short_name"] + " " + r["route_long_name"])), r["route_type"] == "0")
              for r in rows(z, "routes") if (r["route_type"] in ("3", "715") or r["route_type"] == "0" and not re.fullmatch(cfg.get("not_tram", ""), r["route_short_name"])) and not re.search("Schienenersatz|Ersatzverkehr|Anrufsammel", r["route_long_name"]) and not (cfg.get("skip") and re.fullmatch(cfg["skip"], r["route_short_name"]))}
    stops = read_stops(z, land); inside = {s for s, (_, _, p) in stops.items() if land.has(p)}
    runs, leaves = collections.defaultdict(set), collections.defaultdict(set); abroad = {}
    def away(a, b):
        """a long ride without a stop that leaves the Land on its way, like Lienz - Innsbruck through South Tyrol"""
        if (a, b) not in abroad: line = LineString([stops[a][2], stops[b][2]]); abroad[a, b] = line.length > 15000 and line.difference(land.border).length > .3 * line.length
        return abroad[a, b]
    for (r, seq), (_, shape) in patterns(z, routes).items():
        run = []; here = pre + r
        for i, s in enumerate((*seq, None)):
            if s in inside:
                if run and away(run[-1], s): leaves[run[-1]].add((here, stops[s][2])); leaves[s].add((here, stops[run[-1]][2])); runs[tuple(run), pre + (shape or "")].add(here); run = []
                elif i and not run and seq[i - 1] not in inside: leaves[s].add((here, stops[seq[i - 1]][2]))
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

def municipalities(land, points):
    """municipality of each point from OpenStreetMap, asked once and kept in the work folder"""
    path = land.work + "/gemeinden.json"; known = json.load(open(path)) if os.path.exists(path) else {}
    key = lambda p: f"{-p[1] / 110574:.4f},{p[0] / land.kx:.4f}"; todo = sorted({key(p) for p in points} - set(known))
    if todo:
        query = "[out:json][timeout:90];" + "".join(f'is_in({k})->.a;make mark at="{k}";out;rel(pivot.a)["boundary"="administrative"]["admin_level"="8"];out tags;' for k in todo)
        request = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": query}).encode(), {"User-Agent": "transit-map-builder/1.0"}); here = None
        with urllib.request.urlopen(request, timeout=120) as answer:
            for e in json.load(answer)["elements"]:
                if e["type"] == "mark": here = e["tags"]["at"]
                else: known[here] = re.sub(r"\bSankt\b", "St.", e["tags"]["name"])
        json.dump(known, open(path, "w"), ensure_ascii=False, indent=0)
    return [known.get(key(p), "") for p in points]

def apart(land, stops, far=800):
    """platform -> new name, where one name stands for different places: "Reith Ort (Paldau)" and "Reith Ort (Sölk)\""""
    named = collections.defaultdict(list); groups = []; out = {}
    for s, (n, p) in sorted(stops.items()): named[n].append((s, p))
    for n, v in named.items():
        parts = []
        for x in v:
            near = [c for c in parts if any(math.dist(x[1], y[1]) < far for y in c)]; parts = [c for c in parts if c not in near] + [sum(near, []) + [x]]
        if len(parts) > 1: groups.append((n, parts))
    middle = lambda c: tuple(np.mean([p for _, p in c], 0)); where = iter(municipalities(land, [middle(c) for _, parts in groups for c in parts])) if groups else iter(())
    for n, parts in groups:
        label = [next(where) for _ in parts]; same = [i for i, l in enumerate(label) if not l or label.count(l) > 1]
        for i in same: # the same municipality: by direction
            others = np.mean([middle(parts[j]) for j in range(len(parts)) if j != i], 0); d = np.array(middle(parts[i])) - others
            side = ("Ost" if d[0] > 0 else "West") if abs(d[0]) > abs(d[1]) else ("Süd" if d[1] > 0 else "Nord"); label[i] = f"{label[i]} {side}".strip()
        for c, l in zip(parts, label):
            for s, _ in c: out[s] = f"{n} ({l})"
    print("gleicher Name, andere Orte", {n: sorted({out[c[0][0]][len(n) + 2:-1] for c in parts}) for n, parts in groups})
    return out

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
    for s, n in apart(land, {s: stops[s] for seq, _ in runs for s in seq}).items(): stops[s] = (n, stops[s][1]); first[area(s)] = n
    # A line that crosses the border goes on where it does so, not where an express trip leaves out the last stops.
    leaves = collections.defaultdict(set); edge = land.border.boundary; close = {s: edge.distance(Point(stops[s][1])) < 4000 for s in leaving}; crossing = {r for s, v in leaving.items() if close[s] for r, _ in v}
    for s, v in leaving.items():
        for r, p in v:
            if close[s] or r not in crossing: leaves[stops[s][0]].add((r, p))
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
    short = lambda n: re.sub(r" (Bahnhof|Bahnhaltestelle|Bahnhst|Bahnst|Haltestelle|S-Bahn)$", "", n) if not n.endswith("Lokalbahn Bahnhof") else n; raw = {(short(stops[s][0]), stops[s][1], stops[s][2]) for _, stops, _, pats in feeds for _, seq in pats for s in seq if land.has(stops[s][2])}
    bare = collections.defaultdict(list)
    for n, _, p in raw: bare[re.sub(r" Lokalbahn$", "", n)].append((n, p))
    alone = {b for b, v in bare.items() if len({n for n, _ in v}) == 1 or max(math.dist(p, q) for _, p in v for _, q in v) < 300}
    def station(n):
        n = short(n); b = re.sub(r" Lokalbahn$", "", n); b = b if b in alone else n; return land.cfg.get("stations", {}).get(b, b)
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
    for name, more in land.cfg.get("rail_add", {}).items(): # stations that the timetable leaves out while the line is closed
        for n, lat, lon in more: where[n].append(land.flat(lon, lat)) if n not in where else None
        runs[name, tuple(n for n, _, _ in more)] += 1
    for name, kind, more, before, after in land.cfg.get("rail_extra", ()): # railways that no timetable file knows
        run = tuple(n for n, _, _ in more); land.kinds[name] = kind; runs[name, run] += 1
        for n, lat, lon in more: where[n].append(land.flat(lon, lat))
        for n, far in ((run[0], before), (run[-1], after)):
            if far: leaves[n].add((name, land.flat(far[1], far[0])))
    where = {n: sorted(set(p)) for n, p in where.items()}
    pos = {n: tuple(np.mean(p, 0)) for n, p in where.items()}
    # Express trains follow the stopping trains: long edges go if short ones lead the same way.
    edges = {tuple(sorted(e)) for _, r in runs for e in zip(r, r[1:]) if e[0] != e[1]}; near = collections.defaultdict(dict)
    for a, b in edges | {tuple(sorted(e)) for e in land.cfg.get("tracks", ())}: near[a][b] = near[b][a] = math.dist(pos[a], pos[b])
    for a, b in land.cfg.get("no_track", ()): del near[a][b], near[b][a]; edges.discard(tuple(sorted((a, b)))) # trains that pass a station without stopping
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
    for _, r in sorted(runs): # a train that stops in between shows the way of the one that does not
        for i, a in enumerate(r):
            length = 0
            for j in range(i + 1, len(r)):
                length += math.dist(pos[r[j - 1]], pos[r[j]]); b = r[j]
                if j > i + 1 and b in near[a] and length <= near[a][b] * 1.7 + 300 and not {a, b} & set(r[i + 1:j]): del near[a][b], near[b][a]
    for a, b in sorted(edges, key=lambda e: -near[e[0]].get(e[1], 0)):
        if b not in near[a]: continue
        d = near[a][b]
        far = only[a, b] <= {"IC"}
        if way(a, b, True, d * 2.2 + 2000 if far else d * land.cfg.get("detour", 1.12) + 300): del near[a][b], near[b][a]
    out, lines = collections.defaultdict(set), collections.defaultdict(dict)
    for (name, run), n in sorted(runs.items()):
        for s in run: lines[name].setdefault(s)
        for a, b in zip(run, run[1:]):
            if a != b:
                path = way(a, b, False, max(near[a].get(b, 0), math.dist(pos[a], pos[b]) * 3 + 5000))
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
    # A train that does not stop at the last station before the border still passes it.
    for a in list(leaves):
        for name, p in sorted(leaves[a]):
            for b in near[a]:
                if name in lines and any(math.dist(p, q) < 500 for _, q in leaves.get(b, ())) and near[a][b] + math.dist(pos[b], p) < math.dist(pos[a], p) * 1.12 + 300:
                    leaves[a].discard((name, p)); leaves[b].add((name, p)); out[tuple(sorted((a, b)))].add(name); break
        if not leaves[a]: del leaves[a]
    lines = {k: v for k, v in lines.items() if any(k in on for on in out.values())} # a train that only turns up at its last station here is an exit
    leaves = {k: v for k, v in leaves.items() if (k in land.cfg.get("ic_exits", ()) or not ({n for n, _ in v} <= {"IC"} and k in local)) and not any(k == a for _, a, _ in land.cfg.get("through", ()))}
    # Two lines can share a number (S2 of Linz and S2 of Salzburg). Parts that only meet beyond the border stay one line.
    for name in list(lines):
        near_ = collections.defaultdict(set)
        for e, k in out.items():
            if name in k: near_[e[0]].add(e[1]); near_[e[1]].add(e[0])
        todo, parts = list(lines[name]), []
        while todo:
            part = [todo[0]]
            for x in part: part += [y for y in near_[x] if y not in part]
            parts.append(set(part)); todo = [x for x in todo if x not in parts[-1]]
        parts = [p for p in parts if len(p) > 1] or parts # a single station that only fast trains pass is no line of its own
        inner = [p for p in parts if not any(name in {n for n, _ in leaves.get(x, ())} for x in p)]
        if len(parts) > 1 and inner:
            for p in sorted(parts, key=len)[:-1]:
                new = f"{name} · {min(p)}"; land.kinds[new] = land.kinds[name]; lines[new] = {x: None for x in lines[name] if x in p}; lines[name] = {x: None for x in lines[name] if x not in p}
                for e, k in out.items():
                    if name in k and e[0] in p: k.discard(name); k.add(new)
                for x in p & set(leaves): leaves[x] = {(new if n == name else n, q) for n, q in leaves[x]}
    print("Bahn", {k: len(v) for k, v in lines.items()}, "Abschnitte", len(out), "nur Fernzug", sorted(set(pos) - local))
    return lines, pos, out, leaves
