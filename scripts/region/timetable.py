# 1. All regional bus trips of the year from the VOR timetable, station positions from the railway timetable.
import os;ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))+'/'
GTFS=os.environ.get('VOR_GTFS',ROOT+'20261224-0109_gtfs_vor_2027.zip')
import csv,io,zipfile,collections,pickle,re,sys
z=zipfile.ZipFile(GTFS)
def rows(n): return csv.DictReader(io.TextIOWrapper(z.open(n+'.txt'),encoding='utf-8-sig'))
routes={r['route_id']:(r['route_short_name'],r['route_long_name'],r['agency_id'],r['route_type']) for r in rows('routes')}
skip=lambda r:r[2]=='04' or r[3]!='3' or r[0].startswith('AST') or re.search('Anrufsammel|SEV|Schienenersatz|Linie 93 ',r[1]+r[0])
trips={r['trip_id']:(r['route_id'],r['shape_id']) for r in rows('trips') if not skip(routes[r['route_id']])}
stops={r['stop_id']:(r['stop_name'],float(r['stop_lon']),float(r['stop_lat'])) for r in rows('stops')}
pat={}  # (route, stops) -> [count, shape]
def flush(t,c):
    if t in trips:
        c=sorted(x for x in c if not stops[x[1]][0].startswith('Graz '))  # B1 and B2 end far outside the region
        if len(c)<2: return
        k=(trips[t][0],tuple(s for _,s in c)); e=pat.setdefault(k,[0,trips[t][1]]); e[0]+=1
cur=None;c=[]
with z.open('stop_times.txt') as h:
    h.readline()
    for l in h:
        i=l.index(b'","'); t=l[1:i]
        if t!=cur:
            if cur is not None: flush(cur.decode(),c)
            cur=t;c=[];want=cur.decode() in trips
        if want:
            p=l.split(b'","'); c.append((int(p[4]),p[3].decode()))
flush(cur.decode(),c)
pickle.dump(dict(routes=routes,stops=stops,pat=pat),open(sys.argv[1]+'/all.pkl','wb'))
used={s for k in pat for s in k[1]}
names={stops[s][0] for s in used};w={n for n in names if n.startswith('Wien ')}
print(len({k[0] for k in pat}),'routes',len(pat),'patterns',len(used),'platforms',len(names),'names',len(w),'in Vienna',len({v[1] for v in pat.values()}),'shapes')
# --- stations of the railway timetable
r=zipfile.ZipFile(os.environ.get('RAIL_GTFS',ROOT+'20261224-0011_gtfs_evu_2027.zip'))
rail=csv.DictReader(io.TextIOWrapper(r.open('stops.txt'),encoding='utf-8-sig'))
pickle.dump(dict(stops={x['stop_id']:(x['stop_name'],float(x['stop_lat']),float(x['stop_lon'])) for x in rail}),open(sys.argv[1]+'/evu.pkl','wb'))
