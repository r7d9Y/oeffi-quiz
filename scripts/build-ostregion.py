"""Build the regional quiz pack from the reviewed VOR anchors and ÖBB GTFS patterns.

Tracks and stations follow the VOR rail plan (vor_plan.py). Express services use
the corridors of stopping trains; trams are fitted between the rail stations.
"""
import collections,copy,heapq,json,math,pathlib,re,unicodedata
import vor_layout
import tram_layout_regional as tram_layout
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
# Ignore closures: drop stops that a line reaches only through diversions or
# single trains, unless no other line serves them.
irregular=load('scripts/reference/ostregion/irregular-stops.json')['routes']
regular_ids={ids[s] for raw in g['routes'] for p in raw['patterns'] for s in p if s in ids and s not in irregular.get(raw['route_id'],[])}
# Inside Vienna the plan fixes which stations belong to a line.
plan={r['name']:set(r['stopIds']) for r in b['routes']};plan['REX7']=plan['S7']
vienna_rail={s for r in b['routes'] if r['mode']=='rail' for s in r['stopIds']}
def scheduled(raw,name,gid):
 sid=ids[gid]
 if name in plan and sid in vienna_rail:return sid in plan[name]
 # The plan also shows a few stops that few trains reach (S2 to Laa, R40 to Franz-Josefs-Bahnhof).
 if byid[sid]['name'] in manual['planStops'].get(name,[]):return True
 return gid not in irregular.get(raw['route_id'],[]) or sid not in regular_ids
routes=copy.deepcopy(b['routes']+t['routes']);rbyid={r['id']:r for r in routes};regional=[]
for raw in g['routes']:
 patterns=[]
 line_name=raw['route_short_name'].replace('RX1','REX1')
 for pp in raw['patterns']:
  p=list(dict.fromkeys(ids[s] for s in pp if s in ids and scheduled(raw,line_name,s)))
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
# VOR prints stations outside its tariff area in grey and omits the Linz suburbs.
outside={s['id'] for s in stops if s['name'] in manual['outsideVor']}
assert len(outside)==len(manual['outsideVor'])
for r in routes:
 if r['id'] not in regional:continue
 r['stopIds']=[s for s in r['stopIds'] if s not in outside]
 for p in r['patterns']:p['stopIds']=[s for s in p['stopIds'] if s not in outside]
 r['patterns']=[p for i,p in enumerate(r['patterns']) if len(p['stopIds'])>1 and p not in r['patterns'][:i]]
routes=[r for r in routes if len(r['stopIds'])>1];rbyid={r['id']:r for r in routes}
regional=[rid for rid in regional if rid in rbyid]
# Stations the plan shows although the 2026 feed leaves them out (closures, other operators).
names_to_id={s['name']:s['id'] for r in routes if r['mode']!='tram' for x in r['stopIds'] for s in [byid[x]]}
for extra in manual['planAdditions']:
 rid='at-vienna:route:'+extra['route'];r=rbyid.get(rid)
 if r is None:
  r={'id':rid,'name':extra['route'],'mode':'rail','color':'#889ba7','regionIds':['at-surroundings'],'stopIds':[],'patterns':[]};routes.append(r);rbyid[rid]=r;regional.append(rid)
 seq=[]
 for name in extra['stops']:
  sid=names_to_id.get(name)
  if sid is None:
   sid='at-ostregion:stop:'+re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode().lower()).strip('-')
   stop={'id':sid,'name':name,'regionIds':['at-surroundings']};stops.append(stop);byid[sid]=stop;names_to_id[name]=sid
  seq.append(sid)
 r['patterns'].append({'stopIds':seq})
 if extra['route']=='S60':
  # Himberg lies between two regular stops: insert it into the existing patterns.
  r['patterns'].pop();a,new,z=seq
  for p in r['patterns']:
   for x,y in ((a,z),(z,a)):
    for k,(m,n) in enumerate(zip(p['stopIds'],p['stopIds'][1:])):
     if (m,n)==(x,y):p['stopIds'].insert(k+1,new);break
  k=r['stopIds'].index(a);l=r['stopIds'].index(z);r['stopIds'].insert(max(k,l),new)
 r['stopIds']=list(dict.fromkeys(r['stopIds']+seq))
bb=rbyid['at-vienna:route:BB'];bb['mode']='rail';bb['regionIds']=['at-vienna','at-surroundings']
rail=[r for r in routes if r['mode']!='tram']
for r in rail:r['color']=vor_layout.COLORS[vor_layout.kind(r['name'])]
# Draw the plan and trace every line along it.
places,lanes,graph,problems=vor_layout.build()
assert not problems,'\n'.join(problems)
# Along their own line onto the Donauinsel and the bank of the Neue Donau.
for n,d in (('Donauinsel',2.3),('Neue Donau',3)):x,y,*rest=places[n];places[n]=(x+d,y-d,*rest)
name_of={s['id']:s['name'] for s in stops};rail_ids={x for r in rail for x in r['stopIds']}
id_of={name_of[x]:x for x in rail_ids};assert len(id_of)==len(rail_ids)
missing=sorted(set(id_of)-set(places)),sorted(n for n in set(places)-set(id_of) if n[0]!='*')
assert not any(missing),missing
for r in rail:
 patterns=[p['stopIds'] for p in r.get('patterns',[])] or [r['stopIds']]
 for p in patterns:
  p=[name_of[x] for x in p]
  # Trains between Sopron and Vienna run via Ebenfurth, not around Lake Neusiedl.
  if p[0]=='Sopron pályaudvar' and p[1]=='Südtiroler Platz Hauptbahnhof':p.insert(1,'Ebenfurth')
  for a,z in zip(p,p[1:]):
   way=vor_layout.path(graph,r['name'],a,z);assert way,(r['name'],a,z)
   between={n for s in way for n in s['ends']}-{a,z}
   if between&set(p):print('Umweg',r['name'],a,z,sorted(between&set(p)))
   for s in way:s['routes'].add(r['id'])
fmt=lambda v:f'{v:.1f}'.rstrip('0').rstrip('.')
line=lambda ps:' '.join(('M' if i==0 else 'L')+fmt(x)+' '+fmt(y) for i,(x,y) in enumerate(ps))
positions={id_of[n]:{'x':round(p[0],1),'y':round(p[1],1)} for n,p in places.items() if n[0]!='*'}
def capsule(x,y,dx,dy,r):
 d=math.hypot(dx,dy);u=(dx/d,dy/d) if d else (1,0);nx,ny=-u[1]*r,u[0]*r;a=(x-dx,y-dy);e=(x+dx,y+dy);R=fmt(r)
 return {'interchange':True,'width':round(2*(abs(dx)+r),1),'height':round(2*(abs(dy)+r),1),'path':f'M{fmt(a[0]+nx)} {fmt(a[1]+ny)} L{fmt(e[0]+nx)} {fmt(e[1]+ny)} A{R} {R} 0 0 0 {fmt(e[0]-nx)} {fmt(e[1]-ny)} L{fmt(a[0]-nx)} {fmt(a[1]-ny)} A{R} {R} 0 0 0 {fmt(a[0]+nx)} {fmt(a[1]+ny)} Z'}
segments=[];shapes={}
for i,s in enumerate(lanes):
 cls=s['cls'];served=s['routes'] or {rid for t in lanes if t['ends']==s['ends'] for rid in t['routes']}
 assert served,(cls,s['ends'])
 segments.append({'id':f'plan-{i}','path':line(s['points']),'routeIds':sorted(served),'color':vor_layout.COLORS[cls],'width':vor_layout.WIDTHS[cls],'layer':22 if cls in ('PINK','S45') or cls[0]=='U' else 20,**({'stopIds':[id_of[n] for n in s['ends']]} if '*' not in s['ends'][0]+s['ends'][1] else {})})
for n,(x,y,(dx,dy),r) in places.items():
 if n[0]=='*' or not (dx or dy or r>6):continue
 shapes[id_of[n]]=capsule(x,y,dx,dy,r)
trams=[r for r in routes if r['mode']=='tram']
for r in trams:r['color']=tram_layout.COLOR
tram_positions,tram_segments,tram_symbols=tram_layout.build(t['map']['combinedMap'],positions,trams,byid,segments,places)
for sid,(dx,dy) in tram_symbols.items():shapes[sid]=capsule(tram_positions[sid]['x'],tram_positions[sid]['y'],dx,dy,tram_layout.STOP)
positions={**tram_positions,**positions};segments+=tram_segments
# The VOR plan has no trams, so its Donaukanal runs through their stops. This one
# keeps to the U4 and leaves every tram stop on the bank where it really is.
CANAL=[(1676.4,712),(1676.4,908.4),(1845,1077),(1909,1077),(1955,1123),(1955,1155),(2123,1323),(2288,1323)]
# Remove unused source feed records; every quiz stop is served and has a marker.
served={s for r in routes for s in r['stopIds']};stops=[s for s in stops if s['id'] in served]
positions={s['id']:positions[s['id']] for s in stops}
xs,ys=zip(*[(positions[x]['x'],positions[x]['y']) for x in rail_ids])
city={'source':manual['source'],'viewBox':[round(v,1) for v in (min(xs)-60,min(ys)-60,max(xs)-min(xs)+120,max(ys)-min(ys)+120)],'regional':True,'positions':positions,'stationShapes':shapes,'segments':segments,'backgroundAreas':load('scripts/reference/ostregion/plan-water.json'),'backgroundPaths':[{'id':'donaukanal','path':line(vor_layout.rounded(CANAL,26)),'width':13}]}
city['routePaths']={r['id']:' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in routes}
network={**b,'name':'Wien und Umland','description':'Wien, Niederösterreich und Burgenland','source':manual['source'],'stops':stops,'routes':routes,'map':city}
(ROOT/'src/data/networks/ostregion.json').write_text(json.dumps(network,ensure_ascii=False,separators=(',',':'))+'\n')
summary={'stops':len(stops),'routes':len(routes),'railRoutes':[{'name':r['name'],'id':r['id'],'stops':len(r['stopIds'])} for r in routes if r['mode']=='rail']}
(ROOT/'docs/ostregion-audit.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(f"Built Ostregion: {len(stops)} stops, {len(routes)} routes, {len(segments)} segments")
