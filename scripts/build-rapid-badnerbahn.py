"""Place the Badner Bahn inside Vienna on the rapid-transit map (vienna.json).

Course and stations follow the Schnellverbindungsplan of September 2026: straight
from Karlsplatz to Matzleinsdorfer Platz and Meidling, then every stop down to
Vösendorf-Siebenhirten. The tram and bus maps show all stops. Matzleinsdorfer
Platz and Meidling get longer capsules. Coordinates are map units.
"""
import json,math,pathlib
from vor_layout import cut,length,rounded
ROOT=pathlib.Path(__file__).resolve().parents[1];DATA=ROOT/'src/data'
vienna=json.loads((DATA/'networks/vienna.json').read_text());trams=json.loads((DATA/'extensions/vienna-trams.json').read_text())
route=next(r for r in trams['routes'] if r['name']=='BB')
ids={s['name']:s['id'] for s in vienna['stops']+trams['stops'] if s['id'] in route['stopIds']}
COLOR='#2f7fc1';WIDTH=7;R=14.173
# Capsules as left, top, right, bottom.
CAPSULES={'Matzleinsdorfer Platz':(1039,1699.8,1067.3,1784.9),'Bahnhof Meidling':(878,1699.8,907.3,1818.4)}
# Axis, stops, and the clearance of the first and last stop from the ends of the visible track.
SECTIONS=[
 ([(895.5,1818.4),(895.5,2141.8)],['Schedifkaplatz','Schöpfwerk','Gutheil-Schoder-Gasse','Inzersdorf Lokalbahn','Neu Erlaa','Schönbrunner Allee','Vösendorf-Siebenhirten'],(44,0)),
]
AXIS=[(1296.5,1527.5),(1110,1714),(895.5,1714),(895.5,2143.2)]
STOPS=['Karlsplatz','Matzleinsdorfer Platz','Bahnhof Meidling',*SECTIONS[-1][1]]
line=lambda ps:' '.join(('L' if i else 'M')+f'{x:.2f} {y:.2f}' for i,(x,y) in enumerate(ps))
positions={};shapes={}
for axis,names,ends in SECTIONS:
    track=rounded(axis,18);L=length(track);a,b=ends[0],L-ends[1]
    for k,n in enumerate(names):
        t=a+(b-a)*k/(len(names)-1);positions[ids[n]]=cut(track,max(0,t-.01),min(L,t+.01))[0]
    print(names[0],'–',names[-1],'Abstand',round((b-a)/(len(names)-1),1))
for n,(l,t,r,b) in CAPSULES.items():
    positions[ids[n]]=((l+r)/2,(t+b)/2)
    shapes[ids[n]]={'path':f'M{l+R:.2f} {t} L{r-R:.2f} {t} A{R} {R} 0 0 1 {r} {t+R:.2f} L{r} {b-R:.2f} A{R} {R} 0 0 1 {r-R:.2f} {b} L{l+R:.2f} {b} A{R} {R} 0 0 1 {l} {b-R:.2f} L{l} {t+R:.2f} A{R} {R} 0 0 1 {l+R:.2f} {t} Z','width':round(r-l,1),'height':round(b-t,1),'x':round((l+r)/2,1),'y':round((t+b)/2,1),'interchange':True}
x,y=AXIS[-1];common={'routeIds':[route['id']],'color':COLOR,'width':WIDTH}
segments=[{'id':'badnerbahn','path':line(rounded(AXIS,18)),**common},{'id':'badnerbahn-exit','path':line([(x,y+11.1),(x,y+75)]),**common,'dash':[2.779,11.116]}]
# With its own stops and line the rapid map does not need the large file of the trams.
own=[{k:s[k] for k in('id','name','regionIds')} for s in trams['stops'] if s['id'] in {ids[n] for n in STOPS}]
out={'routeId':route['id'],'route':{k:route[k] for k in('id','name','mode','color','regionIds')},'stops':own,'stopIds':[ids[n] for n in STOPS],'positions':{s:{'x':round(p[0],2),'y':round(p[1],2)} for s,p in positions.items()},'stationShapes':shapes,'segments':segments}
(DATA/'extensions/vienna-badnerbahn.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
