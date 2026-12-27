"""Build the optional tram map from reviewed full-network-plan geometry.

No geographic interpolation or greedy station displacement. Anchors and track
corridors are reviewed source coordinates in reference/vienna-full-plan.json.
Run with Python 3 (stdlib only); the rapid-transit-only layout is untouched.
"""
import collections, heapq, json, math, pathlib
from map_geometry import center_corridors, simplify_path
ROOT = pathlib.Path(__file__).resolve().parents[1]
load = lambda p: json.loads((ROOT / p).read_text())
ref = load('scripts/reference/vienna-full-plan.json')
base = load('src/data/networks/vienna.json')
extension_file = ROOT / 'src/data/extensions/vienna-trams.json'
extension = json.loads(extension_file.read_text())
tram_colors = load('scripts/reference/vienna-tram-colors.json')
for route in extension['routes']:
    # Badges share one red; only the strokes of the tram map have shades.
    if route['name'] in tram_colors: route['color'] = '#d8323c'

anchors = ref['anchors']; edges = center_corridors(ref['edges'])

def project(p, a, b):
    v = [b[k] - a[k] for k in (0, 1)]
    t = max(0, min(1, sum((p[k]-a[k])*v[k] for k in (0,1))/sum(x*x for x in v)))
    q = [a[k]+t*v[k] for k in (0,1)]
    return math.dist(p,q), q, t

# The source separates parallel tracks; connect small junction gaps and crossings.
cuts = [[(0,e['a']),(1,e['b'])] for e in edges]; links = []
for i,e in enumerate(edges):
    for p in (e['a'],e['b']):
        for j,f in enumerate(edges):
            if i == j: continue
            d,q,t = project(p,f['a'],f['b'])
            if d < 9:
                cuts[j].append((t,q)); links.append((p,q))
    for j in range(i):
        f=edges[j]; a,b,c,d=e['a'],e['b'],f['a'],f['b']
        v=[b[k]-a[k] for k in (0,1)]; w=[d[k]-c[k] for k in (0,1)]
        det=v[0]*w[1]-v[1]*w[0]
        if abs(det)<1e-8: continue
        z=[c[k]-a[k] for k in (0,1)]
        t=(z[0]*w[1]-z[1]*w[0])/det; u=(z[0]*v[1]-z[1]*v[0])/det
        if 0<=t<=1 and 0<=u<=1:
            q=[a[k]+t*v[k] for k in (0,1)]
            cuts[i].append((t,q)); cuts[j].append((u,q))
points=[]; keys={}; graph=collections.defaultdict(list)
def node(p):
    key=tuple(round(x,2) for x in p)
    if key not in keys: keys[key]=len(points); points.append(p)
    return keys[key]
def link(i,j,source):
    d=math.dist(points[i],points[j]); graph[i].append((j,d,source)); graph[j].append((i,d,source))
for i,cc in enumerate(cuts):
    cc.sort(key=lambda x:x[0])
    for (_,a),(_,b) in zip(cc,cc[1:]): link(node(a),node(b),edges[i]['source'])
for a,b in links: link(node(a),node(b),None)

# A shared station can have several source ports (e.g. Schottentor). Attaching
# every line to a single closest lane would create a detour around the block.
original=[(i,j,source) for i,es in graph.items() for j,_,source in es if source is not None and i<j]
served={s for r in extension['routes'] for s in r['stopIds']}
nodes={}; splits=collections.defaultdict(list)
for sid,m in anchors.items():
    if sid not in served or m['y']>=1625: continue
    p=[m['x'],m['y']]
    options=sorted((project(p,points[i],points[j])[0],i,j,project(p,points[i],points[j])[1],source) for i,j,source in original)
    distance,_,_,q,_=options[0]
    k=len(points); points.append(q); nodes[sid]=k
    for d,i,j,qq,source in options:
        if d>distance+max(5,m.get('portRadius',0)): break
        kk=len(points); points.append(qq); link(k,kk,None); splits[(i,j,source)].append(kk)
for (i,j,source),ns in splits.items():
    ns=sorted([i,j]+ns,key=lambda k:math.dist(points[i],points[k]))
    for a,b in zip(ns,ns[1:]): link(a,b,source)

def route(a,b):
    explicit=ref['connections'].get(a+'|'+b)
    if explicit: return explicit, ['18-2026-directional-loop']
    if a not in nodes or b not in nodes:
        assert 'at-surroundings' in stops[a]['regionIds'] or 'at-surroundings' in stops[b]['regionIds']
        return [[anchors[s]['x'],anchors[s]['y']] for s in (a,b)], ['BB-rural-tail']
    start,end=nodes[a],nodes[b]; distances={start:0}; previous={}; queue=[(0,start)]
    while queue:
        d,i=heapq.heappop(queue)
        if d!=distances[i]: continue
        if i==end: break
        for j,w,source in graph[i]:
            if d+w<distances.get(j,math.inf):
                distances[j]=d+w; previous[j]=(i,source); heapq.heappush(queue,(d+w,j))
    assert end in distances, f'No source corridor: {a} → {b}'
    ns=[end]; sources=[]; i=end
    while i!=start:
        i,source=previous[i]; ns.append(i)
        if source is not None: sources.append(source)
    ps=[]
    for i in reversed(ns):
        if not ps or math.dist(ps[-1],points[i])>.05: ps.append(points[i])
    return simplify_path(ps), list(dict.fromkeys(reversed(sources)))

def line(ps):
    return ' '.join(('M' if i==0 else 'L')+f'{p[0]:.3f} {p[1]:.3f}' for i,p in enumerate(ps))
stops={s['id']:s for s in base['stops']+extension['stops']}
assert stops.keys()==anchors.keys(), 'Review anchors after changing the stop inventory'
# The full-network plan places these interchange symbols on the U-Bahn glyphs,
# even though the tram platforms run on adjacent track. Keep the shared quiz
# station IDs, but draw each mode on its own reviewed platform port.
platform_ports={
    'at-vienna:stop:69': {
        'at-vienna:route:U2': {'x':1553.937,'y':779.175},
        'at-vienna:route:18': {'x':1565.92,'y':771.93},
    },
}
segments=list(ref['rapidSegments']); audit=[]
for r in extension['routes']:
    seen=set(); records=[]
    for pattern in r['patterns']:
        for a,b in zip(pattern['stopIds'],pattern['stopIds'][1:]):
            key=tuple(sorted((a,b)))
            if key in seen: continue
            seen.add(key)
            reviewed=ref.get('routeConnections',{}).get(r['id'],{})
            ps=reviewed.get(a+'|'+b)
            if ps is None and b+'|'+a in reviewed: ps=list(reversed(reviewed[b+'|'+a]))
            if ps is not None: sources=['reviewed-platform-corridor']
            else: ps,sources=route(a,b)
            # Move only the tram endpoint. The track approaches and leaves the
            # platform on this lane while the U-Bahn keeps its own position.
            if r['id'] in platform_ports.get(a,{}):
                p=platform_ports[a][r['id']]; ps[0]=[p['x'],p['y']]
            if r['id'] in platform_ports.get(b,{}):
                p=platform_ports[b][r['id']]; ps[-1]=[p['x'],p['y']]
            assert len(ps)>=2, f'Coincident ports: {stops[a]["name"]} / {stops[b]["name"]}'
            segment={'id':f'full-{r["name"]}-{len(records)}','path':line(ps),'routeIds':[r['id']], 'stopIds':[a,b],
                     'width':3.5 if r['name']=='BB' else 3,'layer':25 if r['name']=='BB' else 10,
                     'color':'#278bc1' if r['name']=='BB' else tram_colors.get(r['name'],r['color']),'sourceEdges':sources}
            segments.append(segment)
            records.append({'from':stops[a]['name'],'to':stops[b]['name'],'sourceEdges':sources})
    audit.append({'line':r['name'],'stops':len(r['stopIds']),'connections':records})
combined={k:ref[k] for k in ('source','viewBox','stationShapes','backgroundAreas')}
positions={s:{'x':round(a['x'],3),'y':round(a['y'],3)} for s,a in anchors.items()}
# PDF stop glyphs often sit beside the printed lane. Our circular markers must
# sit on their actual routed port, rather than inherit that typographic offset.
for stop in extension['stops']:
    sid=stop['id']
    if sid in nodes:
        positions[sid]=dict(zip(('x','y'),(round(v,3) for v in points[nodes[sid]])))
positions.update(ref.get('stationPositions',{}))
combined.update(symbolScale=.3, positions=positions,segments=segments)
# Laurenzgasse has separate parallel BB and tram ports. The view selects the
# visible port or spans both, rather than leaving a circle between hidden lanes.
shared='at-vienna:tram-stop:laurenzgasse'
ports={}
for segment in segments:
    if shared not in segment.get('stopIds',[]): continue
    import re
    numbers=list(map(float,re.findall(r'-?\d+(?:\.\d+)?',segment['path'])))
    xy=numbers[:2] if segment['stopIds'][0]==shared else numbers[-2:]
    for rid in segment['routeIds']: ports[rid]={'x':xy[0],'y':xy[1]}
combined['stationLanePorts']={shared:ports}
# Infer separate tram platforms wherever the reviewed tram track meets a
# shared U/S station away from its rapid-transit marker. This covers cases
# such as Gumpendorfer Straße without hand-maintaining every interchange.
for sid in set().union(*(set(r['stopIds']) for r in extension['routes'])):
    rapid_routes=[r for r in base['routes'] if sid in r['stopIds']]
    tram_routes=[r for r in extension['routes'] if sid in r['stopIds']]
    if not rapid_routes or not tram_routes: continue
    rapid=positions[sid]
    lanes={r['id']:{'x':rapid['x'],'y':rapid['y']} for r in rapid_routes}
    separated=False
    for route_data in tram_routes:
        endpoints=[]
        for segment in segments:
            if route_data['id'] not in segment['routeIds'] or sid not in segment.get('stopIds',[]): continue
            values=list(map(float,re.findall(r'-?\d+(?:\.\d+)?',segment['path'])))
            if len(values)<4: continue
            endpoints.append(values[:2] if segment['stopIds'][0]==sid else values[-2:])
        if not endpoints: continue
        point={'x':sum(p[0] for p in endpoints)/len(endpoints),
               'y':sum(p[1] for p in endpoints)/len(endpoints)}
        if math.hypot(point['x']-rapid['x'],point['y']-rapid['y'])>5:
            lanes[route_data['id']]=point; separated=True
    if separated: combined['stationLanePorts'][sid]=lanes
combined['stationLanePorts'].update(platform_ports)

combined['routePaths']={r['id']:' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in base['routes']+extension['routes']}
extension['map']['combinedMap']=combined
extension['map']['positions']={s['id']:combined['positions'][s['id']] for s in extension['stops']}
extension['map']['segments']=[]
extension['map']['routePaths']={r['id']:combined['routePaths'][r['id']] for r in extension['routes']}
extension['map']['tramViewBox']=combined['viewBox']
extension_file.write_text(json.dumps(extension,ensure_ascii=False,indent=2)+'\n')
(ROOT/'docs/tram-route-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
print(f'{len(audit)} lines, {len(anchors)} stations, {len(segments)} track segments built from source corridors.')
