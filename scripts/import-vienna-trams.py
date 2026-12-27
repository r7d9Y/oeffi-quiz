"""Import tram/Badner Bahn snapshot from official Wiener Linien GTFS.
Usage: python import-vienna-trams.py gtfs.zip [YYYYMMDD]
Requires numpy. Keeps the rapid-transit diagram and its stable station IDs.
Uses the most frequent stopping pattern in each direction on the chosen day,
excluding rare depot runs and short turns. All inputs remain local/offline.
"""
import collections, csv, datetime, hashlib, io, json, pathlib, re, sys, zipfile
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[1]
source = pathlib.Path(sys.argv[1]); date = sys.argv[2] if len(sys.argv)>2 else '20251215'
z = zipfile.ZipFile(source)
def rows(name):
    return csv.DictReader(io.TextIOWrapper(z.open(name+'.txt'), encoding='utf-8-sig'))
weekday = ['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][datetime.datetime.strptime(date,'%Y%m%d').weekday()]
active = {r['service_id'] for r in rows('calendar') if r['start_date']<=date<=r['end_date'] and r[weekday]=='1'}
for r in rows('calendar_dates'):
    if r['date']==date:
        if r['exception_type']=='1': active.add(r['service_id'])
        else: active.discard(r['service_id'])
routes = {r['route_id']:r for r in rows('routes') if r['route_type']=='0' and r['agency_id'] in ['03','04']}
trips = {r['trip_id']:r for r in rows('trips') if r['route_id'] in routes and r['service_id'] in active}
stops = {r['stop_id']:r for r in rows('stops')}
sequences = collections.defaultdict(list)
for r in rows('stop_times'):
    if r['trip_id'] in trips: sequences[r['trip_id']].append((int(r['stop_sequence']),r['stop_id']))
patterns = collections.defaultdict(collections.Counter)
for tid, seq in sequences.items():
    t=trips[tid]
    patterns[(routes[t['route_id']]['route_short_name'],t['direction_id'])][tuple(s for _,s in sorted(seq))]+=1
chosen=[]
for (name,direction), p in sorted(patterns.items()):
    seq=max(p,key=lambda s:(p[s],len(s)))
    chosen.append({'line':name,'direction':direction,'stopIds':list(seq),'trips':p[seq]})
    print(name,direction,len(seq),stops[seq[0]]['stop_name'],'→',stops[seq[-1]]['stop_name'],flush=True)
assert len({p['line'] for p in chosen})==30, 'Review changed line inventory'
base=json.loads((ROOT/'src/data/networks/vienna.json').read_text())
def norm(name):
    return re.sub(r'[^a-z0-9äöüß]','',name.lower())
aliases={
 'St. Marx (Vienna Biocenter)':'St. Marx', 'Landstraße (Wien Mitte)':'Mitte-Landstraße',
 'Südtiroler Platz Hauptbahnhof':'Hauptbahnhof', 'Kledering':'Kledering Bahnhof',
 'Gerasdorf':'Gerasdorf Bahnhof', 'Schwechat':'Schwechat Bahnhof',
}
groups=collections.defaultdict(list)
for s in stops.values(): groups[norm(s['stop_name'])].append(s)
# Geographic points use km-equivalent axes before fitting to the schematic.
def geo(group):
    return np.mean([[(float(s['stop_lon'])-16.37)*74.3,(48.21-float(s['stop_lat']))*111.2] for s in group],axis=0)
anchors=[]; target=[]; shared={}
for s in base['stops']:
    key=norm(aliases.get(s['name'],s['name']))
    if key in groups:
        anchors.append(geo(groups[key])); target.append(list(base['map']['positions'][s['id']].values()))
        shared[key]=s['id']
# A thin-plate interpolant fits shared stations exactly, with an affine trend.
# It is a schematic transform, not a geographic navigation map.
a=np.array(anchors); b=np.array(target); count=len(a)
def kernel(d2): return d2*np.log(np.maximum(d2,1e-20))/2
k=kernel(((a[:,None,:]-a[None,:,:])**2).sum(axis=2))
p=np.column_stack([np.ones(count),a])
coef=np.linalg.solve(np.block([[k,p],[p.T,np.zeros((3,3))]]),np.vstack([b,np.zeros((3,2))]))
def project(g):
    return np.r_[kernel(((a-g)**2).sum(axis=1)),1,g]@coef
# Merge platforms by physical stop name. WLB's Oper shares the tram Oper stop.
def key_for(s):
    name=s['stop_name']
    if name=='Oper':name='Oper/Karlsplatz'
    if name=='Vorgartenstraße U':name='Vorgartenstraße'
    return norm(name)
served=collections.defaultdict(list)
for pat in chosen:
    for sid in pat['stopIds']:
        s=stops[sid]; key=key_for(s)
        if sid not in [v['stop_id'] for v in served[key]]: served[key].append(s)
new_stops=[]; positions={}; keys={}; raw={}
for key,group in served.items():
    sid=shared.get(key) or 'at-vienna:tram-stop:'+key
    keys[key]=sid; g=geo(group); xy=project(g)
    positions[sid]={'x':round(float(xy[0]),3),'y':round(float(xy[1]),3)}
    if key in shared: positions[sid]=base['map']['positions'][sid]
    else:
        name=group[0]['stop_name']
        if name=='Oper': name='Oper/Karlsplatz'
        if name=='Leesdorf': name='Baden Leesdorf'
        new_stops.append({'id':sid,'name':name,'regionIds':['at-surroundings' if float(group[0]['stop_lat'])<48.127 else 'at-vienna'], 'coordinates':{'lat':round(48.21-float(g[1])/111.2,7),'lon':round(16.37+float(g[0])/74.3,7)}})
    raw[sid]=[s['stop_id'] for s in group]
# The southern rural continuation gets regular schematic spacing. The first
# border station remains Vösendorf-Siebenhirten; Rodaun is still Vienna.
by_name={s['name']:s for s in new_stops}
wlb=next(p for p in chosen if p['line']=='BB' and p['direction']=='0')
wlbids=list(dict.fromkeys(keys[key_for(stops[s])] for s in wlb['stopIds']))
wlbnames=[stops[s]['stop_name'] for s in wlb['stopIds']]
border=wlbnames.index('Vösendorf-Siebenhirten')
# Continue south from Schönbrunner Allee, with enough spacing for clicking.
start=positions[wlbids[border-1]]
for j,sid in enumerate(wlbids[border:]):
    positions[sid]={'x':round(start['x']+min(j+1,5)*65,3),'y':round(start['y']+(j+1)*75,3)}
    # The Vienna plans still show the first stop beyond the city boundary.
    next(s for s in new_stops if s['id']==sid)['regionIds']=['at-vienna']*(sid==wlbids[border])+['at-surroundings']
for s in new_stops:
    if s['id'] not in wlbids[border:]:s['regionIds']=['at-vienna']
line_routes=[]; segments={}; paths={}; route_patterns={}
allstops={s['id']:s for s in base['stops']+new_stops}
for line in sorted({p['line'] for p in chosen}):
    rid='at-vienna:route:'+line; pats=[]
    for pat in chosen:
        if pat['line']!=line:continue
        seq=list(dict.fromkeys(keys[key_for(stops[s])] for s in pat['stopIds']))
        pats.append({'direction':pat['direction'],'stopIds':seq})
        for s1,s2 in zip(seq,seq[1:]):
            pair=tuple(sorted([s1,s2])); p1,p2=[positions[s] for s in pair]
            # Do not overpaint shared tracks once for every tram line.
            segkey=pair+('BB' if line=='BB' else 'tram',)
            if segkey not in segments:
                segments[segkey]={'id':'tram-'+str(len(segments)), 'path':f"M{p1['x']} {p1['y']} L{p2['x']} {p2['y']}", 'routeIds':[], 'color':'#224e83' if line=='BB' else '#c00808','width':7 if line=='BB' else 5}
            segments[segkey]['routeIds'].append(rid)
    ids=list(dict.fromkeys(s for p in pats for s in p['stopIds']))
    line_routes.append({'id':rid,'name':line,'mode':'tram','color':'#224e83' if line=='BB' else '#c00808','regionIds':sorted({r for s in ids for r in allstops[s]['regionIds']}),'stopIds':ids,'patterns':pats})
    paths[rid]=' '.join(s['path'] for s in segments.values() if rid in s['routeIds'])
for s in segments.values():s['routeIds']=list(dict.fromkeys(s['routeIds']))
allpos=list(base['map']['positions'].values())+list(positions.values())
left=min(90,min(p['x'] for p in allpos)-60);top=min(310,min(p['y'] for p in allpos)-60)
right=max(2590,max(p['x'] for p in allpos)+60);bottom=max(2245,max(p['y'] for p in allpos)+60)
pack={'source':{'title':'Wiener Linien / Wiener Lokalbahnen – GTFS, Betriebstag 15.12.2025','url':'https://www.wienerlinien.at/ogd_realtime/doku/ogd/gtfs/gtfs.zip','sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'serviceDate':date,'attribution':'Datenquelle: Stadt Wien – Wiener Linien; Wiener Lokalbahnen. CC BY.','note':'Häufigstes reguläres Haltemuster je Richtung am ausgewählten Betriebstag; schematisch interpolierte Lage der zusätzlichen Haltestellen.'},'stops':new_stops,'routes':line_routes,'map':{'positions':positions,'segments':list(segments.values()),'routePaths':paths,'tramViewBox':[round(left,3),round(top,3),round(right-left,3),round(bottom-top,3)]}}
# Geometry is separately curated against the full network plan. Do not squeeze
# tram corridors into the rapid-transit-only schematic.
patch=json.loads((ROOT/'scripts/reference/vienna-line18-2026.json').read_text())
pack['routes']=[patch['route'] if r['name']=='18' else r for r in pack['routes']]
known={s['id'] for s in pack['stops']}
pack['stops'].extend(s for s in patch['stops'] if s['id'] not in known)
pack['source']['line18Update']=patch['source']
pack['source']['note']='Most frequent 2025 patterns, with the explicitly requested line 18 extension from 5 September 2026. Optional combined layout follows the official full-network plan.'
out=ROOT/'src/data/extensions/vienna-trams.json';out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(pack,ensure_ascii=False,indent=2)+'\n')
import subprocess
subprocess.run([sys.executable,str(ROOT/'scripts/build-combined-map.py')],check=True)
print(f'{len(pack["stops"])} added stops; {len(line_routes)} lines; combined map rebuilt')
