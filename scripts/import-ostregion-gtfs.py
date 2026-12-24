import csv,io,zipfile,json,re,collections,datetime
import pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
z=zipfile.ZipFile(sys.argv[1] if len(sys.argv)>1 else '/tmp/oebb-2026.zip');rows=lambda n:csv.DictReader(io.TextIOWrapper(z.open('GTFS_Fahrplan_2026/'+n+'.txt'),encoding='utf-8-sig'))
routes={r['route_id']:r for r in rows('routes') if re.match(r'^(S\d|RE?X?\d|CJX)',r['route_short_name']) and (re.search(r'-(W|N|A)-',r['route_id']) or r['route_id'] in ['2-RW4-j26-1','3-RW1-j26-1','3-R53-O-j26-1','3-R57-O-j26-1','3-R58-j26-1','4-CJ5-X-j26-1','1-S1-O-j26-1','2-RX1-O-j26-1'])}
stops={s['stop_id']:s for s in rows('stops')}; trips={t['trip_id']:t for t in rows('trips') if t['route_id'] in routes};patterns=collections.defaultdict(list)
for s in rows('stop_times'):
 if s['trip_id'] in trips:
  stop=stops[s['stop_id']];id=stop['parent_station'] or stop['stop_id'];patterns[s['trip_id']].append((int(s['stop_sequence']),id))
result=[];used=set()
for rid,r in routes.items():
 pp={tuple(x[1] for x in sorted(p)) for tid,p in patterns.items() if trips[tid]['route_id']==rid};used.update(s for p in pp for s in p); result.append(dict(r,patterns=sorted(pp)))
json.dump({'routes':result,'stops':{s:stops[s] for s in used}},open(ROOT/'scripts/reference/ostregion/gtfs-candidates.json','w'),ensure_ascii=False,indent=2)
print(len(used),'stops',len(result),'routes');print([(r['route_short_name'],len(set(s for p in r['patterns'] for s in p))) for r in result])
