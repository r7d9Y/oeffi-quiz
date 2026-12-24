"""List stops that a line serves only through diversions or single trains.

Usage: python3 scripts/import-regular-service.py GTFS_Fahrplan_2026.zip
The window precedes the closures announced on the VOR plan (from February 2026).
"""
import collections,csv,datetime,io,json,pathlib,sys,zipfile
ROOT=pathlib.Path(__file__).resolve().parents[1]/'scripts/reference/ostregion'
START,END=datetime.date(2025,12,15),datetime.date(2026,1,31)
MIN_SHARE=.1
archive=zipfile.ZipFile(sys.argv[1])
def rows(name):
 return csv.DictReader(io.TextIOWrapper(archive.open('GTFS_Fahrplan_2026/'+name+'.txt'),encoding='utf-8-sig'))
date=lambda s:datetime.datetime.strptime(s,'%Y%m%d').date()
candidates={r['route_id']:r for r in json.loads((ROOT/'gtfs-candidates.json').read_text())['routes']}
trips={t['trip_id']:t for t in rows('trips') if t['route_id'] in candidates}
days=collections.defaultdict(set)
weekdays=['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
for c in rows('calendar'):
 day,last=max(START,date(c['start_date'])),min(END,date(c['end_date']))
 while day<=last:
  if c[weekdays[day.weekday()]]=='1':days[c['service_id']].add(day)
  day+=datetime.timedelta(1)
for c in rows('calendar_dates'):
 day=date(c['date'])
 if START<=day<=END:(days[c['service_id']].add if c['exception_type']=='1' else days[c['service_id']].discard)(day)
stops={s['stop_id']:s['parent_station'] or s['stop_id'] for s in rows('stops')}
served=collections.defaultdict(set)
for s in rows('stop_times'):
 if s['trip_id'] in trips:served[s['trip_id']].add(stops[s['stop_id']])
total=collections.Counter();count=collections.defaultdict(collections.Counter)
for trip,ids in served.items():
 route=trips[trip]['route_id'];n=len(days[trips[trip]['service_id']]);total[route]+=n
 for sid in ids:count[route][sid]+=n
# Lines without any train in the window keep all their stops.
result={route:sorted(s for s in {x for p in raw['patterns'] for x in p} if count[route][s]<MIN_SHARE*total[route]) for route,raw in candidates.items() if total[route]}
result={k:v for k,v in result.items() if v}
(ROOT/'irregular-stops.json').write_text(json.dumps({'window':[str(START),str(END)],'minimumShare':MIN_SHARE,'routes':result},ensure_ascii=False,indent=1)+'\n')
print(sum(map(len,result.values())),'irregular stops on',len(result),'routes')
