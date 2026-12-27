"""Bus map: stretch station symbols that miss their own U-Bahn or S-Bahn line.

The bus plan prints stations of closed railway sections as plain bus or tram
stops beside the track. Called by import-vienna-buses.py; can also be run alone
on the finished pack (requires shapely).
"""
import json, math, pathlib, re
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union
ROOT = pathlib.Path(__file__).resolve().parents[1]
def points(path): return [tuple(map(float, m)) for m in re.findall(r'(-?\d+\.?\d*)[ ,](-?\d+\.?\d*)', path)]
def area(path): return unary_union([Polygon(points(p)).buffer(0) for p in path.split('Z') if len(points(p)) > 2])
def outline(shape):
    parts = [shape] if shape.geom_type == 'Polygon' else shape.geoms
    return ' '.join('M' + ' L'.join(f'{round(x, 2)} {round(y, 2)}' for x, y in list(p.exterior.simplify(.05).coords)[:-1]) + 'Z' for p in parts)
def stretch(pack, base, city):
    tracks = [(set(s['routeIds']), LineString(points(s['path']))) for s in city['segments']
              if s.get('layer') not in (10, 18) and len(points(s['path'])) > 1]
    lines_at = {}
    for r in base['routes']:
        for sid in r['stopIds']: lines_at.setdefault(sid, set()).add(r['id'])
    names, shapes, changed = {s['id']: s for s in base['stops']}, pack['map']['stationShapes'], []
    for sid, own in sorted(lines_at.items()):
        if 'at-vienna' not in names[sid]['regionIds'] or sid not in shapes: continue
        symbol = area(shapes[sid]['path'])
        for route in sorted(own):
            near = min((t for ids, t in tracks if route in ids), key=symbol.distance, default=None)
            if near is None or not .3 < symbol.distance(near) < 12: continue
            spots = [pack['map']['positions'][sid], *pack['map']['positions'][sid].get('also', [])]
            start = min(spots, key=lambda p: near.distance(Point(p['x'], p['y']))); a = start['x'], start['y']
            hit = nearest_points(near, Point(a))[0]; d = math.dist(a, (hit.x, hit.y)); k = (d + 3) / d  # centre of the 6 units wide track
            b = {'x': round(a[0] + (hit.x-a[0])*k, 2), 'y': round(a[1] + (hit.y-a[1])*k, 2)}
            symbol = unary_union([symbol, LineString([a, (b['x'], b['y'])]).buffer(4.6)])
            x0, y0, x1, y1 = symbol.bounds
            shapes[sid] = {'path': outline(symbol), 'width': round(x1-x0, 2), 'height': round(y1-y0, 2),
                           'x': round((x0+x1)/2, 2), 'y': round((y0+y1)/2, 2), 'interchange': True, 'major': True}
            pack['map']['positions'][sid] = {**b, 'also': [{'x': p['x'], 'y': p['y']} for p in spots]}
            changed.append(names[sid]['name'])
    return changed
if __name__ == '__main__':
    load = lambda p: json.loads((ROOT / 'src/data' / p).read_text())
    target = ROOT / 'src/data/extensions/vienna-buses.json'; pack = load('extensions/vienna-buses.json')
    print('stretched:', stretch(pack, load('networks/vienna.json'), load('extensions/vienna-trams.json')['map']['combinedMap']))
    target.write_text(json.dumps(pack, ensure_ascii=False, separators=(',', ':')) + '\n')
