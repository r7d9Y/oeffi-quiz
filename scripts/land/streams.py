"""Smaller rivers are drawn after the stops have their places, like the lakes: they follow the stops around them in angles of 45 degrees and keep clear of every stop."""
import heapq, json, math, os
import numpy as np
from scipy.spatial import cKDTree
from shapely import distance, points
from shapely.geometry import LineString, Point
from shapely.ops import substring, unary_union
from lakes import warp
GRID, WIDTH, REACH = 6, 8, 120
STEPS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]

def load(land, names, gap=30000):
    """courses from scripts/land/rivers.json (OpenStreetMap), cut a little beyond the border; every part with (goes on at its start, at its end)"""
    known = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rivers.json"))); near = land.border.buffer(1500); out = []
    for name in names:
        line = LineString([land.flat(lon, lat) for lat, lon in known[name]]); cut = line.intersection(near); whole = [Point(line.coords[0]), Point(line.coords[-1])]
        pieces = sorted((g for g in getattr(cut, "geoms", [cut]) if g.length), key=lambda g: line.project(Point(g.coords[0]))); parts = []
        for g in pieces: # a river that leaves the Land and comes back, like the Saalach
            if parts and math.dist(parts[-1][-1], g.coords[0]) < gap: parts[-1] += list(substring(line, line.project(Point(parts[-1][-1])), line.project(Point(g.coords[0]))).coords)[1:] + list(g.coords)
            else: parts.append(list(g.coords))
        for p in parts:
            if LineString(p).length > 6000: out.append((name, LineString(p), [min(w.distance(Point(p[k])) for w in whole) > 50 for k in (0, -1)]))
    return out

def route(line, start, end, stops, radii, ways, main=None):
    """cheapest way on the grid next to the line"""
    snap = lambda p: (round(p[0] / GRID), round(p[1] / GRID)); a, b = snap(start), snap(end); room = line.buffer(REACH); x0, y0, x1, y1 = [round(v / GRID) for v in room.bounds]
    x0, y0, x1, y1 = min(x0, a[0], b[0]) - 1, min(y0, a[1], b[1]) - 1, max(x1, a[0], b[0]) + 1, max(y1, a[1], b[1]) + 1; X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), indexing="ij"); cells = np.stack([X.ravel() * GRID, Y.ravel() * GRID], 1).astype(float); P = points(cells)
    off = distance(P, line); cost = 1 + (off / 26) ** 2; cost[off > REACH] = np.inf; close = [w for w in ways if w.distance(line) < REACH + 10]
    if close: cost += np.where(distance(P, unary_union(close)) < WIDTH / 2 + 3, 2.5, 0)
    if main is not None: cost += np.where(distance(P, main) < 11, 60, 0) # it flows into the main river, but not across it
    d, i = cKDTree(stops).query(cells, 6); cost[(d < radii[i] + WIDTH / 2 + 1.5).any(1)] = np.inf; cost = cost.reshape(X.shape)
    for p in (a, b):
        if not np.isfinite(cost[p[0] - x0, p[1] - y0]): cost[p[0] - x0, p[1] - y0] = 5
    heap = [(0, a, k) for k in range(8)]; best = {(a, k): 0 for k in range(8)}; back = {}
    while heap:
        c, p, k = heapq.heappop(heap)
        if c > best[p, k]: continue
        if p == b:
            way = [p]; s = (p, k)
            while s in back: s = back[s]; way.append(s[0])
            way = [(x * GRID, y * GRID) for x, y in dict.fromkeys(way[::-1])]; return [q for i, q in enumerate(way) if i in (0, len(way) - 1) or (way[i][0] - way[i - 1][0], way[i][1] - way[i - 1][1]) != (way[i + 1][0] - way[i][0], way[i + 1][1] - way[i][1])]
        for turn, extra in ((0, 0), (1, 6), (-1, 6), (2, 25), (-2, 25)):
            m = (k + turn) % 8; dx, dy = STEPS[m]; q = (p[0] + dx, p[1] + dy)
            if not (x0 <= q[0] <= x1 and y0 <= q[1] <= y1): continue
            n = c + extra + math.hypot(dx, dy) * cost[q[0] - x0, q[1] - y0]
            if n < best.get((q, m), 1e17): best[q, m] = n; back[q, m] = (p, k); heapq.heappush(heap, (n, q, m))
    return None

def onward(way, out, stops, radii, far, main=None):
    """beyond the border the river goes on in the direction it has there, if there are no stops in the way"""
    p = way[-1]; d = np.array(out) / (np.hypot(*out) or 1); tree = cKDTree(stops)
    for dx, dy in sorted(STEPS, key=lambda s: -(s[0] * d[0] + s[1] * d[1]) / math.hypot(*s))[:3]:
        if len(way) > 1 and dx * (p[0] - way[-2][0]) + dy * (p[1] - way[-2][1]) < 0: continue
        u = np.array([dx, dy]) / math.hypot(dx, dy); ray = np.array(p) + u * np.arange(0, far, 6)[:, None]; t, i = tree.query(ray)
        if main is not None and LineString([ray[0], ray[-1]]).distance(main) < 30: continue
        if (t > radii[i] + WIDTH / 2 + 1.5).all(): return [*way, (p[0] + dx * far, p[1] + dy * far)]
    return way

def fit(rivers, real, drawn, radii, ways, waters, far):
    """waters: (real shape, drawn shape) of the main river and the lakes; a river that ends there in reality ends there on the map"""
    real, drawn, radii = np.array(real, float), np.array(drawn, float), np.array(radii, float); tree = cKDTree(real); places = cKDTree(drawn); ways = [LineString(w) for w in ways]; out = []
    main = next((w for _, w in waters if w.geom_type == "LineString"), None)
    for name, line, open_ in rivers:
        P = np.array([line.interpolate(t).coords[0] for t in np.arange(0, line.length, 300)] + [line.coords[-1]]); course = LineString(warp(P, real, drawn, tree)).simplify(24); ends = []; mouths = []
        for k in (0, -1):
            tip = Point(course.coords[k]); home = min(((r.distance(Point(line.coords[k])), i) for i, (r, _) in enumerate(waters)), default=(1e9, 0)); mouth = home[0] < 1500 and not waters[home[1]][1].is_empty; open_[k] = open_[k] and not mouth; mouths.append(mouth)
            if mouth: # the nearest place on the shore that is not at a stop
                shape = waters[home[1]][1]; shore = shape if shape.geom_type == "LineString" else shape.exterior; spots = np.array([shore.interpolate(shore.project(tip)).coords[0], *[shore.interpolate(t).coords[0] for t in np.arange(0, shore.length, 5)]])
                d, i = places.query(spots, 4); free = spots[(d > radii[i] + WIDTH / 2 + 7).all(1)]; free = free if len(free) else spots; ends.append(tuple(free[np.hypot(*(free - np.array(tip.coords[0])).T).argmin()]))
            else: # the nearest place with room next to the stops
                spots = np.array([tip.coords[0]] + [(tip.x + r * math.cos(t), tip.y + r * math.sin(t)) for r in range(6, 120, 6) for t in np.arange(0, 6.28, .4)]); d, i = places.query(spots, 4); free = spots[(d > radii[i] + WIDTH / 2 + 7).all(1)]
                ends.append(tuple(free[0]) if len(free) else tip.coords[0])
        course = LineString([ends[0], *course.coords[1:-1], ends[1]]); way = route(course, *ends, drawn, radii, ways, main)
        if not way: print("Fluss ohne Weg", name); continue
        c = np.array(course.coords)
        if main is not None: # it ends where it first meets the main river, or before that if it does not flow into it
            whole = LineString(way); hit = whole.intersection(main); at = [whole.project(Point(g.coords[0])) for g in getattr(hit, "geoms", [hit]) if not g.is_empty]
            first, last = [x for x in at if x < whole.length / 2], [x for x in at if x >= whole.length / 2]; start = max(first) + (0 if mouths[0] else 45) if first else 0; stop = min(last) - (0 if mouths[1] else 45) if last else whole.length
            way = list(substring(whole, start, stop).coords); open_[0] = open_[0] and not first; open_[1] = open_[1] and not last
        if open_[1]: way = onward(way, c[-1] - c[max(-4, -len(c))], drawn, radii, far, main)
        if open_[0]: way = onward(way[::-1], c[0] - c[min(3, len(c) - 1)], drawn, radii, far, main)[::-1]
        out.append((name, way))
    return out
