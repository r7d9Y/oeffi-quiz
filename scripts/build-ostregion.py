"""Build the regional quiz pack from the reviewed VOR anchors and ÖBB GTFS patterns.

The Vienna drawing is retained verbatim. Express services use the same physical
corridors as stopping trains; skipped stops never become diagonal shortcuts.
"""
import collections,copy,heapq,json,math,pathlib,re,unicodedata
from ostregion_geometry import regional_geometry
ROOT=pathlib.Path(__file__).resolve().parents[1]
load=lambda name:json.loads((ROOT/name).read_text())
b=load('src/data/networks/vienna.json');t=load('src/data/extensions/vienna-trams.json')
g=load('scripts/reference/ostregion/gtfs-candidates.json');anchors=load('scripts/reference/ostregion/plan-stations.json')
manual=load('scripts/reference/ostregion/supplement.json')
def norm(s):
 s=unicodedata.normalize('NFKD',s).lower().replace('ß','ss');s=re.sub(r'^wien\s+','',s)
 s=re.sub(r'\b(bahnhof|hauptbahnhof|haltestelle|bahnhst|bhf|bf)\.?\b','',s)
 return re.sub(r'[^a-z0-9]','',s)
def line(ps):return ' '.join(('M' if i==0 else 'L')+f'{p[0]:.3f} {p[1]:.3f}' for i,p in enumerate(ps))
def point(p):return [p['x'],p['y']]
city=copy.deepcopy(t['map']['combinedMap']);positions=city['positions'];stops=copy.deepcopy(b['stops']+t['stops']);byid={s['id']:s for s in stops};nameids={norm(s['name']):s['id'] for s in b['stops']}
for name,old in {'Wien Hauptbahnhof':'Südtiroler Platz Hauptbahnhof','Wien Meidling':'Bahnhof Meidling','Wien Mitte-Landstraße':'Landstraße (Wien Mitte)','Purkersdorf Sanatorium':'Purkersdorf-Sanatorium','Wien St. Marx':'St. Marx (Vienna Biocenter)'}.items():
 nameids[norm(name)]=next(s['id'] for s in b['stops'] if s['name']==old)
# Keep identifiers stable across platform-level records in the source feed.
byname={};ids={};coords={};source_points={};original=set(byid)
exclude={'Selzthal Bahnhof','Hatzendorf Bahnhof'}
for gid,s in g['stops'].items():
 name=s['stop_name'];key=norm(name)
 if name=='Breitensee Bahnhof':key='breitenseenoe'
 if name in exclude or 'Tarifpunkt' in name or name.startswith('TP '):continue
 if name not in anchors and key not in nameids:continue
 sid=nameids.get(key) or byname.get(key) or 'at-ostregion:stop:'+re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower()).strip('-')
 byname[key]=sid;ids[gid]=sid;coords[sid]=[float(s['stop_lon']),float(s['stop_lat'])]
 if name in anchors:source_points[sid]=anchors[name]['point']
 if sid not in byid:
  stop={'id':sid,'name':('Breitensee NÖ' if name=='Breitensee Bahnhof' else re.sub(r' (Bahnhof|Bahnhst|Bhf\.|Bf\.)$','',name)),'regionIds':['at-surroundings'],'coordinates':{'lon':coords[sid][0],'lat':coords[sid][1]}}
  stops.append(stop);byid[sid]=stop
# Use the official outer geometry at a uniform scale. The existing city
# stations keep their coordinates and the adjoining sections connect to them.
def affine(p):return [p[0]*1.8-1900,p[1]*1.8-1190]
def warp(p):return [round(v,3) for v in affine(p)]
for sid,p in source_points.items():
 if sid not in original:positions[sid]=dict(zip(('x','y'),warp(p)))
# Missing labels in the poster (e.g. Pfaffstätten) do not drop real intermediate
# stops: retain them between two in-scope stops using the longest local pattern.
for route in sorted(g['routes'],key=lambda r:0 if r['route_short_name'].startswith('S') else 1):
 for pattern in sorted(route['patterns'],key=len,reverse=True):
  known=[i for i,gid in enumerate(pattern) if gid in ids]
  for left,right in zip(known,known[1:]):
   if right==left+1 or right-left>6:continue
   a,bid=ids[pattern[left]],ids[pattern[right]]
   for j in range(left+1,right):
    gid=pattern[j];s=g['stops'][gid];name=s['stop_name'];key=norm(name)
    if name in exclude or 'Tarifpunkt' in name or name.startswith('TP '):continue
    sid=byname.get(key) or 'at-ostregion:stop:'+re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower()).strip('-')
    ids[gid]=sid;byname[key]=sid
    if sid in byid:continue
    p,q=point(positions[a]),point(positions[bid]);ratio=(j-left)/(right-left)
    positions[sid]={'x':round(p[0]+ratio*(q[0]-p[0]),3),'y':round(p[1]+ratio*(q[1]-p[1]),3)}
    coords[sid]=[float(s['stop_lon']),float(s['stop_lat'])]
    stop={'id':sid,'name':('Breitensee NÖ' if name=='Breitensee Bahnhof' else re.sub(r' (Bahnhof|Bahnhst|Bhf\.|Bf\.)$','',name)),'regionIds':['at-surroundings']};stops.append(stop);byid[sid]=stop
routes=copy.deepcopy(b['routes']+t['routes']);rbyid={r['id']:r for r in routes};regional=[]
for raw in g['routes']:
 patterns=[]
 for pp in raw['patterns']:
  p=list(dict.fromkeys(ids[s] for s in pp if s in ids))
  if len(p)>=2 and p not in patterns:patterns.append(p)
 if not patterns:continue
 name=raw['route_short_name'].replace('RX1','REX1');rid='at-vienna:route:'+name
 if raw['route_id']=='1-S1-O-j26-1':rid='at-ostregion:route:S1-OOE'
 if raw['route_id']=='2-RX1-O-j26-1':rid='at-ostregion:route:REX1-OOE'
 if raw['route_id'].endswith('530-M-j26-1'):name='REX' if raw['route_id'].startswith('2-') else 'R';rid='at-ostregion:route:'+name+'-Jennersdorf'
 if rid not in rbyid:
  r={'id':rid,'name':name,'mode':'rail','color':'#00aeef' if name.startswith('S') else '#889ba7','regionIds':['at-surroundings'],'stopIds':[],'patterns':[]};routes.append(r);rbyid[rid]=r
 r=rbyid[rid];r.setdefault('patterns',[]);r['regionIds']=list(dict.fromkeys(r['regionIds']+['at-surroundings']))
 for p in patterns:
  if not any(x['stopIds']==p for x in r['patterns']):r['patterns'].append({'stopIds':p})
  r['stopIds']=list(dict.fromkeys(r['stopIds']+p))
 regional.append(rid)
# Non-ÖBB operators and the cross-border endpoints drawn by VOR.
for route in manual['routes']:
 rid=route['id'];r=rbyid.get(rid)
 if r is None:
  r={'id':rid,'name':route['name'],'mode':'rail','color':'#889ba7','regionIds':['at-surroundings'],'stopIds':[],'patterns':[]};routes.append(r);rbyid[rid]=r
 seq=[]
 for entry in route['stops']:
  name=entry['name'];key=norm(name);sid=nameids.get(key) or byname.get(key)
  if sid is None:
   sid='at-ostregion:stop:'+re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower()).strip('-');byname[key]=sid
   p=warp(entry['point']);positions[sid]=dict(zip(('x','y'),p));stop={'id':sid,'name':name,'regionIds':['at-surroundings']};stops.append(stop);byid[sid]=stop
  seq.append(sid)
 r.setdefault('patterns',[]).append({'stopIds':seq});r['stopIds']=list(dict.fromkeys(r['stopIds']+seq));regional.append(rid)
# Ordered train patterns form a physical corridor graph. Long express hops are
# expanded along already established local corridors when available.
graph=collections.defaultdict(dict);pairs={};pair_routes=collections.defaultdict(set)
def distance(a,b):
 if a in coords and b in coords:return max(.05,math.hypot((coords[a][0]-coords[b][0])*.67,coords[a][1]-coords[b][1])*111)
 return max(.05,math.dist(point(positions[a]),point(positions[b]))/30)
def shortest(a,b):
 queue=[(0,a)];dist={a:0};prev={}
 while queue:
  d,n=heapq.heappop(queue)
  if d!=dist[n]:continue
  if n==b:
   p=[b]
   while p[-1]!=a:p.append(prev[p[-1]])
   return d,list(reversed(p))
  for nxt,w in graph[n].items():
   if d+w<dist.get(nxt,math.inf):dist[nxt]=d+w;prev[nxt]=n;heapq.heappush(queue,(d+w,nxt))
 return math.inf,[]
for rid in dict.fromkeys(regional):
 for pattern in rbyid[rid].get('patterns',[]):
  for a,z in zip(pattern['stopIds'],pattern['stopIds'][1:]):
   if a==z:continue
   key=tuple(sorted((a,z)));pairs[key]=distance(a,z);pair_routes[key].add(rid)
for (a,z),d in sorted(pairs.items(),key=lambda x:x[1]):
 old,p=shortest(a,z)
 if old>d*1.65:graph[a][z]=d;graph[z][a]=d
edges=collections.defaultdict(set)
for (a,z),rr in pair_routes.items():
 _,p=shortest(a,z)
 for x,y in zip(p,p[1:]):edges[tuple(sorted((x,y)))].update(rr)
corridor_paths=regional_geometry(positions,edges,original,stops)
# Use the original drawing for all connections wholly inside its coverage.
segments=copy.deepcopy(city['segments'])
# Regional joins replace all solid tails of the city source drawing. Each
# replacement ends at the shared station so the outer graph is its only exit.
city_joins = {
 'full-rapid-312': ('Süßenbrunn', [1680.094,171.282]),
 'full-rapid-329': ('Gerasdorf', [2040.536,73.712]),
 'full-rapid-308': ('Purkersdorf-Sanatorium', [230.354,985.282]),
 'full-rapid-342': ('Liesing', [415.359,1556.607]),
 'full-rapid-247': ('Strebersdorf', [1433.616,301.246]),
 'full-rapid-332': ('Nußdorf', [1087.279,236.532]),
 'full-rapid-208': ('Kledering', [1345.935,1210.552]),
 'full-rapid-248': ('Blumental', [1270.454,1483.749]),
}
for segment in segments:
 if segment['id'] in city_joins:
  endpoint,start=city_joins[segment['id']]
  sid=next(s['id'] for s in stops if s['name']==endpoint)
  segment['path']=line([start,point(positions[sid])]);segment.pop('filled',None)
  segment['regionalJoinStopId']=sid
railids={r['id'] for r in routes if r['mode']=='rail'}
# Attach city portions to the already drawn railway shapes. No additional
# stroke is painted over the Vienna drawing.
for rid in dict.fromkeys(regional):
 r=rbyid[rid];pp=[point(positions[s]) for s in r['stopIds'] if s in original]
 if len(pp)<2:continue
 x0=min(p[0] for p in pp)-20;x1=max(p[0] for p in pp)+20
 y0=min(p[1] for p in pp)-20;y1=max(p[1] for p in pp)+20
 for segment in segments:
  if not any(x in {r['id'] for r in b['routes'] if r['mode']=='rail'} for x in segment['routeIds']):continue
  vv=list(map(float,re.findall(r'-?\d+(?:\.\d+)?',segment['path'])))
  if all(x0<=x<=x1 and y0<=y<=y1 for x,y in zip(vv[::2],vv[1::2])):
   segment['routeIds']=list(dict.fromkeys(segment['routeIds']+[rid]))
for (a,z),rr in edges.items():
 if a in original and z in original:continue
 ps=corridor_paths.get((a,z),[point(positions[a]),point(positions[z])])
 color='#00aeef' if any(rbyid[r]['name'].startswith('S') for r in rr) else '#889ba7'
 segments.append({'id':f'regional-{len(segments)}','path':line(ps),'stopIds':[a,z],'routeIds':sorted(rr),'color':color,'width':5,'layer':20})
# The complete local railway is part of the regional rail pool, independently
# of the optional city trams. Keep the reviewed Vienna parallel lanes intact.
bb=rbyid['at-vienna:route:BB'];bb['mode']='rail';bb['regionIds']=['at-vienna','at-surroundings']
# Reposition the suburban BB along its official corridor; interpolate stops
# omitted by the overview poster between the named VOR anchors.
pattern=max(bb['patterns'],key=lambda p:len(p['stopIds']))['stopIds']
keys=[]
for i,sid in enumerate(pattern):
 if 'at-vienna' in byid[sid]['regionIds']:keys.append((i,point(positions[sid])))
 elif sid in manual['badnerAnchors']:keys.append((i,warp(manual['badnerAnchors'][sid])))
for i,p in keys:
 sid=pattern[i]
 if 'at-vienna' not in byid[sid]['regionIds']:positions[sid]=dict(zip(('x','y'),p))
for (i,p),(j,q) in zip(keys,keys[1:]):
 for k in range(i+1,j+1):
  sid=pattern[k]
  if 'at-vienna' in byid[sid]['regionIds']:continue
  ratio=(k-i)/(j-i);positions[sid]={'x':round(p[0]+ratio*(q[0]-p[0]),3),'y':round(p[1]+ratio*(q[1]-p[1]),3)}
for s in segments:
 if bb['id'] in s['routeIds'] and s.get('stopIds') and any('at-surroundings' in byid[x]['regionIds'] for x in s['stopIds']):s['path']=line([point(positions[x]) for x in s['stopIds']])
# Remove unused source feed records; every quiz stop is served and has a marker.
served={s for r in routes for s in r['stopIds']};stops=[s for s in stops if s['id'] in served]
points=[point(positions[s['id']]) for s in stops];xs,ys=zip(*points);city.update(positions=positions,segments=segments,viewBox=[min(xs)-100,min(ys)-100,max(xs)-min(xs)+200,max(ys)-min(ys)+200],regional=True)
city['routePaths']={r['id']:' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in routes}
network={**b,'name':'Wien und Umland','description':'Wien, Niederösterreich und Burgenland','source':manual['source'],'stops':stops,'routes':routes,'map':city}
(ROOT/'src/data/networks/ostregion.json').write_text(json.dumps(network,ensure_ascii=False,separators=(',',':'))+'\n')
summary={'stops':len(stops),'routes':len(routes),'railRoutes':[{'name':r['name'],'id':r['id'],'stops':len(r['stopIds'])} for r in routes if r['mode']=='rail']}
(ROOT/'docs/ostregion-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(f"Built Ostregion: {len(stops)} stops, {len(routes)} routes, {len(segments)} segments")
