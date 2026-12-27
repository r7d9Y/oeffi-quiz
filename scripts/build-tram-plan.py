"""Tram map of Vienna exactly as in the official network plan: one lane per line.

Usage: python3 scripts/build-tram-plan.py Gesamtnetzplan_Tag.pdf
Requires pymupdf and shapely; takes about 10 seconds. Run after
import-vienna-buses.py: lanes and stations come from the bus map, here without
the buses and without the parts of a station symbol that only belong to buses.
"""
import collections, json, math, pathlib, sys
from shapely.geometry import Point
from shapely.ops import unary_union
from bus_rail_symbols import area, stretch
from plan_drawing import polygons, read_plan, sides
ROOT = pathlib.Path(__file__).resolve().parents[1]
BUS, TRAM, BB = '#0a295d', '#c00808', '#005792'
load = lambda p: json.loads((ROOT / p).read_text())
base, trams, buses = load('src/data/networks/vienna.json'), load('src/data/extensions/vienna-trams.json'), load('src/data/extensions/vienna-buses.json')
reviewed = load('scripts/reference/vienna-buses.json')
plan = read_plan(sys.argv[1], (BUS, TRAM, BB), lambda r: (r.x0 > 2060 and r.y0 > 970) or (r.x0 < 830 and r.y1 < 125),
                 lambda x, y: (x > 2060 and y > 1040) or (x < 820 and y < 120), split_symbols=reviewed['splitSymbols'],
                 extra_lines=[(BUS, p) for p in reviewed['extraLines']], logo_line=BB)
symbols, connectors, lines, tree = plan.symbols, plan.connectors, plan.lines, plan.glyph_tree
at = lambda i: plan.nodes[plan.centre[i]]
rnd = lambda v: round(v, 2)
point = lambda p: {'x': rnd(p[0]), 'y': rnd(p[1])}
svg = lambda ps: 'M' + ' L'.join(f'{rnd(x)} {rnd(y)}' for x, y in ps) + 'Z'
thick = lambda i: symbols[i].get('thick', 0) > 1.4
on_rail = lambda i: thick(i) or any(lines[j]['c'] != BUS for j in plan.touches[i])

def merged(own):
    parts = [symbols[i]['q'] for i in own]
    parts += [c.buffer(.25, join_style=2) for c in connectors
              if (ends := [i for i in tree.query(c.buffer(1)) if symbols[i]['q'].distance(c) < .8]) and all(i in own for i in ends)]
    return unary_union([p.buffer(.12) for p in parts]).buffer(-.12)

old = buses['map']; positions, shapes, trimmed = {}, {}, []
for sid in sorted({s for r in base['routes'] + trams['routes'] for s in r['stopIds']}):
    if sid not in old['positions']: continue
    p = old['positions'][sid]; shape = old['stationShapes'].get(sid)
    where = area(shape['path']) if shape else Point(p['x'], p['y'])
    own = [int(i) for i in tree.query(where.buffer(1)) if where.distance(Point(at(i))) < .8]
    keep = [i for i in own if on_rail(i)]
    if not keep or len(keep) == len(own) or len(polygons(merged(keep))) > len(polygons(merged(own))):
        positions[sid] = p  # nothing to leave out
        if shape: shapes[sid] = shape
        continue
    trimmed.append(sid)
    main = max(keep, key=lambda i: (thick(i), symbols[i]['q'].area)); positions[sid] = point(at(main)); also = []
    for i in keep:
        q = symbols[i]['q']; a, b = sides(q); c = at(i); spots = [] if i == main else [c]
        if b > a + 4:
            xy = list(q.minimum_rotated_rectangle.exterior.coords)
            m = [((xy[k][0]+xy[k+1][0])/2, (xy[k][1]+xy[k+1][1])/2) for k in range(4)]
            spots += [((e[0]*(b-a)+c[0]*a)/b, (e[1]*(b-a)+c[1]*a)/b) for e in m if abs(math.dist(e, c) - b/2) < .2]
        also += [point(e) for e in spots]
    if also: positions[sid]['also'] = also
    whole = merged(keep)
    if len(keep) > 1 or sides(whole)[1] > 5.9 or thick(main):
        x0, y0, x1, y1 = whole.bounds
        shapes[sid] = {'path': ' '.join(svg(list(g.exterior.simplify(.05).coords)[:-1]) for g in polygons(whole)),
                       'width': rnd(x1-x0), 'height': rnd(y1-y0), 'x': rnd((x0+x1)/2), 'y': rnd((y0+y1)/2), 'interchange': True}
        if any(map(thick, keep)): shapes[sid]['major'] = True
tram_ids = {r['id'] for r in trams['routes']}
segments = [{**s, 'id': s['id'].replace('bus-map', 'tram-plan')} for s in old['segments'] if s['layer'] != 8]
assert all(set(s['routeIds']) <= tram_ids for s in segments)
pack = {'source': {'title': buses['source']['title'], 'planSha256': buses['source']['planSha256'], 'attribution': buses['source']['attribution']},
        'stops': [], 'routes': [], 'map': {'stopSize': 3.2, 'positions': positions, 'stationShapes': shapes, 'segments': segments, 'routePaths': {}}}
print('stretched to their railway:', stretch(pack, base, trams['map']['combinedMap']))
# Far fewer stations than on the bus map: larger symbols, where there is room.
grown = {s: area(q['path']) for s, q in shapes.items()}; from bus_rail_symbols import outline
for sid, own in grown.items():
    others = [*(g for k, g in grown.items() if k != sid), *(Point(p['x'], p['y']).buffer(3.2) for k, p in positions.items() if k not in shapes)]
    room = min(own.distance(o) for o in others); by = min(.9, (room - 1) / 2)
    if by < .2: continue
    whole = own.buffer(by); x0, y0, x1, y1 = whole.bounds
    shapes[sid] = {**shapes[sid], 'path': outline(whole), 'width': rnd(x1-x0), 'height': rnd(y1-y0)}
out = ROOT / 'src/data/extensions/vienna-tram-plan.json'
out.write_text(json.dumps(pack, ensure_ascii=False, separators=(',', ':')) + '\n')
names = {s['id']: s['name'] for s in base['stops'] + trams['stops']}
print(len(segments), 'lanes,', len(positions), 'stations,', len(trimmed), 'without their bus part:', ', '.join(names[s] for s in trimmed)[:900], round(out.stat().st_size/1e3), 'kB')
