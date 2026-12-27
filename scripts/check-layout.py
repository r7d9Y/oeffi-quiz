"""Check the rendered combined layout: land, symbol clearance, tram corridors."""
import json,pathlib,math
from layout_clearance import contours,inside,segment_distance
root=pathlib.Path(__file__).resolve().parents[1]
b=json.loads((root/'src/data/networks/vienna.json').read_text());e=json.loads((root/'src/data/extensions/vienna-trams.json').read_text());m=e['map']['combinedMap']
stops={s['id']:s for s in b['stops']+e['stops']};positions=m['positions'];errors=[]
water=[poly for area in m['backgroundAreas'] for poly in contours(area['path'])]
lake=[poly for area in m['backgroundAreas'] if area['id'] in ['full-water-13','full-water-15','full-water-16'] for poly in contours(area['path'])]
for sid,p in positions.items():
    if any(inside([p['x'],p['y']],poly) for poly in water):errors.append(f'Station in water: {stops[sid]["name"]}')
points=list(positions.items())
for i,(a,p) in enumerate(points):
    for c,q in points[:i]:
        if math.dist(list(p.values()),list(q.values()))<8:errors.append(f'Overlapping station centres: {stops[a]["name"]} / {stops[c]["name"]}')
shapes={s['id']:contours(m['stationShapes'][s['id']]['path'])[0] for s in b['stops'] if m['stationShapes'].get(s['id'],{}).get('interchange')}
# Markers must touch a line that actually serves the station. Checking only
# water and pairwise spacing misses floating PDF labels and wrong glyphs.
route_ids={sid:{r['id'] for r in b['routes']+e['routes'] if sid in r['stopIds']} for sid in stops}
tracks=[(s,contours(s['path'])) for s in m['segments']]
for sid,p in positions.items():
    point=[p['x'],p['y']];radius=4.5 if sid in m['stationShapes'] else 3.7
    contact=False
    for track,polys in tracks:
        if not route_ids[sid].intersection(track['routeIds']):continue
        for poly in polys:
            if track.get('filled') and inside(point,poly):contact=True;break
            distance=min(segment_distance(point,a,b) for a,b in zip(poly,poly[1:]))
            if distance<=radius+(0 if track.get('filled') else track['width']/2):contact=True;break
        if contact:break
    if not contact:errors.append(f'Station detached from its lines: {stops[sid]["name"]}')
for s in e['stops']:
    p=list(positions[s['id']].values())
    for rid,poly in shapes.items():
        rp=positions[rid];sh=m['stationShapes'][rid]
        if abs(p[0]-rp['x'])>sh['width']/2+5 or abs(p[1]-rp['y'])>sh['height']/2+5:continue
        d=min(segment_distance(p,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))
        if inside(p,poly) or d<4.3:errors.append(f'Tram marker overlaps rapid capsule: {s["name"]} / {stops[rid]["name"]}')
for segment in m['segments']:
    if not segment.get('stopIds'):continue
    for poly in contours(segment['path']):
        for a,b in zip(poly,poly[1:]):
            for t in range(21):
                p=[a[k]+(b[k]-a[k])*t/20 for k in (0,1)]
                if any(inside(p,area) for area in lake):errors.append(f'Tram crosses Alte Donau: {segment["id"]}');break
# Regression: 30/31 must share one straight Brünner-Straße corridor, without
# the original PDF lane switches at intermediate stops.
route30=next(r for r in e['routes'] if r['name']=='30')
straight=route30['stopIds'][route30['stopIds'].index('at-vienna:stop:2025-26'):]
line30=[s for s in m['segments'] if route30['id'] in s['routeIds'] and set(s['stopIds'])<=set(straight)]
vertices=[p for s in line30 for poly in contours(s['path']) for p in poly]
a,c=max(((p,q) for p in vertices for q in vertices),key=lambda pair:math.dist(*pair))
if max(segment_distance(p,a,c) for p in vertices)>.02:errors.append('Line 30 has artificial bends north of Brünner Straße')
# A station-contact check alone cannot detect a missing piece between stops.
# The S7 diagonal was a stroked line in the PDF, unlike most filled rail paths.
def rail_covers(point,route):
    for track,polys in tracks:
        if route not in track['routeIds']:continue
        for poly in polys:
            if track.get('filled') and inside(point,poly):return True
            margin=.75+(0 if track.get('filled') else track['width']/2)
            if min(segment_distance(point,a,b) for a,b in zip(poly,poly[1:]))<=margin:return True
    return False

def check_rail_corridor(route,waypoints,label):
    for a,b in zip(waypoints,waypoints[1:]):
        for step in range(51):
            point=[a[k]+(b[k]-a[k])*step/50 for k in (0,1)]
            if not rail_covers(point,route):
                errors.append('Gap in '+label);return
check_rail_corridor('at-vienna:route:S7',[
    list(positions[s].values()) for s in ['at-vienna:stop:101','at-vienna:stop:2025-16']
], 'S7 Rennweg–St. Marx')
check_rail_corridor('at-vienna:route:S80',[
    [265.257,985.295],[404.668,985.295],[415.655,996.282],
    [415.654,1252.394],[422.460,1259.199],[793.238,1259.199]
], 'S80 Hütteldorf–Speising–Meidling')
# The old extra diagonal formed a false triangle alongside the source corridor.
if rail_covers([350,1165],'at-vienna:route:S80'):
    errors.append('Spurious S80 diagonal west of Speising')
# Every map a player can open: no station in the water, and no tram drawn past a
# stop it serves (the 25 once skipped Hardeggasse, leaving it on a dead end).
o=json.loads((root/'src/data/networks/ostregion.json').read_text());bus=json.loads((root/'src/data/extensions/vienna-buses.json').read_text())
def wet(point,n):
    for a,polys in n['areas']:
        # Same fill rules as the browser: islands are contours in the other direction.
        hit=[1 if a.get('fillRule')=='evenodd' or sum(x*v-u*y for (x,y),(u,v) in zip(q,q[1:]+q[:1]))>0 else -1 for q in polys if inside(point,q)]
        if (len(hit)%2 if a.get('fillRule')=='evenodd' else sum(hit)):return True
    return any(segment_distance(point,p,q)<w/2+1.5 for w,ps in n['strokes'] for p,q in zip(ps,ps[1:]))
def rivers(n):return {'areas':[(a,contours(a['path'])) for a in n['backgroundAreas']],'strokes':[(w['width'],ps) for w in n.get('backgroundPaths',[]) for ps in contours(w['path'])]}
for label,rivers_,places,named in (('Wien und Umland',rivers(o['map']),o['map']['positions'],o['stops']),('Wien mit Bussen',rivers(m),{**positions,**bus['map']['positions']},[*stops.values(),*bus['stops']])):
    called={s['id']:s['name'] for s in named}
    errors+=[f'{label}: station in water: {called[s]}' for s,p in places.items() if wet([p['x'],p['y']],rivers_)]
for label,n,routes in (('Wien',m,json.loads((root/'src/data/extensions/vienna-trams.json').read_text())['routes']),('Wien und Umland',o['map'],[r for r in o['routes'] if r['mode']=='tram'])):
    called={**{s['id']:s['name'] for s in o['stops']},**{k:s['name'] for k,s in stops.items()}}
    for r in routes:
        linked={}
        for s in n['segments']:
            if r['id'] in s['routeIds'] and s.get('stopIds'):
                for x,y in (s['stopIds'],s['stopIds'][::-1]):linked.setdefault(x,set()).add(y)
        ends={x for p in [r]+r.get('patterns',[]) for x in (p['stopIds'][0],p['stopIds'][-1])}
        errors+=[f'{label}: {r["name"]} ends at {called[x]}' for x,ys in linked.items() if len(ys)==1 and x not in ends and (r['name'],called[x])!=('9','Schöffelgasse')]  # loop at the terminus
assert not errors, '\n'.join(errors)
print(f'{len(positions)} stations on land and touching their lines; no coincident symbols or tram/rapid capsule overlaps; no tram crossing of Alte Donau; line 30 straight. {len(o["map"]["positions"])} regional and {len(bus["map"]["positions"])} bus-map stations on land; no tram dead ends.')
