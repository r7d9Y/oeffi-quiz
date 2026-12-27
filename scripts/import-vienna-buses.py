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
import collections, csv, datetime, hashlib, heapq, io, json, math, pathlib, re, sys, warnings, zipfile
warnings.filterwarnings('ignore')
import pymupdf
from shapely import make_valid
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import split, unary_union
from shapely.strtree import STRtree
ROOT = pathlib.Path(__file__).resolve().parents[1]
PLAN, GTFS = map(pathlib.Path, sys.argv[1:3])
DATE = sys.argv[3] if len(sys.argv) > 3 else '20270119'
BUS, TRAM, BB, BLACK = '#0a295d', '#c00808', '#005792', '#1a1a18'
COLORS = {BUS: '#3f6fc4', TRAM: '#d8323c', BB: '#2f7fc1'}
load = lambda p: json.loads((ROOT / p).read_text())
base, trams = load('src/data/networks/vienna.json'), load('src/data/extensions/vienna-trams.json')
reviewed = load('scripts/reference/vienna-buses.json')
SAME, LABELS = reviewed['sameStop'], reviewed['planLabels']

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

# --- Plan: shapes ----------------------------------------------------------
page = pymupdf.open(PLAN)[0]
def hexcolor(c): return None if c is None else '#%02x%02x%02x' % tuple(round(v * 255) for v in c)
def outline(drawing):
    rings, current, end = [], [], None
    for item in drawing['items']:
        if item[0] == 're':
            r = item[1]; rings.append([(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)]); continue
        if item[0] == 'qu':
            q = item[1]; rings.append([tuple(q.ul), tuple(q.ur), tuple(q.lr), tuple(q.ll)]); continue
        if end is None or math.dist(end, item[1]) > .01:
            if current: rings.append(current)
            current = [tuple(item[1])]
        if item[0] == 'l': end = item[2]; current.append(tuple(end))
        else:
            a, b, c, d = (tuple(p) for p in item[1:5]); end = item[4]
            for k in range(1, 9):
                u = k / 8; v = 1 - u
                current.append(tuple(v**3*a[i] + 3*v*v*u*b[i] + 3*v*u*u*c[i] + u**3*d[i] for i in (0, 1)))
    if current: rings.append(current)
    shape = None
    for ring in rings:
        if len(ring) > 2:
            p = make_valid(Polygon(ring)); shape = p if shape is None else shape.symmetric_difference(p)
    return shape
def polygons(g): return [g] if g.geom_type == 'Polygon' else [p for h in getattr(g, 'geoms', []) for p in polygons(h)]
def sides(p):
    xy = list(p.minimum_rotated_rectangle.exterior.coords)
    return sorted((math.dist(xy[0], xy[1]), math.dist(xy[1], xy[2])))
def corners(ring):
    out = []
    for p in ring:
        if not out or math.dist(out[-1], p) > .03: out.append(p)
    if math.dist(out[0], out[-1]) < .03: out.pop()
    i = 0
    while i < len(out) and len(out) > 4:
        if LineString([out[i-1], out[(i+1) % len(out)]]).distance(Point(out[i])) < .02: out.pop(i); i = max(0, i-1)
        else: i += 1
    return out
def centre_line(p):
    """(error, points, width) of an expanded stroke with flat or round ends."""
    o = corners(list(p.exterior.coords)[:-1]); n = len(o)
    if n < 4: return None
    length = p.exterior.length; w = (length - math.sqrt(max(0, length**2 - 16*p.area))) / 4
    def heading(i):
        a, b = o[i % n], o[(i+1) % n]; d = math.dist(a, b); return (b[0]-a[0])/d, (b[1]-a[1])/d
    caps = []
    for i in range(n):
        run = 0
        for m in range(1, min(n-2, 22)):
            run += math.dist(o[(i+m-1) % n], o[(i+m) % n])
            if run > 1.9*w + .1: break
            if abs(math.dist(o[i], o[(i+m) % n]) - w) < .3*w + .05:
                a, b = heading(i-1), heading(i+m)
                if a[0]*b[0] + a[1]*b[1] < -.95: caps.append((i, m))
    best = None
    for x, (i, m) in enumerate(caps):
        for k, m2 in caps[x+1:]:
            if k < i+m or k+m2 > i+n: continue
            one = [o[q % n] for q in range(i+m, k+1)]; two = [o[q % n] for q in range(k+m2, i+n+1)][::-1]
            if len(one) < 2 or len(two) < 2: continue
            if len(one) == len(two): line = [((a[0]+b[0])/2, (a[1]+b[1])/2) for a, b in zip(one, two)]
            else:
                l1, l2 = LineString(one), LineString(two)
                at = sorted({0, 1, *(l1.project(Point(q), normalized=True) for q in one), *(l2.project(Point(q), normalized=True) for q in two)})
                line = [((a.x+b.x)/2, (a.y+b.y)/2) for a, b in ((l1.interpolate(q, normalized=True), l2.interpolate(q, normalized=True)) for q in at)]
            c = LineString(line)
            if c.length < .1: continue
            error = p.symmetric_difference(c.buffer(w/2, cap_style=1 if m > 1 else 2, join_style=2)).area / p.area
            if best is None or error < best[0]: best = error, line, w
    return best

strokes, symbols, frames, connectors = [], [], [], []
def stroke(color, points, width, dot=False): strokes.append(dict(c=color, p=points, w=width, dot=dot))
def symbol(kind, color, shape): symbols.append(dict(k=kind, c=color, q=shape))
for drawing in page.get_drawings():
    color, r = hexcolor(drawing['fill']), drawing['rect']
    if drawing['type'] == 's' or color not in (BUS, TRAM, BB, BLACK): continue
    if (r.x0 > 2060 and r.y0 > 970) or (r.x0 < 830 and r.y1 < 125): continue  # legend and title
    whole = outline(drawing)
    if whole is None: continue
    for p in polygons(whole):
        if p.area < .3: continue
        a, b = sides(p); fill = p.area / (a*b)
        if color == BLACK:
            holes = [Polygon(h) for h in p.interiors]; body = Polygon(p.exterior)
            if sum(h.area for h in holes) > 1.2 and a > 2.4:
                thick = p.area / ((p.exterior.length + p.interiors[0].length) / 2)
                if thick < .75 and body.area > 60: frames.append(body.buffer(1))  # pictograms
                # Neither tiny marks nor the small triangles showing a direction.
                elif not (body.area < 9 and a*b < 11) and not (thick < .6 and body.area < .7*a*b): symbols.append(dict(k='ring', c=color, q=body, thick=thick))
            elif 2.3 < a < 3.6 and fill > .93 and b > 3.5: connectors.append(p)
            elif 1.6 < a < 2.8 and 3.2 < b < 5 and .7 < fill < .86: symbol('half', color, p)
            continue
        if a > 8.4 and fill > .9: continue  # line number boxes
        if 3.8 < a < 4.7 and b < 4.8 and fill > .72: symbol('dot', color, p); continue
        if 5.8 < a < 6.6 and b < 6.7 and .7 < fill < .85: symbol('dot', color, p.centroid.buffer(2.15)); continue
        if 5.8 < a < 7.2 and b < 7.4 and fill > .95: symbol('dot', color, p.buffer(-1, join_style=2)); continue
        if (3.8 < a < 4.7 and b < 6.5 and fill > .72) or (1.8 < a < 2.6 and 3.6 < b < 4.8 and .7 < fill < .86): symbol('half', color, p); continue
        line = centre_line(p)
        if 1.7 < a < 3.6 and 5.5 < b < 8.6 and fill < .62 and not (line and line[0] < .12 and line[2] < 1.7): continue  # arrows
        if a < 2 and b < 1.9: stroke(color, [(p.centroid.x, p.centroid.y)], b, True)
        elif line and line[0] < .2 and line[2] < 2.4: stroke(color, line[1], line[2])
        elif a < 2 and (not line or line[0] < .65):
            q = list(p.minimum_rotated_rectangle.exterior.coords); q = q[:4] if math.dist(q[0], q[1]) < math.dist(q[1], q[2]) else q[1:5]
            stroke(color, [((q[0][0]+q[1][0])/2, (q[0][1]+q[1][1])/2), ((q[2][0]+q[3][0])/2, (q[2][1]+q[3][1])/2)], 1.5)
        elif p.interiors and fill < .2 and not (16 < a < 21.5 and 46 < b < 64):  # closed loops
            w = p.area / ((p.exterior.length + p.interiors[0].length) / 2)
            stroke(color, list(Polygon(p.exterior).buffer(-w/2, join_style=2).simplify(.1).exterior.coords), w)
symbols = [s for s in symbols if not any(f.area < 200 and f.contains(s['q']) for f in frames)]

for a, b in reviewed['splitSymbols']:  # two stations drawn as one outline
    cut = LineString([a, b]); i = next(i for i, s in enumerate(symbols) if s['q'].intersection(cut).length > 1)
    one = symbols.pop(i); symbols += [dict(one, q=q) for q in polygons(split(one['q'], cut))]

# --- Plan: dashed and dotted strokes become continuous lines -----------------
short = [l for l in strokes if l['dot'] or LineString(l['p']).length <= 15]
lines = [dict(c=l['c'], w=l['w'], p=l['p']) for l in strokes if not (l['dot'] or LineString(l['p']).length <= 15)]
tips = lambda l: (l['p'][0], l['p'][-1])
def leaving(l, e):
    p = l['p'] if e else l['p'][::-1]
    if len(p) < 2: return None
    d = math.dist(p[-2], p[-1]); return (p[-1][0]-p[-2][0])/d, (p[-1][1]-p[-2][1])/d
pairs = []
tree = STRtree([LineString(l['p']) if len(l['p']) > 1 else Point(l['p'][0]) for l in short])
for a, A in enumerate(short):
    limit = 4.2 if A['dot'] else 3.4
    for b in tree.query(tree.geometries[a].buffer(limit)):
        B = short[b]
        if b <= a or A['c'] != B['c'] or A['dot'] != B['dot'] or abs(A['w']-B['w']) > .5: continue
        for ea in (0, 1):
            for eb in (0, 1):
                p, q = tips(A)[ea], tips(B)[eb]; d = math.dist(p, q)
                if d > limit: continue
                da, db = leaving(A, ea), leaving(B, eb); turn = 0
                if da and db and d > .4:
                    v = (q[0]-p[0])/d, (q[1]-p[1])/d; turn = 2 - v[0]*da[0] - v[1]*da[1] + v[0]*db[0] + v[1]*db[1]
                pairs.append((d + 3*turn, a, ea, int(b), eb))
            if A['dot']: break
parent = list(range(len(short)))
def find(parent, x):
    while parent[x] != x: x = parent[x]
    return x
used, joined = set(), collections.defaultdict(list)
for cost, a, ea, b, eb in sorted(pairs):
    if find(parent, a) == find(parent, b): continue
    if short[a]['dot']:
        def bends(x, y):
            for z in joined[x]:
                p, q, r = short[z]['p'][0], short[x]['p'][0], short[y]['p'][0]
                if (q[0]-p[0])*(r[0]-q[0]) + (q[1]-p[1])*(r[1]-q[1]) < .2*math.dist(p, q)*math.dist(q, r): return True
        if len(joined[a]) > 1 or len(joined[b]) > 1 or bends(a, b) or bends(b, a): continue
    elif (a, ea) in used or (b, eb) in used or cost > 9: continue
    used |= {(a, ea), (b, eb)}; joined[a].append(b); joined[b].append(a); parent[find(parent, a)] = find(parent, b)
chains = collections.defaultdict(list)
for i in range(len(short)): chains[find(parent, i)].append(i)
for members in chains.values():
    order = [next((m for m in members if len(joined[m]) < 2), members[0])]
    while True:
        following = [x for x in joined[order[-1]] if x not in order]
        if not following: break
        order.append(following[0])
    points = []
    for k, m in enumerate(order):
        p = list(short[m]['p'])
        if len(p) > 1:
            if points: flip = math.dist(p[-1], points[-1]) < math.dist(p[0], points[-1])
            else: flip = len(order) > 1 and min(math.dist(p[0], x) for x in tips(short[order[1]])) < min(math.dist(p[-1], x) for x in tips(short[order[1]]))
            if flip: p.reverse()
        points += p
    if len(points) > 1:
        lines.append(dict(c=short[order[0]]['c'], w=short[order[0]]['w'], dash=True, p=list(LineString(points).simplify(.35).coords)))
# Close the gap between the last dash and the line it belongs to.
shapes = [LineString(l['p']) for l in lines]; tree = STRtree(shapes)
for i, l in enumerate(lines):
    for e in (0, -1) if l.get('dash') else ():
        p, q = l['p'][e], l['p'][1 if e == 0 else -2]; d = math.dist(p, q); v = (p[0]-q[0])/d, (p[1]-q[1])/d
        if any(j != i and shapes[j].distance(Point(p)) < .8 for j in tree.query(Point(p).buffer(1))): continue
        options = []
        for j in tree.query(Point(p).buffer(6)):
            if j == i or lines[j]['c'] != l['c']: continue
            hit = LineString([p, (p[0]+6*v[0], p[1]+6*v[1])]).intersection(shapes[j])
            for r in [*tips(lines[j]), shapes[j].interpolate(shapes[j].project(Point(p))).coords[0], *(hit.coords if hit.geom_type == 'Point' and not hit.is_empty else [])]:
                far = math.dist(p, r)
                if not .01 < far < 5.5: continue
                ahead = ((r[0]-p[0])*v[0] + (r[1]-p[1])*v[1]) / far
                if ahead > (-.2 if r in tips(lines[j]) and lines[j].get('dash') else .6): options.append((far + 3*(1-ahead), r))
        if options: l['p'].insert(0 if e == 0 else len(l['p']), min(options)[1])
for extra in reviewed['extraLines']: lines.append(dict(c=BUS, w=1.5, p=[tuple(p) for p in extra]))
lines = [dict(l, p=list(LineString(l['p']).simplify(.05).coords)) for l in lines if LineString(l['p']).length > (12 if l['c'] == BB else 1.5)]  # BB: without its logos
shapes = [LineString(l['p']) for l in lines]; tree = STRtree(shapes)
# One-directional stops are printed as half dots beside the stroke; the quiz
# uses full dots on the line, which are easier to see and to hit.
for s in symbols:
    if s['k'] != 'half' or s['c'] == BLACK: continue
    near = min((j for j in tree.query(s['q'].buffer(3)) if lines[j]['c'] == s['c']), key=lambda j: shapes[j].distance(s['q']), default=None)
    if near is not None: s['q'] = shapes[near].interpolate(shapes[near].project(s['q'].centroid)).buffer(2.15)

# --- Lane graph ------------------------------------------------------------
glyph_tree = STRtree([s['q'] for s in symbols])
nodes, graph, stop_at = [], collections.defaultdict(list), {}
def node(p): nodes.append(tuple(p)); return len(nodes) - 1
def link(a, b, w, line=None): graph[a].append((b, w, line)); graph[b].append((a, w, line))
cuts, touches, centre = collections.defaultdict(list), collections.defaultdict(set), []
for i, s in enumerate(symbols):
    c = s['q'].centroid; n = node((c.x, c.y)); centre.append(n)
    for j in tree.query(s['q'].buffer(1.2)):
        if s['q'].distance(shapes[j]) > .9 or (s['k'] != 'ring' and s['c'] not in (BLACK, lines[j]['c'])): continue
        inside = shapes[j].intersection(s['q'].buffer(1.1)); d = shapes[j].project(c if inside.is_empty else inside.centroid)
        m = node(shapes[j].interpolate(d).coords[0]); cuts[j].append((d, m)); link(n, m, 1.5); stop_at[m] = i; touches[i].add(int(j))
for j, l in enumerate(lines):
    for e in (0, -1):
        p = l['p'][e]; m = node(p); cuts[j].append((0 if e == 0 else shapes[j].length, m))
        for i in tree.query(Point(p).buffer(1.7)):
            if i == j or shapes[i].distance(Point(p)) > 1.6: continue
            d = shapes[i].project(Point(p)); k = node(shapes[i].interpolate(d).coords[0]); cuts[i].append((d, k))
            link(m, k, .5 + (0 if lines[i]['c'] == l['c'] else 25))
for j, c in cuts.items():
    c.sort()
    for (a, m), (b, n) in zip(c, c[1:]): link(m, n, b-a, j)
cluster = list(range(len(symbols)))
for c in connectors:
    ends = [i for i in glyph_tree.query(c.buffer(1)) if symbols[i]['q'].distance(c) < .8]
    for a in ends[1:]: cluster[find(cluster, a)] = find(cluster, ends[0])
for i, s in enumerate(symbols):
    for j in glyph_tree.query(s['q'].buffer(.6)):
        if i < j and s['q'].distance(symbols[j]['q']) < .35 and s['k'] == symbols[j]['k'] == 'ring': cluster[find(cluster, i)] = find(cluster, int(j))
groups = collections.defaultdict(list)
for i in range(len(symbols)): groups[find(cluster, i)].append(i)
for g in groups.values():
    for x, a in enumerate(g):
        for b in g[x+1:]: link(centre[a], centre[b], 3 + .3*math.dist(nodes[centre[a]], nodes[centre[b]]))

# --- Labels: abbreviated names on the plan ----------------------------------
texts = []
for block in page.get_text('dict')['blocks']:
    for row in block.get('lines', []):
        if abs(row['dir'][0] - 1) > .01: continue
        parts = []
        for x in row['spans']:
            if not x['text'].strip(): continue
            if parts and x['bbox'][0] - parts[-1][-1]['bbox'][2] < 2.2 and not x['text'][:1].isupper(): parts[-1].append(x)
            else: parts.append([x])
        for spans in parts:
            y = spans[0]['origin'][1]; x0, x1, size = spans[0]['bbox'][0], spans[-1]['bbox'][2], spans[0]['size']
            if spans[0]['color'] != 0x1a1a18 or size > 8.5 or y < 20 or (x0 > 2060 and y > 1040) or (x0 < 820 and y < 120): continue
            texts.append(dict(t=''.join(x['text'] for x in spans).strip(), x0=x0, x1=x1, y=y, size=size))
def continues(a, b):
    if abs(a['size']-b['size']) > .3 or not 5.5 < b['y']-a['y'] < 1.35*a['size']+1: return False
    return abs(a['x0']-b['x0']) < 1.2 or abs(a['x1']-b['x1']) < 1.5 or abs(a['x0']+a['x1']-b['x0']-b['x1']) < 3
blocks = [[i] for i in range(len(texts))]; grow = blocks
for _ in range(4):
    grow = [g + [j] for g in grow for j, b in enumerate(texts) if continues(texts[g[-1]], b)]; blocks = blocks + grow
norm = lambda s: re.sub(r'[^a-z0-9äöüßéáó]', '', s.lower())
def pattern(text):
    text = text.lower()
    for short_form, long_form in (('bhf.', 'bahnhof'), ('gtl.', 'gürtel'), ('wh.', 'wohnhaus'), ('kh.', 'krankenhaus'), (' u. ', ' ')): text = text.replace(short_form, long_form)
    return ''.join('[a-zäöüßéáó0-9]*?' if c == '.' else c for c in text if c == '.' or norm(c))
names = {x for ps in patterns.values() for _, seq in ps for x in seq}
wanted = collections.defaultdict(list)
for n in names:
    for text in [n, *LABELS.get(n, [])]: wanted[norm(text)].append(n)
label_distance = collections.defaultdict(dict)
for g in blocks:
    expression = pattern(''.join(texts[i]['t'] for i in g))
    if len(re.sub(r'\[.*?\]\*\?', '', expression)) < 3: continue
    compiled = re.compile(expression); found = [n for k, ns in wanted.items() if k[0] == expression[0] and compiled.fullmatch(k) for n in ns]
    if not found: continue
    area = unary_union([box(texts[i]['x0'], texts[i]['y']-4.6, texts[i]['x1'], texts[i]['y']+.8) for i in g])
    for i in glyph_tree.query(area.buffer(34)):
        d = area.distance(symbols[i]['q']) + max(0, 3 - sum(len(texts[k]['t']) for k in g)/4)
        for n in found:
            if d < 34: label_distance[n][int(i)] = min(d, label_distance[n].get(int(i), 99))
closest = collections.defaultdict(lambda: 99)
for d in label_distance.values():
    for i, x in d.items(): closest[i] = min(closest[i], x)

# --- Follow every line through the drawing -----------------------------------
def walk(start, targets, limit=420):
    """Shortest ways along the lanes; passing an unrelated stop is unlikely."""
    dist, back, queue, todo = {start: 0}, {}, [(0, start)], set(targets)
    while queue and todo:
        d, x = heapq.heappop(queue)
        if d > dist[x]: continue
        todo.discard(x)
        if d > limit: break
        for y, w, line in graph[x]:
            nd = d + w + (9 if stop_at.get(y, stop_at.get(x)) != stop_at.get(x) else 0)
            if nd < dist.get(y, math.inf): dist[y] = nd; back[y] = x, line; heapq.heappush(queue, (nd, y))
    return dist, back
walks = {}
def ways(i):
    if i not in walks: walks[i] = walk(centre[i], [centre[k] for k in range(len(symbols)) if math.dist(nodes[centre[i]], nodes[centre[k]]) < 130], 260)
    return walks[i]
votes, along = collections.defaultdict(collections.Counter), collections.defaultdict(set)
by_hand = set(reviewed['handPlaced'])
for line, ps in patterns.items():
    if line == 'BB' or line in reviewed['handPlacedLines']: continue
    color = BUS if is_bus(line) else TRAM
    for _, seq in ps:
        seq = [n for n in seq if label_distance.get(n) and n not in by_hand]
        def emission(n, i):
            d = label_distance[n][i]
            return .9*d + (0 if any(lines[j]['c'] == color for j in touches[i]) else 14) + min(18, 1.6*max(0, d - closest[i] - 1.5))
        table = [{i: (emission(seq[0], i), None) for i in label_distance[seq[0]]}]
        for n in seq[1:]:
            options = sorted(label_distance[n], key=lambda i: emission(n, i))[:14]; row = {}
            for a in sorted(table[-1], key=lambda i: table[-1][i][0])[:14]:
                dist, _ = ways(a)
                for b in options:
                    d = dist.get(centre[b], 90 + math.dist(nodes[centre[a]], nodes[centre[b]]))
                    cost = table[-1][a][0] + (25 if a == b else .35*d) + emission(n, b)
                    if b not in row or cost < row[b][0]: row[b] = cost, a
            table.append(row)
        i = min(table[-1], key=lambda k: table[-1][k][0]); chosen = [i]
        for row in table[:0:-1]: i = row[i][1]; chosen.append(i)
        chosen.reverse()
        for n, i in zip(seq, chosen): votes[n][i] += 1
        for a, b in zip(chosen, chosen[1:]):
            dist, back = ways(a); x = centre[b]
            if a == b or x not in dist or dist[x] > 200: continue
            while x != centre[a]:
                x, j = back[x]
                if j is not None and lines[j]['c'] == color: along[j].add(line)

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
