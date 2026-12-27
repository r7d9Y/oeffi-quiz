"""Place the Badner Bahn inside Vienna on the rapid-transit map (vienna.json).

The printed reference plan leaves it out. It runs on free ground between the
existing tracks: Karlsplatz, Matzleinsdorfer Platz and Meidling get longer or
wider capsules, and Matzleinsdorfer Platz moves east along its horizontal tracks
to make room for the five stops before Meidling. Coordinates are map units.
"""
import json,math,pathlib
from vor_layout import cut,length,rounded
ROOT=pathlib.Path(__file__).resolve().parents[1];DATA=ROOT/'src/data'
vienna=json.loads((DATA/'networks/vienna.json').read_text());trams=json.loads((DATA/'extensions/vienna-trams.json').read_text())
route=next(r for r in trams['routes'] if r['name']=='BB')
ids={s['name']:s['id'] for s in vienna['stops']+trams['stops'] if s['id'] in route['stopIds']}
COLOR='#2f7fc1';WIDTH=7;R=14.173
# Capsules as left, top, right, bottom.
CAPSULES={'Karlsplatz':(1237.8,1492.6,1310.6,1546.5),'Matzleinsdorfer Platz':(1085.8,1699.8,1114.2,1784.9),'Bahnhof Meidling':(878,1699.8,907.3,1818.4)}
# Axis, stops, and the clearance of the first and last stop from the ends of the visible track.
SECTIONS=[
 ([(1252,1446),(1252,1519.5)],['Oper/Karlsplatz'],None),
 ([(1252,1546.5),(1252,1636),(1174,1714),(1114.2,1714)],['Resselgasse','Paulanergasse','Mayerhofgasse','Johann-Strauß-Gasse','Laurenzgasse','Kliebergasse'],(27,25)),
 ([(1085.8,1714),(1080,1714),(1035,1669),(972,1669),(927,1714),(907.3,1714)],['Eichenstraße','Marx-Meidlinger-Straße','Flurschützstraße','Aßmayergasse','Dörfelstraße'],(26,26)),
 ([(895.5,1818.4),(895.5,2141.8)],['Schedifkaplatz','Schöpfwerk','Gutheil-Schoder-Gasse','Inzersdorf Lokalbahn','Neu Erlaa','Schönbrunner Allee'],(44,0)),
]
AXIS=[(1252,1446),(1252,1636),(1174,1714),(1080,1714),(1035,1669),(972,1669),(927,1714),(895.5,1714),(895.5,2143.2)]
line=lambda ps:' '.join(('L' if i else 'M')+f'{x:.2f} {y:.2f}' for i,(x,y) in enumerate(ps))
positions={};shapes={}
for axis,names,ends in SECTIONS:
    if ends is None:positions[ids[names[0]]]=axis[0];continue
    track=rounded(axis,18);L=length(track);a,b=ends[0],L-ends[1]
    for k,n in enumerate(names):
        t=a+(b-a)*k/(len(names)-1);positions[ids[n]]=cut(track,max(0,t-.01),min(L,t+.01))[0]
    print(names[0],'–',names[-1],'Abstand',round((b-a)/(len(names)-1),1))
for n,(l,t,r,b) in CAPSULES.items():
    positions[ids[n]]=((l+r)/2,(t+b)/2)
    shapes[ids[n]]={'path':f'M{l+R:.2f} {t} L{r-R:.2f} {t} A{R} {R} 0 0 1 {r} {t+R:.2f} L{r} {b-R:.2f} A{R} {R} 0 0 1 {r-R:.2f} {b} L{l+R:.2f} {b} A{R} {R} 0 0 1 {l} {b-R:.2f} L{l} {t+R:.2f} A{R} {R} 0 0 1 {l+R:.2f} {t} Z','width':round(r-l,1),'height':round(b-t,1),'x':round((l+r)/2,1),'y':round((t+b)/2,1),'interchange':True}
x,y=AXIS[-1];common={'routeIds':[route['id']],'color':COLOR,'width':WIDTH}
segments=[{'id':'badnerbahn','path':line(rounded(AXIS,18)),**common},{'id':'badnerbahn-exit','path':line([(x,y+11.1),(x,y+75)]),**common,'dash':[2.779,11.116]}]
out={'routeId':route['id'],'positions':{s:{'x':round(p[0],2),'y':round(p[1],2)} for s,p in positions.items()},'stationShapes':shapes,'segments':segments}
(DATA/'extensions/vienna-badnerbahn.json').write_text(json.dumps(out,ensure_ascii=False,indent=1)+'\n')
