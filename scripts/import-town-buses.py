"""Condense OpenStreetMap town bus routes for build-schematic-maps.mjs.

Usage: python3 scripts/import-town-buses.py routes.json rivers.json stations.json
The files are Overpass API answers; the queries are in docs/STADTBUSSE.md.
Data (c) OpenStreetMap contributors, ODbL. Trains come from ostregion.json, only
the location of their stations from OpenStreetMap.
"""
import collections, heapq, json, math, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
# id: name, start of the route names, rivers drawn for orientation
TOWNS = {
    'amstetten': ('Amstetten', 'Stadtbus Amstetten', ['Ybbs']),
    'baden': ('Baden', 'Citybus Baden', ['Schwechat']),
    'eisenstadt': ('Eisenstadt', 'Stadtbus Eisenstadt', []),
    'hollabrunn': ('Hollabrunn', 'Stadtverkehr Hollabrunn', []),
    'klosterneuburg': ('Klosterneuburg', 'Stadtbus Klosterneuburg', ['Donau']),
    'korneuburg': ('Korneuburg', 'Stadtbus Korneuburg', ['Donau']),
    'krems': ('Krems', 'Stadtbus Krems', ['Donau']),
    'mattersburg': ('Mattersburg', 'Mattersburger Autobus', []),
    'moedling': ('Mödling', 'Stadtbus Mödling', []),
    'st-poelten': ('St. Pölten', 'LUP', ['Traisen']),
    'stockerau': ('Stockerau', 'Stadtverkehr Stockerau', []),
    'waidhofen': ('Waidhofen an der Ybbs', 'Citybus Waidhofen', ['Ybbs']),
    'wiener-neustadt': ('Wiener Neustadt', 'Stadtbus Wiener Neustadt', ['Leitha']),
    'ybbs': ('Ybbs an der Donau', 'Stadtbus Ybbs', ['Donau']),
}
# Dozens of school and depot variants: only journeys along most of the line count.
REGULAR_ONLY = {'wiener-neustadt'}
routes, rivers, stations = (json.loads(pathlib.Path(p).read_text())['elements'] for p in sys.argv[1:4])
nodes = {e['id']: e for e in routes if e['type'] == 'node'}
ways = {e['id']: e for e in routes if e['type'] == 'way'}
where = {n: (g['lon'], g['lat']) for w in ways.values() for n, g in zip(w['nodes'], w['geometry'])}
where.update({n: (e['lon'], e['lat']) for n, e in nodes.items()})
def metres(a, b): return math.hypot((a[0]-b[0])*111320*math.cos(math.radians(48)), (a[1]-b[1])*110574)
def clean(name): return re.sub(r'\s+', ' ', name).replace('P+R', 'P&R').strip()
def street(graph, a, b):
    dist, back, queue = {a: 0}, {}, [(0, a)]
    while queue:
        d, x = heapq.heappop(queue)
        if x == b: break
        if d > dist[x]: continue
        for y, w in graph[x]:
            if d + w < dist.get(y, math.inf): dist[y] = d + w; back[y] = x; heapq.heappush(queue, (d + w, y))
    if b not in dist: return None
    out = [b]
    while out[-1] != a: out.append(back[out[-1]])
    return out[::-1]
# Railway: neighbouring stations and the lines between them, as on the regional map.
region = json.loads((ROOT / 'src/data/networks/ostregion.json').read_text())
# The next station beyond the state border, which the station query leaves out.
OUTSIDE = {"Oberland OÖ": (14.74464, 47.90222)}
OSM_NAME = {'Krems': 'Krems an der Donau', 'Mattersburg Nord': 'Mattersburg Hirtengasse', 'St. Pölten Traisenpark/P+R Nord': 'St. Pölten Traisenpark',
            'Waidhofen/Ybbs Stadt': 'Stadt Waidhofen an der Ybbs', 'Waidhofen/Ybbs': 'Waidhofen an der Ybbs', 'Wöllersdorf Marchgraben Bf': 'Wöllersdorf Marchgraben',
            'Wiener Neustadt Anemonensee': 'Wr. Neustadt Anemonensee', 'Katzelsdorf': 'Katzelsdorf a.d. Leitha', 'Ybbs/Donau': 'Ybbs an der Donau',
            'Neumarkt/Ybbs-Karlsbach': 'Neumarkt an der Ybbs-Karlsbach', 'Böhlerwerk an der Ybbs': 'Böhlerwerk', 'Rohrendorf bei Krems': 'Rohrendorf', 'Nußdorf': 'Wien Nußdorf', 'St. Egyden/Stfd': 'St. Egyden',
            'Wilhelmsburg/Traisen': 'Wilhelmsburg an der Traisen', 'Wulkaprodersdorf Rathausgasse': 'Wulkaprodersdorf Rathausgasse / Vulkaprodrštof Rathausgasse'}
full = lambda s: re.sub(r' Bf$', '', s).replace('/Ybbs', ' an der Ybbs').replace('/Donau', ' an der Donau').replace('P+R', 'P&R')
plain = lambda s: re.sub(r'[^a-zäöüß]', '', s.lower().replace('hauptbahnhof', 'hbf'))
places = {}
for e in stations: places.setdefault(plain(e['tags']['name']), (e['lon'], e['lat']))
title_of = {s['id']: s['name'] for s in region['stops']}
trains = {r['id']: r for r in region['routes'] if r['mode'] == 'rail'}
station_at = {i: places.get(plain(OSM_NAME.get(title_of[i], title_of[i]))) for i in sorted({s for r in trains.values() for s in r['stopIds']})}
station_at.update({i: p for i, n in title_of.items() for m, p in OUTSIDE.items() if n == m and not station_at.get(i)})
tracks = collections.defaultdict(set)
for s in region['map']['segments']:
    if s.get('stopIds'):
        for r in s['routeIds']:
            if r in trains: tracks[tuple(sorted(s['stopIds']))].add(r)
# Drawn without a stop pair on the regional map.
by_title = {n: i for i, n in title_of.items()}
for r in trains.values():
    for a, b, names in (('Wiener Neustadt Hauptbahnhof', 'Wiener Neustadt Anemonensee', ('REX97', 'R97', 'R98')), ('Wiener Neustadt Anemonensee', 'Bad Fischau', ('REX97', 'R97'))):
        if r['name'] in names: tracks[tuple(sorted((by_title[a], by_title[b])))].add(r['id'])
for town, (title, prefix, names) in TOWNS.items():
    members = [e for e in routes if e['type'] == 'relation' and e['tags']['name'].startswith(prefix)]
    if town in REGULAR_ONLY:
        calls = lambda e: sum(m['role'].startswith('stop') for m in e['members'])
        longest = collections.Counter()
        for e in members: longest[e['tags']['ref']] = max(longest[e['tags']['ref']], calls(e))
        members = [e for e in members if calls(e) >= .6*longest[e['tags']['ref']] and 'Durchbindung' not in e['tags'].get('description', '')]
    at, name_of, lines = collections.defaultdict(list), {}, {}
    stops_of = {}
    for r in members:
        ids = [m['ref'] for m in r['members'] if m['type'] == 'node' and m['role'].startswith('stop') and nodes[m['ref']].get('tags', {}).get('name')]
        if len(ids) < 3: continue
        stops_of[r['id']] = ids
        for i in ids:
            name_of[i] = clean(nodes[i]['tags']['name'])
            if where[i] not in at[name_of[i]]: at[name_of[i]].append(where[i])
    unrouted = 0
    for r in members:
        ids = stops_of.get(r['id'])
        if not ids: continue
        graph = collections.defaultdict(list)
        for m in r['members']:
            if m['type'] != 'way' or m['ref'] not in ways or m['role'].startswith('platform'): continue
            for a, b in zip(ways[m['ref']]['nodes'], ways[m['ref']]['nodes'][1:]):
                d = metres(where[a], where[b]); graph[a].append((b, d)); graph[b].append((a, d))
        ref = r['tags']['ref']; line = lines.setdefault(ref, {'colour': None, 'stops': [], 'edges': []})
        line['colour'] = line['colour'] or r['tags'].get('colour')
        for i in ids:
            if name_of[i] not in line['stops']: line['stops'].append(name_of[i])
        for a, b in zip(ids, ids[1:]):
            way = street(graph, a, b); unrouted += way is None
            # A line also runs through stops it does not serve.
            path = [name_of[a]]
            for n in [*(way or []), b]:
                if n in name_of and name_of[n] != path[-1]: path.append(name_of[n])
            if len(set(path)) != len(path): path = [name_of[a], name_of[b]]
            for x, y in zip(path, path[1:]):
                e = sorted((x, y))
                if x != y and e not in line['edges']: line['edges'].append(e)
    spread = {n: round(max(metres(p, q) for p in ps for q in ps)) for n, ps in at.items()}
    stops = {n: [round(sum(p[k] for p in ps)/len(ps), 6) for k in (0, 1)] for n, ps in sorted(at.items())}
    # A station is the stop in front of it, if that has the same name or adds 'Bahnhof'.
    same = lambda stop, station: plain(stop.replace(' Bahnhof', '')) == plain(full(station)) or (stop.endswith('Bahnhof') and plain(stop).startswith(plain(full(station))))
    label = {}
    for i, p in station_at.items():
        if not p: continue
        d, n = min((metres(p, q), n) for n, q in stops.items())
        if d > 700: continue
        front = sorted((metres(p, q), m) for m, q in stops.items() if metres(p, q) < 300 and same(m, title_of[i]))
        label[i] = front[0][1] if front else full(title_of[i])
    for i, n in label.items():
        if n not in stops: stops[n] = [round(c, 6) for c in station_at[i]]
    rail = {'lines': {}, 'tracks': [], 'exits': []}
    for (a, b), rs in sorted(tracks.items()):
        if a not in label and b not in label: continue
        for bb in (False, True):
            ids = sorted(r for r in rs if (trains[r]['name'] == 'BB') == bb)
            if not ids: continue
            group, lines_here = 'BB' if bb else 'rail', sorted({trains[r]['name'] for r in ids})
            if a in label and b in label: rail['tracks'].append([label[a], label[b], group, lines_here])
            else:
                inner, outer = (a, b) if a in label else (b, a)
                if station_at.get(outer): rail['exits'].append([label[inner], [round(c, 5) for c in station_at[outer]], group, lines_here])
                else: print('   no location for', title_of[outer], 'next to', title_of[inner])
    for r in trains.values():
        own = [label[i] for i in r['stopIds'] if i in label]
        if own: rail['lines'][r['name']] = own
    box = [min(p[0] for p in stops.values())-.04, min(p[1] for p in stops.values())-.03, max(p[0] for p in stops.values())+.04, max(p[1] for p in stops.values())+.03]
    water = []
    for river in names:
        parts = [[(g['lon'], g['lat']) for g in w['geometry']] for w in rivers if w['type'] == 'way' and w['tags'].get('name') == river]
        while True:  # join consecutive ways
            pair = next(((a, b) for a in parts for b in parts if a is not b and a[-1] == b[0]), None)
            if not pair: break
            parts = [p for p in parts if p is not pair[0] and p is not pair[1]] + [pair[0] + pair[1][1:]]
        for p in parts:
            inside = [i for i, (x, y) in enumerate(p) if box[0] < x < box[2] and box[1] < y < box[3]]
            if len(inside) > 1 and sum(metres(a, b) for a, b in zip(p, p[1:])) > 900: water.append({'name': river, 'path': [[round(c, 5) for c in q] for q in p[inside[0]:inside[-1]+1]]})
    order = lambda r: (int(re.sub(r'\D', '', r) or 0), r)
    out = {'id': town, 'name': title, 'stops': stops, 'lines': {r: lines[r] for r in sorted(lines, key=order)}, 'rail': rail, 'rivers': water}
    (ROOT / f'scripts/reference/schematic/{town}.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(title, len(stops), 'stops', {r: (l['colour'], len(l['stops']), len(l['edges'])) for r, l in out['lines'].items()}, 'rivers', [(w['name'], len(w['path'])) for w in water],
          'stations', [f'{title_of[i]} = {n}' for i, n in label.items()], 'exits', len(rail['exits']), 'unrouted', unrouted, 'spread', {n: s for n, s in spread.items() if s > 350})
