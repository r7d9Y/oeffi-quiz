"""Build Vienna's night map from the official night network plan and timetable.

Usage: python3 scripts/import-vienna-night.py Gesamtnetzplan_Nacht.pdf gtfs.zip
Requires pymupdf and shapely. Lines and stops are read from the drawing as in
import-vienna-buses.py. Colours follow the plan: every night, nights before
workdays, nights before days off (with U-Bahn and S-Bahn). Closures printed in
the plan are ignored: closed S-Bahn sections are drawn as usual.
"""
import collections, csv, datetime, hashlib, io, json, math, pathlib, re, sys, warnings, zipfile
warnings.filterwarnings('ignore')
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
from plan_drawing import follow, norm, polygons, read_plan, sides
ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAN, GTFS = map(pathlib.Path, sys.argv[1:3])
WORKDAY, DAY_OFF = '20270119', '20270123'  # a Tuesday and a Saturday
NIGHT, WORK, OFF, BB = '#0a295d', '#96cae5', '#f6b1b5', '#005792'
SBAHN, S45, TRUNK, CLOSED = '#009ee3', '#c7d300', '#f192b0', '#636362'
UBAHN = {'U1': '#e3000f', 'U2': '#a862a4', 'U3': '#ef7c00', 'U4': '#00955b', 'U6': '#9d6830'}
FAMILY = {**{c: 'bus' for c in (NIGHT, WORK, OFF)}, **{c: 's' for c in (SBAHN, S45, TRUNK, CLOSED)}}
load = lambda p: json.loads((ROOT / p).read_text())
base, trams, buses = load('src/data/networks/vienna.json'), load('src/data/extensions/vienna-trams.json'), load('src/data/extensions/vienna-buses.json')
day, reviewed = load('scripts/reference/vienna-buses.json'), load('scripts/reference/vienna-night.json')
SAME = {**day['sameStop'], **reviewed['sameStop']}
known = {s['id']: s for s in base['stops'] + trams['stops'] + buses['stops']}
existing = {norm(s['name']): s['id'] for s in known.values()}
for n, target in day['existingStops'].items(): existing[norm(n)] = existing[norm(target)]
stop_id = lambda n: existing.get(norm(n)) or 'at-vienna:night-stop:' + norm(n)

# --- Timetable: night lines ----------------------------------------------------
archive = zipfile.ZipFile(GTFS)
rows = lambda n: csv.DictReader(io.TextIOWrapper(archive.open(n + '.txt'), encoding='utf-8-sig'))
def active(date):
    weekday = datetime.datetime.strptime(date, '%Y%m%d').strftime('%A').lower()
    ids = {r['service_id'] for r in rows('calendar') if r['start_date'] <= date <= r['end_date'] and r[weekday] == '1'}
    for r in rows('calendar_dates'):
        if r['date'] == date: (ids.add if r['exception_type'] == '1' else ids.discard)(r['service_id'])
    return ids
services = {WORK: active(WORKDAY), OFF: active(DAY_OFF)}
line_of = {r['route_id']: r['route_short_name'] for r in rows('routes') if re.fullmatch(r'N\d+', r['route_short_name'])}
trips = {r['trip_id']: (line_of[r['route_id']], r['direction_id'], r['service_id']) for r in rows('trips') if r['route_id'] in line_of}
stop_name = {r['stop_id']: SAME.get(r['stop_name'], r['stop_name']) for r in rows('stops')}
calls = collections.defaultdict(list)
for r in rows('stop_times'):
    if r['trip_id'] in trips: calls[r['trip_id']].append((int(r['stop_sequence']), stop_name[r['stop_id']]))
counts = collections.defaultdict(collections.Counter)
for trip, seq in calls.items():
    line, direction, service = trips[trip]; names = [x for _, x in sorted(seq) if x not in reviewed['notInPlan']]
    for kind, ids in services.items():
        if service in ids: counts[line, direction, kind][tuple(x for i, x in enumerate(names) if not i or names[i-1] != x)] += 1
patterns = collections.defaultdict(list)
for (line, direction, kind), c in sorted(counts.items()):
    for i, (seq, n) in enumerate(c.most_common()):
        if i == 0 or n >= .12 * sum(c.values()): patterns[line].append((direction, kind, seq))
night_lines = sorted(patterns, key=lambda l: int(l[1:]))
# Rapid transit as printed; S-Bahn lines only with the stations they serve at night.
title = {s['id']: s['name'] for s in base['stops'] + trams['stops']}
rapid = {r['name']: [title[s] for s in r['stopIds']] for r in base['routes'] if r['mode'] == 'metro'}
rapid.update(reviewed['sBahn'])
rapid['BB'] = reviewed['badnerBahn']
color_of = {**{l: {c} for l, c in UBAHN.items()}, 'S45': {S45, SBAHN}, 'BB': {BB}}

# --- Plan ----------------------------------------------------------------------
same = lambda a, b: a == b or FAMILY.get(a, a) == FAMILY.get(b, b)
plan = read_plan(PLAN, (NIGHT, WORK, OFF, BB), lambda r: (r.x0 > 2050 and r.y0 > 905) or (r.x0 < 480 and r.y1 < 125),
                 lambda x, y: (x > 2050 and y > 905) or (x < 480 and y < 125), broad=(*UBAHN.values(), SBAHN, S45, TRUNK, CLOSED), same=same,
                 split_symbols=reviewed['splitSymbols'], extra_lines=[(c, p) for c, p in reviewed['extraLines']], logo_line=BB)
symbols, connectors, lines, shapes, glyph_tree, nodes, touches, centre, groups, texts = (getattr(plan, k) for k in
    ('symbols', 'connectors', 'lines', 'shapes', 'glyph_tree', 'nodes', 'touches', 'centre', 'groups', 'texts'))
sequences = [(l, {NIGHT, kind}, seq) for l in night_lines for _, kind, seq in patterns[l]]
# A line diverted by a closure is only traced where the plan shows its normal track.
diverted = reviewed['diverted']; cuts = [n for n, x in enumerate(rapid[diverted['line']]) if x in diverted['stations']]
as_printed = lambda l, seq: [seq[:cuts[0]], seq[cuts[-1]+1:]] if l == diverted['line'] else [seq]
sequences += [(l, color_of.get(l, {SBAHN, TRUNK, CLOSED}), part) for l, seq in rapid.items() for part in as_printed(l, seq)]
label_distance, votes, along = follow(plan, sequences, {**day['planLabels'], **reviewed['planLabels']}, set(reviewed['handPlaced']))

# --- One owner per symbol --------------------------------------------------------
thick = lambda i: symbols[i].get('thick', 0) > 1.4
owner = {}
for i in {i for v in votes.values() for i in v}:
    claims = [(label_distance[n][i] + (6 if len(v) > 1 else 0), n) for n, v in votes.items() if i in v]
    if min(claims)[0] < 15 or len(claims) == 1: owner[i] = min(claims)[1]
def nearest_symbol(p, limit=6):
    return min((int(i) for i in glyph_tree.query(Point(p).buffer(limit))), key=lambda i: symbols[i]['q'].distance(Point(p)) + .1*math.dist(nodes[centre[i]], p), default=None)
for n, p in reviewed['symbolOwners']:
    i = nearest_symbol(p); assert i is not None, (n, p); owner[i] = n
closed = {nearest_symbol(p) for p in reviewed['noStation']}
owned = {i: stop_id(n) for i, n in owner.items() if n and i not in closed}
for g in groups.values():
    has = [i for i in g if i in owned]
    for i in g:
        if has and i not in owned and i not in closed: owned[i] = owned[min(has, key=lambda k: math.dist(nodes[centre[i]], nodes[centre[k]]))]
# The second platform of a stop, printed on the lane of the other direction.
for i, s in enumerate(symbols):
    if i in owned or i in closed or s['k'] == 'ring': continue
    options = [k for k in glyph_tree.query(s['q'].buffer(24)) if k in owned and symbols[k]['k'] != 'ring' and touches[k] & touches[i] == set()]
    if options:
        k = min(options, key=lambda k: math.dist(nodes[centre[i]], nodes[centre[k]]))
        if math.dist(nodes[centre[i]], nodes[centre[k]]) < 24: owned[i] = owned[k]

# --- Output ----------------------------------------------------------------------
rnd = lambda v: round(v, 2)
def svg(points, close=False): return 'M' + ' L'.join(f'{rnd(x)} {rnd(y)}' for x, y in points) + ('Z' if close else '')
def point(p): return {'x': rnd(p[0]), 'y': rnd(p[1])}
members = collections.defaultdict(list)
for i, sid in sorted(owned.items()): members[sid].append(i)
positions, station_shapes = {}, {}
for sid, own in members.items():
    main = max(own, key=lambda i: (thick(i), symbols[i]['q'].area)); positions[sid] = point(nodes[centre[main]])
    parts = [symbols[i]['q'] for i in own]
    parts += [c.buffer(.25, join_style=2) for c in connectors
              if (ends := [i for i in glyph_tree.query(c.buffer(1)) if symbols[i]['q'].distance(c) < .8]) and all(owned.get(i) == sid for i in ends)]
    merged, also = unary_union([p.buffer(.12) for p in parts]).buffer(-.12), []
    for i in own:
        q = symbols[i]['q']; a, b = sides(q); c = nodes[centre[i]]
        spots = [] if i == main else [c]
        if b > a + 4:
            xy = list(q.minimum_rotated_rectangle.exterior.coords); m = [((xy[k][0]+xy[k+1][0])/2, (xy[k][1]+xy[k+1][1])/2) for k in range(4)]
            spots += [((p[0]*(b-a)+c[0]*a)/b, (p[1]*(b-a)+c[1]*a)/b) for p in m if abs(math.dist(p, c) - b/2) < .2]
        also += [point(p) for p in spots]
    if also: positions[sid]['also'] = also
    if len(own) > 1 or sides(merged)[1] > 5.9 or thick(main):
        x0, y0, x1, y1 = merged.bounds
        station_shapes[sid] = {'path': ' '.join(svg(list(p.exterior.simplify(.05).coords)[:-1], True) for p in polygons(merged)),
                               'width': rnd(x1-x0), 'height': rnd(y1-y0), 'x': rnd((x0+x1)/2), 'y': rnd((y0+y1)/2), 'interchange': True}
        if any(map(thick, own)): station_shapes[sid]['major'] = True
for n, p in reviewed['handPlaced'].items(): positions.setdefault(stop_id(n), point(p))
# Stations on the normal track of a diverted line, joined to the night bus stop of the same name.
for n, p in diverted['stations'].items():
    sid, symbol = stop_id(n), Point(p).buffer(5); buses = [symbols[i]['q'] for i in members.get(sid, [])]
    for q in buses: symbol = symbol.union(LineString([p, q.centroid.coords[0]]).buffer(1.8)).union(q)
    x0, y0, x1, y1 = symbol.bounds; positions[sid] = point(p)
    if buses and math.dist(p, buses[0].centroid.coords[0]) > 3: positions[sid]['also'] = [point(q.centroid.coords[0]) for q in buses]
    station_shapes[sid] = {'path': svg(list(symbol.exterior.simplify(.05).coords)[:-1], True), 'width': rnd(x1-x0), 'height': rnd(y1-y0),
                           'x': rnd((x0+x1)/2), 'y': rnd((y0+y1)/2), 'interchange': True, 'major': True}
rid = lambda line: 'at-vienna:route:' + line
modes = {r['name']: r for r in base['routes'] + trams['routes']}
routes, missing = [], []
for line in [*rapid, *night_lines]:
    ps = [(None, None, rapid[line])] if line in rapid else patterns[line]
    missing += [(line, n) for _, _, seq in ps for n in seq if stop_id(n) not in positions]
    ids = [list(dict.fromkeys(stop_id(n) for n in seq)) for _, _, seq in ps]
    routes.append({'id': rid(line), 'name': line, 'mode': 'rail' if line == 'BB' else modes[line]['mode'] if line in rapid else 'bus',
                   'color': modes[line]['color'] if line in rapid else NIGHT, 'regionIds': ['at-vienna'], 'stopIds': list(dict.fromkeys(s for x in ids for s in x)),
                   **({} if line in rapid else {'patterns': [{'direction': d, 'stopIds': x} for (d, _, _), x in zip(ps, ids)]})})
if missing: print('Stops without a symbol:', *sorted(set(missing)), sep='\n  ')
names = {stop_id(n): n for l in patterns.values() for _, _, seq in l for n in seq}
served = list(dict.fromkeys(s for r in routes for s in r['stopIds'] if s in positions))
for r in routes:
    r['stopIds'] = [s for s in r['stopIds'] if s in positions]
    for p in r.get('patterns', []): p['stopIds'] = [s for s in p['stopIds'] if s in positions]
stops = [{'id': s, 'name': known[s]['name'] if s in known else names[s], 'regionIds': ['at-vienna']} for s in served]
lines_at = collections.defaultdict(set)
for r in routes:
    for s in r['stopIds']: lines_at[s].add(r['name'])
colours = {NIGHT: '#3f6fc4', WORK: WORK, OFF: OFF, BB: '#2f7fc1'}
kind = lambda line: UBAHN.get(line) or {'S45': S45, 'BB': BB}.get(line) or ('s' if line[0] == 'S' else 'bus')
segments, untraced = [], 0
gone = LineString(diverted['printed']).buffer(1.5, cap_style=2)
ends = [(stop_id(n), set(names), d) for n, (names, d) in reviewed['lineEnds'].items()]
for j, l in enumerate(lines):
    c = l['c']; group = c if c in UBAHN.values() or c in (S45, BB) else FAMILY[c]
    by = {n for n in along[j] if kind(n) == group}
    if not by:
        untraced += 1; by = {n for i in touches if j in touches[i] and i in owned for n in lines_at[owned[i]] if kind(n) == group}
        by = by or {r['name'] for r in routes if kind(r['name']) == group}
    broad = l['w'] > 3
    if c == CLOSED: c = TRUNK if 'S1' in by else SBAHN
    here = LineString(l['p'])
    if broad: by = next((set(names) for p, names in reviewed['trackLines'] if here.distance(Point(p)) < 1.5), by)
    kept = here.difference(gone) if broad else here
    for sid, names, (dx, dy) in ends:
        if by & names: x, y = positions[sid]['x'], positions[sid]['y']; kept = kept.difference(LineString([(x, y), (x+90*dx, y+90*dy)]).buffer(2.5, cap_style=2))
    if kept.length < 3 < here.length: continue
    if kept.geom_type != 'LineString': kept = max(kept.geoms, key=lambda g: g.length)
    segments.append({'id': f'night-{j}', 'path': svg(kept.coords), 'routeIds': sorted(rid(n) for n in by), 'color': colours.get(c, c),
                     'width': 6 if broad else (1.8 if FAMILY.get(c) == 'bus' else 2.2) if l['w'] > 1.1 else 1.3, 'layer': 20 if broad else 12 if c == BB else 8 if c == NIGHT else 7})
segments.append({'id': 'night-normal-track', 'path': svg(diverted['track']), 'routeIds': [rid(diverted['line'])], 'color': SBAHN, 'width': 6, 'layer': 20})
# Dots where trains go on beyond the map.
tips = []
for sid, names, (dx, dy) in ends:
    p = positions[sid]; rail = 'BB' not in names; start, stop = (11, 88) if rail else (6.5, 60)
    tips.append({'x': p['x']+dx*stop, 'y': p['y']+dy*stop})
    segments.append({'id': 'night-end-' + sid.split(':')[-1], 'path': svg([(p['x']+dx*start, p['y']+dy*start), (tips[-1]['x'], tips[-1]['y'])]), 'routeIds': sorted(map(rid, names)),
                     'color': SBAHN if rail else colours[BB], 'width': 6 if rail else 3.4, 'layer': 20 if rail else 12, 'dash': [.1, 9.5] if rail else [.1, 6], 'continuation': True})
paths = {r['id']: ' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in routes}
xs, ys = zip(*[(q['x'], q['y']) for s in served for q in [positions[s], *positions[s].get('also', [])]] + [(q['x'], q['y']) for q in tips])
view = [math.floor(min(xs))-40, math.floor(min(ys))-40, math.ceil(max(xs)-min(xs))+80, math.ceil(max(ys)-min(ys))+80]
out = ROOT / 'src/data/extensions/vienna-night.json'
out.write_text(json.dumps({'schemaVersion': 1, 'id': 'vienna-night', 'name': 'Wien',
    'source': {'title': 'Wiener Linien – GTFS und Gesamtnetzplan Nacht (Datenstand September 2026)', 'url': 'https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip',
               'sha256': hashlib.sha256(GTFS.read_bytes()).hexdigest(), 'planSha256': hashlib.sha256(PLAN.read_bytes()).hexdigest(), 'serviceDates': [WORKDAY, DAY_OFF],
               'attribution': 'Datenquelle: Stadt Wien – Wiener Linien. CC BY.'},
    'regions': [{'id': 'at-vienna', 'name': 'Wien'}], 'stops': stops, 'routes': routes,
    'map': {'viewBox': view, 'dense': True, 'backgroundAreas': trams['map']['combinedMap']['backgroundAreas'],
            'positions': {s: positions[s] for s in sorted(served)}, 'stationShapes': {s: station_shapes[s] for s in served if s in station_shapes},
            'segments': segments, 'routePaths': paths}}, ensure_ascii=False, separators=(',', ':')) + '\n')

# --- Report ------------------------------------------------------------------------
called = {s['id']: s['name'] for s in stops}
where = lambda i: (round(nodes[centre[i]][0]), round(nodes[centre[i]][1]))
print(len(routes), 'lines,', len(stops), 'stops,', len(segments), 'strokes,', untraced, 'untraced', view)
print('symbols left out:', [(symbols[i]['k'], *where(i)) for i in range(len(symbols)) if owned.get(i) not in called])
print('two or more symbols far apart:', sorted(((round(max(math.dist((p['x'], p['y']), (q['x'], q['y'])) for q in p['also'])), called[s]) for s, p in positions.items() if s in called and p.get('also')), reverse=True)[:16])
print('closer to another label:')
for i, n in owner.items():
    if n not in label_distance or thick(i) or i in closed: continue
    own = label_distance[n].get(i, 99)
    other = min(((box(t['x0'], t['y']-4.6, t['x1'], t['y']+.8).distance(symbols[i]['q']), t['t']) for t in texts), default=(99, ''))
    if own > other[0] + 5 or own > 14: print('  ', n, round(own), other[1], where(i))
