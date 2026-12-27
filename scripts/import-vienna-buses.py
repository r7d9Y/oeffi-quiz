"""Build the Vienna map with city buses from the official network plan and timetable.

Usage: python3 scripts/import-vienna-buses.py Gesamtnetzplan_Tag.pdf gtfs.zip [YYYYMMDD]
Requires pymupdf and shapely; takes about 20 seconds, everything stays offline.

The plan is vector art. Its tram, Badner Bahn and bus strokes become centre
lines, its stop symbols become quiz stations. Names come from the timetable:
every line is followed along the drawing in stopping order, so that a name is
given to the symbol on its own line and not just to the closest one.
Closures printed in the plan are ignored: rapid transit keeps the geometry of
the regular plan in the tram extension.
"""
import collections, csv, datetime, hashlib, io, json, math, pathlib, re, sys, warnings, zipfile
warnings.filterwarnings('ignore')
from shapely.geometry import Point, box
from shapely.ops import unary_union
from bus_rail_symbols import stretch
from plan_drawing import BLACK, follow, norm, polygons, read_plan, sides
ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAN, GTFS = map(pathlib.Path, sys.argv[1:3])
DATE = sys.argv[3] if len(sys.argv) > 3 else '20270119'
BUS, TRAM, BB = '#0a295d', '#c00808', '#005792'
COLORS = {BUS: '#3f6fc4', TRAM: '#d8323c', BB: '#2f7fc1'}
load = lambda p: json.loads((ROOT / p).read_text())
base, trams = load('src/data/networks/vienna.json'), load('src/data/extensions/vienna-trams.json')
reviewed = load('scripts/reference/vienna-buses.json')
SAME = reviewed['sameStop']

# --- Timetable -------------------------------------------------------------
archive = zipfile.ZipFile(GTFS)
rows = lambda n: csv.DictReader(io.TextIOWrapper(archive.open(n + '.txt'), encoding='utf-8-sig'))
weekday = datetime.datetime.strptime(DATE, '%Y%m%d').strftime('%A').lower()
active = {r['service_id'] for r in rows('calendar') if r['start_date'] <= DATE <= r['end_date'] and r[weekday] == '1'}
for r in rows('calendar_dates'):
    if r['date'] == DATE: (active.add if r['exception_type'] == '1' else active.discard)(r['service_id'])
# Day network only: no night lines and no cemetery service.
line_of = {r['route_id']: r['route_short_name'] for r in rows('routes')
           if r['route_type'] in ('0', '3') and not re.match(r'N\d|ZF', r['route_short_name'])}
trips = {r['trip_id']: (line_of[r['route_id']], r['direction_id']) for r in rows('trips')
         if r['route_id'] in line_of and r['service_id'] in active}
stop_name = {r['stop_id']: SAME.get(r['stop_name'], r['stop_name']) for r in rows('stops')}
sequences = collections.defaultdict(list)
with archive.open('stop_times.txt') as f:
    reader = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig')); head = next(reader)
    t, s, n = map(head.index, ('trip_id', 'stop_id', 'stop_sequence'))
    for r in reader:
        if r[t] in trips: sequences[r[t]].append((int(r[n]), stop_name[r[s]]))
counts = collections.defaultdict(collections.Counter)
for trip, seq in sequences.items():
    names = [x for _, x in sorted(seq)]
    counts[trips[trip]][tuple(x for i, x in enumerate(names) if not i or names[i-1] != x)] += 1
# Regular patterns: the most frequent one per direction plus every other that
# makes up at least 12 % of the trips (branches, not depot runs).
patterns = collections.defaultdict(list)
for (line, direction), c in sorted(counts.items()):
    total = sum(c.values())
    for i, (seq, n) in enumerate(c.most_common()):
        if i == 0 or n >= .12 * total: patterns[line].append((direction, seq))
is_bus = lambda line: re.fullmatch(r'\d+[AB]', line) is not None
buses = sorted((l for l in patterns if is_bus(l)), key=lambda l: (int(l[:-1]), l[-1]))

# --- Plan --------------------------------------------------------------------
plan = read_plan(PLAN, (BUS, TRAM, BB), lambda r: (r.x0 > 2060 and r.y0 > 970) or (r.x0 < 830 and r.y1 < 125),
                 lambda x, y: (x > 2060 and y > 1040) or (x < 820 and y < 120), split_symbols=reviewed['splitSymbols'],
                 extra_lines=[(BUS, p) for p in reviewed['extraLines']], logo_line=BB)
symbols, connectors, lines, shapes, glyph_tree, nodes, touches, centre, groups, texts = (getattr(plan, k) for k in
    ('symbols', 'connectors', 'lines', 'shapes', 'glyph_tree', 'nodes', 'touches', 'centre', 'groups', 'texts'))
label_distance, votes, along = follow(plan, [(line, {BUS if is_bus(line) else TRAM}, seq) for line, ps in patterns.items()
    if line != 'BB' and line not in reviewed['handPlacedLines'] for _, seq in ps], reviewed['planLabels'], set(reviewed['handPlaced']))

# --- One owner per symbol ----------------------------------------------------
owner = {}
for i in {i for v in votes.values() for i in v}:
    claims = [(label_distance[n][i] + (6 if len(v) > 1 else 0), n) for n, v in votes.items() if i in v]
    if min(claims)[0] < 15 or len(claims) == 1: owner[i] = min(claims)[1]
def nearest_symbol(p, limit=6, free=False, test=lambda s: True):
    options = [i for i in glyph_tree.query(Point(p).buffer(limit)) if test(symbols[i]) and not (free and i in owner)]
    return min((int(i) for i in options), key=lambda i: symbols[i]['q'].distance(Point(p)) + .1*math.dist(nodes[centre[i]], p), default=None)
for n, p in reviewed['symbolOwners']:
    owner[nearest_symbol(p)] = n
owner = {i: n for i, n in owner.items() if n}
existing = {norm(s['name']): s['id'] for s in base['stops'] + trams['stops']}
for n, target in reviewed['existingStops'].items(): existing[norm(n)] = existing[norm(target)]
known = {s['id']: s for s in base['stops'] + trams['stops']}
city = trams['map']['combinedMap']
stop_id = lambda n: existing.get(norm(n)) or 'at-vienna:bus-stop:' + norm(n)
owned = {i: stop_id(n) for i, n in owner.items()}
served = {stop_id(n) for l in buses for _, seq in patterns[l] for n in seq}
owned = {i: s for i, s in owned.items() if s in known or s in served}  # tram-only names of diversions
# Rapid-transit stations keep their identity; thick rings are their symbols.
rapid = {s for r in base['routes'] for s in r['stopIds']}
for sid in rapid:
    p = city['positions'][sid]; i = nearest_symbol((p['x'], p['y']), 9, test=lambda s: s.get('thick', 0) > 1.4)
    if i is not None: owned[i] = sid
tram_stops = {s for r in trams['routes'] for s in r['stopIds']}
for sid in sorted((rapid | tram_stops) - set(owned.values())):
    p = city['positions'][sid]; i = nearest_symbol((p['x'], p['y']), 9)
    if i is not None and i not in owned: owned[i] = sid
# Remaining symbols of an interchange belong to the station they are joined to.
for g in groups.values():
    has = [i for i in g if i in owned]
    for i in g:
        if has and i not in owned: owned[i] = owned[min(has, key=lambda k: math.dist(nodes[centre[i]], nodes[centre[k]]))]
# The second platform of a stop, printed on the lane of the other direction.
for i, s in enumerate(symbols):
    if i in owned or s['k'] == 'ring': continue
    options = [k for k in glyph_tree.query(s['q'].buffer(24)) if k in owned and symbols[k]['k'] != 'ring' and lines[min(touches[k], default=0)]['c'] == s['c'] and touches[k] & touches[i] == set()]
    if options:
        k = min(options, key=lambda k: math.dist(nodes[centre[i]], nodes[centre[k]]))
        if math.dist(nodes[centre[i]], nodes[centre[k]]) < 24: owned[i] = owned[k]

# --- Output ------------------------------------------------------------------
rnd = lambda v: round(v, 2)
def svg(points, close=False): return 'M' + ' L'.join(f'{rnd(x)} {rnd(y)}' for x, y in points) + ('Z' if close else '')
members = collections.defaultdict(list)
for i, sid in owned.items(): members[sid].append(i)
positions, station_shapes = {}, {}
def point(p): return {'x': rnd(p[0]), 'y': rnd(p[1])}
for sid, own in members.items():
    rank = lambda i: (symbols[i].get('thick', 0) > 1.4, symbols[i]['q'].area)
    main = max(own, key=rank); positions[sid] = point(nodes[centre[main]])
    parts = [symbols[i]['q'] for i in own]
    parts += [c.buffer(.25, join_style=2) for c in connectors
              if (ends := [i for i in glyph_tree.query(c.buffer(1)) if symbols[i]['q'].distance(c) < .8]) and all(owned.get(i) == sid for i in ends)
              ]
    merged = unary_union([p.buffer(.12) for p in parts]).buffer(-.12)
    also = []
    for i in own:
        q = symbols[i]['q']; a, b = sides(q); c = nodes[centre[i]]
        spots = [] if i == main else [c]
        if b > a + 4:
            xy = list(q.minimum_rotated_rectangle.exterior.coords); m = [((xy[k][0]+xy[k+1][0])/2, (xy[k][1]+xy[k+1][1])/2) for k in range(4)]
            m = [m[k] for k in range(4) if abs(math.dist(m[k], c) - b/2) < .2]
            spots += [((p[0]*(b-a)+c[0]*a)/b, (p[1]*(b-a)+c[1]*a)/b) for p in m]
        also += [point(p) for p in spots]
    if also: positions[sid]['also'] = also
    if len(own) > 1 or sides(merged)[1] > 5.9 or symbols[main].get('thick', 0) > 1.4:
        x0, y0, x1, y1 = merged.bounds
        station_shapes[sid] = {'path': ' '.join(svg(list(p.exterior.simplify(.05).coords)[:-1], True) for p in polygons(merged)),
                               'width': rnd(x1-x0), 'height': rnd(y1-y0), 'x': rnd((x0+x1)/2), 'y': rnd((y0+y1)/2), 'interchange': True}
        if any(symbols[i].get('thick', 0) > 1.4 for i in own): station_shapes[sid]['major'] = True
# The bus plan prints Donauinsel beyond the island, i.e. in the water of the tram map.
island = next(s['id'] for s in base['stops'] if s['name'] == 'Donauinsel')
if island in positions:
    old, new = positions[island], city['positions'][island]; dx, dy = new['x'] - old['x'], new['y'] - old['y']
    for part in (old, station_shapes.get(island, {'x': 0, 'y': 0})): part['x'] = rnd(part['x'] + dx); part['y'] = rnd(part['y'] + dy)
    if island in station_shapes:
        station_shapes[island]['path'] = re.sub(r'(-?[\d.]+) (-?[\d.]+)', lambda m: f'{rnd(float(m[1]) + dx)} {rnd(float(m[2]) + dy)}', station_shapes[island]['path'])
for n, p in reviewed['handPlaced'].items():
    if stop_id(n) not in positions: positions[stop_id(n)] = point(p)
new_stops, missing = [], []
for line in buses:
    for _, seq in patterns[line]:
        for n in seq:
            sid = stop_id(n)
            if sid not in positions: missing.append((line, n))
            elif sid not in known and all(s['id'] != sid for s in new_stops): new_stops.append({'id': sid, 'name': n, 'regionIds': ['at-vienna']})
assert not missing, f'Stops without a symbol: {sorted(set(missing))}'
fallback = [known[s]['name'] for s in known if s not in positions]
for sid in known:
    if sid not in positions: positions[sid] = {k: city['positions'][sid][k] for k in ('x', 'y')}
rid = lambda line: 'at-vienna:route:' + line
routes = []
for line in buses:
    ps = [{'direction': d, 'stopIds': list(dict.fromkeys(stop_id(n) for n in seq))} for d, seq in patterns[line]]
    routes.append({'id': rid(line), 'name': line, 'mode': 'bus', 'color': COLORS[BUS], 'regionIds': ['at-vienna'],
                   'stopIds': list(dict.fromkeys(s for p in ps for s in p['stopIds'])), 'patterns': ps})
lines_at = collections.defaultdict(set)
for r in routes + trams['routes']:
    for s in r['stopIds']: lines_at[s].add(r['name'])
known_lines = {r['name'] for r in routes + trams['routes']}
segments, untraced = [], 0
for j, l in enumerate(lines):
    if l['c'] == BB: served_by = {'BB'}
    else:
        right = lambda n: n != 'BB' and is_bus(n) == (l['c'] == BUS)
        served_by = {n for n in along[j] if n in known_lines}
        if not served_by:
            untraced += 1
            near = [owned[i] for i in touches if j in touches[i] and i in owned]
            served_by = {n for s in near for n in lines_at[s] if right(n)} or {n for n in known_lines if right(n)}
    segments.append({'id': f'bus-map-{j}', 'path': svg(l['p']), 'routeIds': sorted(rid(n) for n in served_by), 'color': COLORS[l['c']],
                     'width': (1.8 if l['c'] == BUS else 2.2) if l['w'] > 1.1 else 1.3, 'layer': {BUS: 8, TRAM: 10, BB: 12}[l['c']]})
for line in reviewed['handPlacedLines']:
    spots = [positions[stop_id(n)] for _, seq in patterns[line] for n in seq]
    for j, l in enumerate(lines):
        if l['c'] == BUS and sum(shapes[j].distance(Point(p['x'], p['y'])) < 2 for p in spots) >= 1: segments[j]['routeIds'] = sorted({*segments[j]['routeIds'], rid(line)})
paths = {r['id']: ' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in routes}
pack = {'source': {'title': 'Wiener Linien – GTFS und Gesamtnetzplan Tag (Datenstand September 2026)', 'url': 'https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip',
                   'sha256': hashlib.sha256(GTFS.read_bytes()).hexdigest(), 'planSha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(), 'serviceDate': DATE,
                   'attribution': 'Datenquelle: Stadt Wien – Wiener Linien. CC BY.'},
        'stops': new_stops, 'routes': routes,
        'map': {'positions': {k: positions[k] for k in sorted(positions)}, 'stationShapes': station_shapes, 'segments': segments, 'routePaths': paths}}
print('stretched to their railway:', stretch(pack, base, city))
out = ROOT / 'src/data/extensions/vienna-buses.json'
out.write_text(json.dumps(pack, ensure_ascii=False, separators=(',', ':')) + '\n')
doubtful = []
for i, n in owner.items():
    if n not in label_distance or symbols[i].get('thick', 0) > 1.4: continue
    own = label_distance[n].get(i, 99)
    other = min(((box(t['x0'], t['y']-4.6, t['x1'], t['y']+.8).distance(symbols[i]['q']), t['t']) for t in texts), default=(99, ''))
    if own > other[0] + 5 or own > 14: doubtful.append((n, round(own), other[1], round(nodes[centre[i]][0]), round(nodes[centre[i]][1])))
print(len(doubtful), 'symbols closer to another label:', *doubtful, sep='\n  ')
unused = [(round(nodes[centre[i]][0]), round(nodes[centre[i]][1])) for i in range(len(symbols)) if i not in owned]
print(len(routes), 'bus lines,', len(new_stops), 'new stops,', len(segments), 'strokes,', untraced, 'untraced,', round(out.stat().st_size/1e6, 2), 'MB')
print(len(unused), 'symbols left out:', unused)
print(len(fallback), 'stations at their city map position:', fallback)
spots = [(q['x'], q['y'], s) for s, p in positions.items() for q in [p, *p.get('also', [])]]
name = {s['id']: s['name'] for s in [*known.values(), *new_stops]}
close = {tuple(sorted((name[a[2]], name[b[2]]))): round(math.dist(a[:2], b[:2]), 1) for x, a in enumerate(spots) for b in spots[x+1:] if a[2] != b[2] and abs(a[0]-b[0]) < 5 and math.dist(a[:2], b[:2]) < 5}
print('closer than 5:', close)
far = sorted(((round(max(math.dist((p['x'], p['y']), (q['x'], q['y'])) for q in p['also'])), name[s]) for s, p in positions.items() if p.get('also')), reverse=True)[:14]
print('widest stations:', far)
