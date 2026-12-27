"""Lakes are drawn after the stops have their places: the shore follows the stops around it, and no stop or line on land ends up in the water."""
import json, math, os
import numpy as np
from scipy.spatial import cKDTree
from shapely.affinity import scale, translate
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import polygonize, unary_union
GRID = 6

def load(land):
    """outlines from scripts/land/lakes.json (OpenStreetMap) that touch the Land"""
    out = {}
    for name, ring in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lakes.json"))).items():
        shape = Polygon([land.flat(lon, lat) for lat, lon in ring]).buffer(0)
        if land.border.intersects(shape): out[name] = shape
    return out

def octagon(p, r):
    k = r * math.tan(math.pi / 8); x, y = p
    return Polygon([(x + a, y + b) for a, b in ((r, k), (k, r), (-k, r), (-r, k), (-r, -k), (-k, -r), (k, -r), (r, -k))])

def warp(points, real, drawn, tree):
    """moves points like the stops around them (moving least squares, turned and scaled but not sheared)"""
    out = []
    for p in points:
        d, i = tree.query(p, min(24, len(real))); w = 1 / (d + 150) ** 2.4; w /= w.sum(); a, b = real[i], drawn[i]; ma, mb = w @ a, w @ b; a, b = a - ma, b - mb
        c = (w * (a * b).sum(1)).sum(); s = (w * (a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0])).sum(); n = (w * (a * a).sum(1)).sum() or 1
        x, y = p - ma; out.append((mb[0] + (c * x - s * y) / n, mb[1] + (s * x + c * y) / n))
    return out

def hull(shape):
    """smallest shape around it with angles of 45 degrees only"""
    p = np.array(shape.convex_hull.exterior.coords); x, y = p.T; (x0, x1), (y0, y1), (s0, s1), (d0, d1) = [(math.floor(v.min() / GRID) * GRID, math.ceil(v.max() / GRID) * GRID) for v in (x, y, x + y, x - y)]
    big = 1e5; band = lambda a, b, u: Polygon([(u[0] * k + u[2] * m, u[1] * k + u[3] * m) for k, m in ((a, -big), (b, -big), (b, big), (a, big))])
    return Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]).intersection(band(s0, s1, (.5, .5, .5, -.5))).intersection(band(d0, d1, (.5, -.5, .5, .5)))

def hand(line, p):
    """left or right of a line, seen from its nearest piece"""
    C = np.array(line.coords); U = C[1:] - C[:-1]; n = np.maximum((U ** 2).sum(1), 1e-9); q = np.array(p) - C[:-1]; t = np.clip((q * U).sum(1) / n, 0, 1); d = np.hypot(*(q - U * t[:, None]).T)
    k = np.where(d < d.min() + 1e-6 * (1 + d.min()))[0]; off = (U[k, 0] * q[k, 1] - U[k, 1] * q[k, 0]) / np.sqrt(n[k]); return np.sign(off[np.argmax(abs(off))])

def seat(shape, body, water, real, drawn, tree, free, spread, river):
    """a lake without room at its place moves a little, to where it lies in the same direction from the stops around it"""
    p = np.array(shape.centroid.coords[0]); d, i = tree.query(p, 5); w = 1 / (d + 500); u = (p - real[i]) / d[:, None]; c = np.array(body.centroid.coords[0]); found = []
    for x in range(-spread, spread + 1, 12):
        for y in range(-spread, spread + 1, 12):
            if river and hand(river[0], c + (x, y)) != hand(river[1], p): continue # stays on its bank
            v = c + (x, y) - drawn[i]; l = np.hypot(*v.T) + 1e-6; same = (w * (u * v / l[:, None]).sum(1)).sum() / w.sum()
            found.append((4 * same - math.hypot(x, y) / 80, x, y))
    best = (-9, Polygon())
    for score, x, y in sorted(found, reverse=True):
        if score + 6 <= best[0]: break
        pond = free(translate(body, x, y)); best = max(best, (score + 6 * min(1, pond.area / max(water.area, 2500)), pond), key=lambda b: b[0])
    return best[1]

def fit(shapes, real, drawn, radii, ways, ships, side=6, river=None):
    """shapes: name -> outline, real and drawn: places of all stops, ways: lines on land, ships: name of a lake -> its ship lines as drawn, river: the main river as drawn, its width, and as it is"""
    real, drawn = np.array(real, float), np.array(drawn, float); tree, near = cKDTree(real), cKDTree(drawn); out = {}
    bank = [LineString(river[0]).buffer(river[1] / 2 + 12, cap_style=2, join_style=2)] if river else []
    for name, shape in shapes.items():
        body = shape.buffer(60).simplify(40); body = max(getattr(body, "geoms", [body]), key=lambda g: g.area); line = body.exterior
        water = Polygon(warp(np.array([line.interpolate(t).coords[0] for t in np.arange(0, line.length, 120)]), real, drawn, tree)).buffer(0)
        lines = [LineString(s) for s in ships.get(name, ())]; body = unary_union([water, *[l.buffer(16, cap_style=3, join_style=2) for l in lines]]); body = body; body = hull(body)
        while not lines and body.area > 2.2 * water.area and body.buffer(-6, join_style=2).area > 1500: body = body.buffer(-6, join_style=2) # a bent lake is narrower than what is around it
        if not lines and 0 < body.area < 3200: body = scale(body, *[min(2.5, math.sqrt(3200 / body.area))] * 2) # large enough to be seen
        rounds = [p for p in polygonize(unary_union(lines)) if p.area > 6000] if lines else []
        if rounds: body = unary_union(rounds) # ships that go around the lake show its shape
        best = lambda g: max(getattr(g, "geoms", [g]), key=lambda p: p.area) if not g.is_empty else Polygon()
        rest = [] # water on the other side of a ship line
        def free(body):
            x0, y0, x1, y1 = body.bounds; middle = ((x0 + x1) / 2, (y0 + y1) / 2); around = near.query_ball_point(middle, math.dist(middle, (x1, y1)) + 60)
            # Ships run along the shore, so that their landing stages are on land.
            shore = unary_union([octagon(drawn[i], radii[i] + 1) for i in around] + [l.buffer(4.6, cap_style=3, join_style=2) for l in lines] + [LineString(w).buffer(side, cap_style=3, join_style=2) for w in ways if LineString(w).distance(body) < side + 14] + bank)
            left = body.difference(shore).buffer(-9, join_style=2).buffer(9, join_style=2)
            pond = best(left); rest[:] = [Polygon(g.exterior) for g in getattr(left, "geoms", []) if g is not pond and not g.equals(pond) and g.area > 1500 and not any(Polygon(g.exterior).contains(Point(drawn[i])) for i in around)] if lines else []
            for ring in list(pond.interiors) if not pond.is_empty else []: # stops inside: they lie at a bay
                hole = Polygon(ring); a, b, c, d = hole.bounds
                if any(hole.contains(Point(drawn[i])) for i in near.query_ball_point(((a + c) / 2, (b + d) / 2), math.hypot(c - a, d - b))):
                    pond = best(pond.difference(min((box(x0 - 1, b, c, d), box(a, b, x1 + 1, d), box(a, y0 - 1, c, d), box(a, b, c, y1 + 1)), key=lambda q: q.intersection(pond).area)))
            return Polygon(pond.exterior) if not pond.is_empty else pond
        pond = free(body)
        wrong = river and not lines and not pond.is_empty and hand(LineString(river[0]), pond.centroid.coords[0]) != hand(LineString(river[2]), shape.centroid.coords[0])
        if not lines and (wrong or pond.area < .6 * max(water.area, 2500)): pond = seat(shape, body, water, real, drawn, tree, free, 156, river and (LineString(river[0]), LineString(river[2])))
        out[name] = (pond, round(pond.area / max(water.area, 1), 2))
        for n, g in enumerate(rest): out[f"{name}~{n + 2}"] = (g, round(g.area / max(water.area, 1), 2))
    return out
