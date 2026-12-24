"""Reproduce the curated 2025 diagram import. Requires pdfplumber.
Usage: python import-vienna-2025.py /path/to/plan-zum-download-en-data.pdf
The indexed objects are verified against the official December 2024 PDF hosted by WienTourismus.
No logos, legend, typography, or service icons are imported.
"""
import json, sys, pathlib, hashlib
import pdfplumber
ROOT = pathlib.Path(__file__).resolve().parents[1]
source = pathlib.Path(sys.argv[1])
EXPECTED_SHA256 = '261af82f2935907c4dca96781d660baba77f204d0306cbc1806c6b8e972650e1'
assert hashlib.sha256(source.read_bytes()).hexdigest() == EXPECTED_SHA256, 'Unexpected PDF version: verify object mapping before importing'
with pdfplumber.open(source) as pdf:
    page = pdf.pages[0]
    curves, lines = page.curves, page.lines
    assert round(page.width, 2) == 2664.57 and round(page.height, 2) == 2395.28
shapes = [c for c in curves if c['fill'] and list(c['non_stroking_color']) == [0,0,0,0] and c['top']>325 and c['width']>=10 and c['height']>=10 and c['width']<160 and c['height']<160 and sum(p[0]=='c' for p in c['path'])>=4]
# First 145 marker shapes are stops; subsequent shapes belong to service icons/legend.
names = '''Liesing|Weidlingau|Hadersdorf|Wolf in der Au|Purkersdorf-Sanatorium|Speising|Hetzendorf|Atzgersdorf|Blumental|Grillgasse|Kledering|Mannswörth|Schwechat|Kaiserebersdorf|Zentralfriedhof|Geiselbergstraße|St. Marx (Vienna Biocenter)|Haidestraße|Praterkai|Erzherzog-Karl-Straße|Hirschstetten|Süßenbrunn|Gerasdorf|Siemensstraße|Nußdorf|Franz-Josefs-Bahnhof|Brünner Straße|Jedlersdorf|Strebersdorf|Gutheil-Schoder-Gasse|Inzersdorf Lokalbahn|Neu Erlaa|Schönbrunner Allee|Vösendorf-Siebenhirten|Schöpfwerk|Schedifkaplatz|Hernals|Oberdöbling|Krottenbachstraße|Gersthof|Vorgartenstraße|Donauinsel|Kaisermühlen-VIC|Alte Donau|Kagran|Kagraner Platz|Rennbahnweg|Aderklaaer Straße|Großfeldsiedlung|Messe Prater|Krieau|Stadion|Donaumarina|Donaustadtbrücke|Hardeggasse|Donauspital|Aspernstraße|Hausfeldstraße|Seestadt|Nestroyplatz|Taborstraße|Stubentor|Rochusgasse|Kardinal-Nagl-Platz|Schlachthausgasse|Erdberg|Gasometer|Zippererstraße|Enkplatz|Stadtpark|Herrengasse|Neubaugasse|Zieglergasse|Museumsquartier|Neue Donau|Dresdner Straße|Jägerstraße|Friedensbrücke|Roßauer Lände|Nußdorfer Straße|Währinger Straße Volksoper|Michelbeuern-AKH|Alser Straße|Josefstädter Straße|Thaliastraße|Burggasse Stadthalle|Schweglerstraße|Johnstraße|Hütteldorfer Straße|Kendlerstraße|Kettenbrückengasse|Pilgramgasse|Margaretengürtel|Meidling Hauptstraße|Schönbrunn|Hietzing|Braunschweiggasse|Unter St. Veit|Ober St. Veit|Siebenhirten|Perfektastraße|Erlaaer Straße|Alterlaa|Am Schöpfwerk|Tscherttegasse|Niederhofstraße|Taubstummengasse|Keplerplatz|Reumannplatz|Troststraße|Altes Landgut|Alaudagasse|Neulaa|Oberlaa|Gumpendorfer Straße|Schottentor|Rathaus|Breitensee|Traisengasse|Quartier Belvedere|Ottakring|Heiligenstadt|Spittelau|Schottenring|Leopoldau|Stadlau|Simmering|Volkstheater|Längenfeldgasse|Schwedenplatz|Handelskai|Hütteldorf|Bahnhof Meidling|Westbahnhof|Landstraße (Wien Mitte)|Praterstern|Aspern Nord|Karlsplatz|Penzing|Flughafen Wien|Floridsdorf|Matzleinsdorfer Platz|Südtiroler Platz Hauptbahnhof|Rennweg|Stephansplatz'''.split('|')
assert len(names)==145
# Keep stable IDs from the first migration when possible.
old = json.loads((ROOT/'src/data/networks/vienna.json').read_text())
old_ids = {s['name']:s['id'] for s in old['stops']}
ids = {name:old_ids.get(name, f'at-vienna:stop:2025-{i}') for i,name in enumerate(names)}
def rid(name): return 'at-vienna:route:'+name

def svgpath(obj):
    result=[]; current=None; origin=None
    def fmt(p): return f'{p[0]:.3f},{p[1]:.3f}'
    for command,*points in obj['path']:
        if command=='h': result.append('Z'); current=origin
        elif command=='v': result.append('C'+' '.join(fmt(p) for p in [current,*points])); current=points[-1]
        elif command=='y': result.append('C'+' '.join(fmt(p) for p in [*points,points[-1]])); current=points[-1]
        else:
            result.append(command.upper()+' '.join(fmt(p) for p in points)); current=points[-1]
            if command=='m': origin=current
    return ' '.join(result)

stop_routes={}
def route(name, mode, color, indexes):
    stop_routes[name] = indexes
    return {'id':rid(name),'name':name,'mode':mode,'color':color,'regionIds':sorted(set('at-surroundings' if i in [4,11,12,22,139] else 'at-vienna' for i in indexes)), 'stopIds':[ids[names[i]] for i in indexes]}
trunk=[132,141,142,119,143,134,135,118,130,140]
routes=[
 route('U1','metro','#ed1c24',[124,48,47,46,45,44,43,42,41,40,135,59,129,144,137,106,142,107,108,109,110,111,112,113]),
 route('U2','metro','#a855b5',[58,136,57,56,55,54,125,53,52,51,50,49,135,60,123,115,116,127,73,137]),
 route('U3','metro','#f47c13',[120,89,88,87,86,133,72,71,127,70,144,61,134,62,63,64,65,66,67,68,126]),
 route('U4','metro','#009e62',[121,122,77,78,123,129,134,69,137,90,91,92,128,93,94,95,96,97,98,131]),
 route('U6','metro','#98662f',[140,74,130,75,76,122,79,80,81,82,83,84,85,133,114,128,105,132,104,103,102,101,100,99]),
 route('S1','rail','#00aeef',[0,7,6]+trunk+[23,124,21]),
 route('S2','rail','#00aeef',[0,7,6]+trunk+[23,124,22]),
 route('S3','rail','#00aeef',[0,7,6]+trunk+[26,27,28]),
 route('S4','rail','#00aeef',[0,7,6]+trunk+[26,27,28]),
 route('S7','rail','#00aeef',[140,130,118,135,134,143,16,15,14,13,12,11,139]),
 route('S40','rail','#00aeef',[25,122,121,24]),
 route('S45','rail','#a8c922',[131,138,117,120,36,39,38,37,121,130]),
 route('S50','rail','#00aeef',[133,138,131,3,2,1,4]),
 route('S60','rail','#00aeef',[8,132,142,9,10]),
 route('S80','rail','#00aeef',[131,5,132,141,142,126,17,18,125,19,20,136]),
]
segments=[]
def segment(kind, index, route_names, color, width, sleepers=False):
    obj=(curves if kind=='curve' else lines)[index]
    segments.append({'id':f'{kind}-{index}','path':svgpath(obj),'routeIds':[rid(n) for n in route_names], 'color':color,'width':width,**({'sleepers':True} if sleepers else {}),**({'dash':obj['dash'][0]} if obj.get('dash') and obj['dash'][0] else {})})
for idx,name in [(82,'U6'),(83,'U4'),(84,'U3'),(85,'U2'),(86,'U1')]:
    segment('curve',idx,[name],next(r['color'] for r in routes if r['name']==name),17.008)
for idx in [49,52,55,58,61]: segment('curve',idx,['S45'],'#a8c922',14.173,True)
for idx in [8,13,18,25]: segment('line',idx,['S45'],'#a8c922',14.173,True)
for idx in [64,67,70,73,77,80]: segment('curve',idx,['S1','S2','S3','S4']+(['S7'] if idx in [64,67,70,73] else []),'#ec77ad',14.173,True)
for idx in [42,51,56]: segment('line',idx,['S1','S2','S3','S4']+(['S7'] if idx==42 else []),'#ec77ad',14.173,True)
for idx, rs in [(87,['S1','S2','S3','S4']),(88,['S50']),(90,['S60']),(91,['S7']),(92,['S40']),(93,['S3','S4']),(95,['S80'])]: segment('curve',idx,rs,'#00aeef',5.669)
# Split the common northern branch at Leopoldau: S2 goes toward Gerasdorf.
segments.append({'id':'north-common','path':'M1463.61 560.26 L2017.31 560.26','routeIds':[rid('S1'),rid('S2')],'color':'#00aeef','width':5.669})
segments.append({'id':'north-s1','path':'M2017.31 560.26 L2269.98 560.26','routeIds':[rid('S1')],'color':'#00aeef','width':5.669})
for idx in [86]: segment('line',idx,['S2'],'#00aeef',5.669)
# Dotted segments actually containing stations beyond the core-zone boundary.
for idx in range(75,81): segment('line',idx,['S7'],'#00aeef',5.669)
# The airport interchange hides the last few units of the source path.
# Continuations are visual context only; distant cities are not quiz stops.
for indexes, rs in [(range(60,63),['S1','S2','S3','S4']),(range(63,66),['S50']),(range(66,72),['S60']),(range(72,75),['S7']),(range(81,84),['S40']),([84],['S1']),(range(87,90),['S2']),(range(90,93),['S3','S4'])]:
    for idx in indexes: segment('line',idx,rs,'#00aeef',5.669)
# Tapered transitions between the highlighted trunk and its thinner branches.
for idx,rs in [(96,['S1','S2','S3','S4']),(99,['S7']),(102,['S1','S2','S3','S4'])]:
    segments.append({'id':f'taper-{idx}','path':svgpath(curves[idx]),'routeIds':[rid(n) for n in rs],'color':'#ec77ad','width':1,'filled':True})
served=set(i for seq in stop_routes.values() for i in seq)
assert len(served)==138
stops=[]; positions={}; station_shapes={}
for i in sorted(served):
    shape=shapes[i]; name=names[i]; sid=ids[name]
    assert shape['width'] < 140 and shape['height'] < 130
    region_ids=['at-vienna','at-surroundings'] if i==22 else ['at-surroundings' if i in [4,11,12,22,139] else 'at-vienna']
    stops.append({'id':sid,'name':name,'regionIds':region_ids})
    positions[sid]={'x':round((shape['x0']+shape['x1'])/2,3),'y':round((shape['top']+shape['bottom'])/2,3)}
    station_shapes[sid]={'path':svgpath(shape),'width':round(shape['width'],3),'height':round(shape['height'],3),'interchange':i>=120}
# Stephansplatz's reference symbol includes a church illustration. Use a compact
# interchange capsule at the actual U1/U3 crossing instead of an empty icon frame.
sid = ids['Stephansplatz']
positions[sid] = {'x':1296.5,'y':1330.7}
station_shapes[sid] = {'path':'M1282.5 1320.7 Q1282.5 1310.7 1292.5 1310.7 L1300.5 1310.7 Q1310.5 1310.7 1310.5 1320.7 L1310.5 1340.7 Q1310.5 1350.7 1300.5 1350.7 L1292.5 1350.7 Q1282.5 1350.7 1282.5 1340.7 Z', 'width':28, 'height':40, 'interchange':True}
# Current network supplement: opened 19 January 2026, between Hausfeldstraße
# and Aspernstraße. Keep the source plan's historical station mapping intact.
lina_id='at-vienna:stop:lina-loos-platz'
hausfeld_id=ids['Hausfeldstraße']; aspern_id=ids['Aspernstraße']
lina_xy={k:round((positions[hausfeld_id][k]+positions[aspern_id][k])/2,3) for k in ('x','y')}
stops.append({'id':lina_id,'name':'Lina-Loos-Platz','regionIds':['at-vienna']})
u2=next(r for r in routes if r['name']=='U2')
u2['stopIds'].insert(u2['stopIds'].index(aspern_id),lina_id)
positions[lina_id]=lina_xy
station_shapes[lina_id]={'path':f"M{lina_xy['x']+9.832} {lina_xy['y']} C{lina_xy['x']+9.832} {lina_xy['y']+5.428} {lina_xy['x']+5.428} {lina_xy['y']+9.832} {lina_xy['x']} {lina_xy['y']+9.832} C{lina_xy['x']-5.428} {lina_xy['y']+9.832} {lina_xy['x']-9.832} {lina_xy['y']+5.428} {lina_xy['x']-9.832} {lina_xy['y']} C{lina_xy['x']-9.832} {lina_xy['y']-5.428} {lina_xy['x']-5.428} {lina_xy['y']-9.832} {lina_xy['x']} {lina_xy['y']-9.832} C{lina_xy['x']+5.428} {lina_xy['y']-9.832} {lina_xy['x']+9.832} {lina_xy['y']-5.428} {lina_xy['x']+9.832} {lina_xy['y']} Z",'width':19.664,'height':19.664,'interchange':False}
areas=[{'id':f'water-{i}','path':svgpath(c)} for i,c in enumerate(curves) if c['fill'] and c['non_stroking_color']==(0.12,0.,0.04,0.)]
assert len(areas)==5
# pdfplumber splits the compound Danube path into outer water and inner land.
# Reunite both contours, preserving the island between Danube and Donaukanal.
inner = next(a for a in areas if a['id'] == 'water-42')
outer = next(a for a in areas if a['id'] == 'water-43')
outer['path'] += ' Z ' + inner['path'] + ' Z'
outer['fillRule'] = 'evenodd'
areas.remove(inner)
network={'schemaVersion':1,'id':'at-vienna','name':'Wien','description':'Schnellverbindungen nach dem 2025 veröffentlichten Wiener Plan', 'dataNote':'Referenz: Wiener Schnellverbindungsplan, Datenstand Dezember 2024 (Ausgabe für 2025). Dargestellte U- und S-Bahn-Stationen, kein aktueller Fahrplan.', 'source':{'title':'Wiener Linien Schnellverbindungsplan – Dezember 2024','url':'https://www.wien.info/resource/blob/379792/38f484f6d8bbfa0daace24cecd4b8065/plan-zum-download-en-data.pdf','sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'scope':'Alle im Referenzplan eingezeichneten U- und S-Bahn-Haltestellen. Fernziele ohne Stationssymbol sowie Badner Bahn und CAT sind keine zusätzlichen Quizstationen.'},'regions':[{'id':'at-vienna','name':'Wien'},{'id':'at-surroundings','name':'Umland im Plan'}], 'stops':stops,'routes':routes,'map':{'viewBox':[90,310,2500,1935],'positions':positions,'stationShapes':station_shapes,'segments':segments,'routePaths':{r['id']:' '.join(s['path'] for s in segments if r['id'] in s['routeIds']) for r in routes},'backgroundPaths':[],'backgroundAreas':areas,'bridges':[{'id':'u1-alte-donau','path':'M1710.451 887.481 L1786.451 811.481','width':48}]}}
network['description']='Schnellverbindungen nach dem 2025 veröffentlichten Wiener Plan, ergänzt um Lina-Loos-Platz (2026)'
network['dataNote']='Referenzplan: Dezember 2024 (Ausgabe 2025); Lina-Loos-Platz als aktuelle Ergänzung seit Jänner 2026. Kein aktueller Fahrplan.'
(ROOT/'src/data/networks/vienna.json').write_text(json.dumps(network,ensure_ascii=False,indent=2)+'\n')
print(f"Imported {len(stops)} unique stops, {len(routes)} routes, {len(segments)} track segments")
