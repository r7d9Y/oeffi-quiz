"""Separate the roads of the town buses from those that only regional buses use."""
import collections, heapq, math, re
TOWN = re.compile(r"\d{1,2}|\d[A-Z]|[A-D]") # 1–13, 1A, 4F and the lines A–D of Baden; regional buses are 101 or B1

def split(pack, trips):
    """trips: stop sequences of the town buses as [(name, x, y)] with map positions"""
    tiles = [[p for p in t["path"][1:].split("M")] for t in pack["roads"]]
    ends = lambda p: tuple(tuple(map(float, q.split())) for q in (p.split("L")[0], p.split("L")[-1]))
    near = collections.defaultdict(dict)
    for t in tiles:
        for p in t:
            a, b = ends(p); near[a][b] = near[b][a] = math.dist(a, b)
    def way(a, b):
        heap, best, back = [(0, a)], {a: 0}, {}
        while heap:
            c, p = heapq.heappop(heap)
            if p == b:
                while p != a: yield frozenset((p, back[p])); p = back[p]
                return
            if c > best[p]: continue
            for n, d in near[p].items():
                if c + d < best.get(n, 1e9) and c + d < 6 * math.dist(a, b) + 200: best[n] = c + d; back[n] = p; heapq.heappush(heap, (c + d, n))
    town, lost = set(), 0
    for a, b in {(a, b) for trip in trips for a, b in zip(trip, trip[1:]) if a != b}:
        if b in near[a]: town.add(frozenset((a, b)))
        else:
            found = set(way(a, b)); town |= found; lost += not found
    roads = []
    for t in tiles:
        for kind in (False, True):
            paths = [p for p in t if (frozenset(ends(p)) in town) == kind]
            if not paths: continue
            points = [tuple(map(float, q.split())) for p in paths for q in p.split("L")]; x, y = zip(*points)
            roads.append(dict(box=[round(min(x)), round(min(y)), round(max(x)), round(max(y))], path="".join("M" + p for p in paths), **({"town": True} if kind else {})))
    pack["roads"] = roads
    print("Straßen der Stadtbusse", len(town), "ohne Weg", lost)
    return pack

def apply(pack, timetable, names, ref):
    """ref turns the short name of a stop into its number in the pack"""
    places = [tuple(s[1:]) for s in pack["stops"]] + [tuple(pack["stations"][k][:2]) if k in pack["stations"] else None for k in pack["known"]]
    trips = []
    for (route, seq), _ in timetable["pat"].items():
        name = timetable["routes"][route][0] or timetable["routes"][route][1]
        if TOWN.fullmatch(name):
            trips.append([p for s in seq if (p := places[ref(names[timetable["stops"][s][0]])])])
    return split(pack, trips)
