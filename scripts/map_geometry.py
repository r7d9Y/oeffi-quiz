"""Remove PDF lane offsets without removing real bends in the transit plan."""
import math


def center_corridors(source_edges):
    """Align overlapping parallel tram strokes to one shared centreline.

    The printed plan offsets individual lines by about 4.25 units. Routing on
    those strokes independently causes artificial lane changes at every stop.
    Only overlapping, nearly parallel strokes of the same mode are combined;
    adjacent streets and the separate blue Badner-Bahn trace remain distinct.
    """
    edges = [{**e, 'a': e['a'][:], 'b': e['b'][:]} for e in source_edges]
    groups = []
    for e in edges:
        dx, dy = (e['b'][k] - e['a'][k] for k in (0, 1))
        length = math.hypot(dx, dy)
        u = [dx / length, dy / length]
        if u[0] < -0.001 or (abs(u[0]) < 0.001 and u[1] < 0):
            u = [-v for v in u]
        n = [-u[1], u[0]]
        dot = lambda p, v: sum(p[k] * v[k] for k in (0, 1))
        for g in groups:
            if e['mode'] != g['mode'] or abs(u[0]*g['u'][1] - u[1]*g['u'][0]) > 0.0002:
                continue
            offsets = [dot(p, g['n']) for p in (e['a'], e['b'])]
            lo, hi = sorted(dot(p, g['u']) for p in (e['a'], e['b']))
            if max(g['offsets'] + offsets) - min(g['offsets'] + offsets) > 4.6:
                continue
            if min(hi, g['hi']) - max(lo, g['lo']) < -1:
                continue
            g['edges'].append(e)
            g['offsets'].extend(offsets)
            g['lo'], g['hi'] = min(lo, g['lo']), max(hi, g['hi'])
            break
        else:
            lo, hi = sorted(dot(p, u) for p in (e['a'], e['b']))
            groups.append(dict(mode=e['mode'], u=u, n=n, lo=lo, hi=hi,
                               offsets=[dot(e['a'], n), dot(e['b'], n)], edges=[e]))
    for g in groups:
        if len(g['edges']) < 2:
            continue
        offset = (min(g['offsets']) + max(g['offsets'])) / 2
        for e in g['edges']:
            for key in ('a', 'b'):
                p = e[key]
                t = sum(p[k] * g['u'][k] for k in (0, 1))
                e[key] = [t*g['u'][k] + offset*g['n'][k] for k in (0, 1)]
    return edges


def simplify_path(points, tolerance=3.25):
    """Drop tiny source/junction artifacts, retaining endpoints and real bends."""
    if len(points) <= 2:
        return points
    a, b = points[0], points[-1]
    v = [b[k]-a[k] for k in (0, 1)]
    length2 = sum(x*x for x in v)
    def distance(p):
        t = max(0, min(1, sum((p[k]-a[k])*v[k] for k in (0, 1))/length2)) if length2 else 0
        return math.dist(p, [a[k]+t*v[k] for k in (0, 1)])
    d, i = max((distance(p), i) for i, p in enumerate(points[1:-1], 1))
    if d <= tolerance:
        return [a, b]
    return simplify_path(points[:i+1], tolerance)[:-1] + simplify_path(points[i:], tolerance)
