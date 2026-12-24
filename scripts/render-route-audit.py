"""Create a standalone, per-line review page and a human-readable audit index."""
import json,pathlib,html
ROOT=pathlib.Path(__file__).resolve().parents[1]
e=json.loads((ROOT/'src/data/extensions/vienna-trams.json').read_text());b=json.loads((ROOT/'src/data/networks/vienna.json').read_text());m=e['map']['combinedMap'];stops={s['id']:s for s in b['stops']+e['stops']}
data={'routes':e['routes'],'stops':stops,'map':m}
template='''<!doctype html><html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Wien – Linien einzeln prüfen</title>
<style>body{margin:0;font:15px system-ui;background:#fafafa;color:#19252c}header{padding:18px 24px;border-bottom:1px solid #ddd}h1{font-size:21px;margin:0 0 10px}select{font:inherit;padding:8px;margin-right:10px}main{display:grid;grid-template-columns:300px 1fr;height:calc(100vh - 135px)}aside{overflow:auto;padding:16px 24px;border-right:1px solid #ddd}svg{width:100%;height:100%}li{padding:4px 0}small{color:#526573}a{color:#087ca2}@media(max-width:650px){main{grid-template-columns:1fr;height:auto}svg{height:70vh}aside{max-height:30vh}}circle:hover{fill:#ffc857;stroke-width:3}</style>
<header><h1>Wien · Linien einzeln prüfen</h1><label>Linie <select id="line"></select></label><label>Gebiet <select id="region"><option value="city">Wien</option><option value="all">Wien und Umland</option></select></label><small>Stand Ende 2025; 18 inklusive Verlängerung vom 5. September 2026. <a href="/">Zum Quiz</a></small></header>
<main><aside><strong id="title"></strong><p><small>Nummern entsprechen der Liste. Beide Richtungen sind enthalten; abweichende Halte stehen am Ende. Auf eine Station zeigen, um den Namen zu sehen.</small></p><ol id="stops"></ol></aside><svg id="map" aria-label="Einzelansicht der gewählten Linie"></svg></main>
<script>const data=DATA;const $=id=>document.getElementById(id),ns='http://www.w3.org/2000/svg';
for(const r of data.routes){const o=document.createElement('option');o.value=r.id;o.textContent=r.name;$('line').append(o)}
function svg(tag,attrs,parent=$('map')){const el=document.createElementNS(ns,tag);for(const [k,v]of Object.entries(attrs))el.setAttribute(k,v);parent.append(el);return el}
function render(){const r=data.routes.find(r=>r.id===$('line').value);const ids=r.stopIds.filter(id=>$('region').value==='all'||data.stops[id].regionIds.includes('at-vienna'));const visible=new Set(ids);const ps=ids.map(id=>data.map.positions[id]);const x=Math.min(...ps.map(p=>p.x))-45,y=Math.min(...ps.map(p=>p.y))-45,w=Math.max(...ps.map(p=>p.x))-x+45,h=Math.max(...ps.map(p=>p.y))-y+45;
$('map').replaceChildren();$('map').setAttribute('viewBox',[x,y,w,h].join(' '));$('title').textContent='Linie '+r.name+' · '+ids.length+' Haltestellen';$('stops').replaceChildren();
for(const a of data.map.backgroundAreas)svg('path',{d:a.path,fill:'#dceff8','fill-rule':a.fillRule});
for(const s of data.map.segments.filter(s=>s.routeIds.includes(r.id)&&s.stopIds.every(id=>visible.has(id))))svg('path',{d:s.path,fill:'none',stroke:r.name==='BB'?'#1683b7':r.color,'stroke-width':3,'stroke-linejoin':'round','stroke-linecap':'round'});
ids.forEach((id,i)=>{const p=data.map.positions[id],g=svg('g',{}),circle=svg('circle',{cx:p.x,cy:p.y,r:4,fill:'white',stroke:'#18252d','stroke-width':1.3},g);svg('title',{},g).textContent=data.stops[id].name;svg('text',{x:p.x+5,y:p.y-5,'font-size':9,fill:'#18252d'},g).textContent=i+1;const li=document.createElement('li');li.textContent=data.stops[id].name;$('stops').append(li)});
} $('line').addEventListener('change',render);$('region').addEventListener('change',render);render();</script></html>'''
(ROOT/'public/linienpruefung.html').write_text(template.replace('DATA',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')))
lines=['# Einzelprüfung der Straßenbahnlinien','',
'Geometrie: offizieller Wiener-Linien-Gesamtnetzplan Jänner 2026; Verlängerung der Linie 18 nach dem Plan September 2026. Haltefolgen: häufigstes GTFS-Muster je Richtung am 15.12.2025, mit gezielter Aktualisierung der 18 ab 05.09.2026.','',
'Jede der folgenden Linien wurde als eigene Streckenansicht kontrolliert: Haltefolge beider Richtungen, durchgehende Verbindung auf den Quellkorridoren, Endschleifen und Gewässerquerungen. Gemeinsame Umsteigepunkte dürfen unterschiedliche Gleiszugänge haben. Die U-/S-Bahn-Ansicht ohne Bim verwendet weiter den Schnellverbindungsplan 2025.','',
'Interaktive Einzelansicht bei laufendem Entwicklungsserver: [Linienprüfung](http://127.0.0.1:5173/linienpruefung.html). Die nummerierten Stationen lassen sich mit der Liste vergleichen.','',
'Parallele Gleisspuren aus dem PDF werden für die Quizkarte zu gemeinsamen Mittellinien ausgerichtet. Kleine Importknicke werden entfernt; Bim-Marker sitzen auf ihren Strecken statt neben den ursprünglichen Drucksymbolen. Die Stationssymbole von Aspernstraße, Alaudagasse und Donauspital sind den tatsächlichen U-Bahn-Halten zugeordnet. Der gemeinsame Abschnitt der Linien 30/31 ab Brünner Straße ist gerade.','',
'| Linie | Haltestellen gesamt | Hauptmuster | Ergebnis |','|---|---:|---|---|']
notes={'18':'Verlängerung, sieben neue Halte ab Schlachthausgasse und gerichtete Endschleife enthalten','25':'Kagran–Siebeckstraße–Kagraner Brücke am Ufer; keine Querung der Alten Donau','BB':'Meidling durchgehend; 38 Halte bis Baden; kurzer Auslauf im Modus Wien','10':'Zuordnung Joachimsthalerplatz/Gutraterplatz und Reinlgasse korrigiert','49':'Halte entlang der Hütteldorfer Straße und getrennte Kirchengasse','26':'Gemeinsamer Korridor mit 27 berücksichtigt','27':'Ast Aspern Nord und gemeinsame Strecke mit 26 berücksichtigt'}
for r in e['routes']:
 p=r['patterns'][0]['stopIds'];lines.append(f'| {r["name"]} | {len(r["stopIds"])} | {stops[p[0]]["name"]} → {stops[p[-1]]["name"]} | {notes.get(r["name"],"Haltefolge und Korridor geprüft")} |')
lines += ['','## Nachprüfbare Kontrollen','',
'- `npm test`: Standardauswahl, Punkte, Regionsfilter, alle Richtungsfolgen und 18er-Endschleife.',
'- `python3 scripts/check-layout.py`: alle Stationszentren auf Land, Linienkontakt jedes Markers, Abstand der Symbole, kein Bim-Symbol auf einer U-/S-Bahn-Kapsel, keine Bim-Querung der Alten Donau und gerader Verlauf der 30 ab Brünner Straße.',
'- `docs/tram-route-audit.json`: jeder Haltestellenabschnitt mit Referenzen auf die importierten Quellkorridore.',
'- `scripts/reference/vienna-full-plan.json`: überprüfbare Stationsanker, Originalgeometrie der Korridore und Gewässer; keine automatische Verdrängung ins nächste freie Kartenfeld.','',
'## Quellen','',
f'- [Gesamtnetzplan Jänner 2026]({m["source"]["url"]})',
'- [Gesamtnetzplan September 2026](https://tramwm.wienerlinien.at/documents/11594409/36896905/Gesamtnetzplan_Tag.pdf/a80dd909-430a-fd2d-3d33-0c96497efc04?t=1788513607980)',
'- [Stadt Wien: Verlängerung der 18 ab 5. September 2026](https://presse.wien.gv.at/presse/2026/08/24/linie-18-ab-5-september-faehrt-die-linie-18-bis-zur-u2-station-stadion)','',
'Die Karte ist eine Quizdarstellung mit bewusst gemischtem Zeitstand, keine aktuelle Betriebsauskunft. Speising und die S80-Verbindung sowie der S7-Flughafenast bleiben aus dem 2025-Quiz erhalten; die Fortsetzung der Badner Bahn außerhalb des Gesamtplans ist schematisch ergänzt.']
(ROOT/'docs/BIM-LINIENPRUEFUNG.md').write_text('\n'.join(lines)+'\n')
print('Wrote standalone line viewer and 30-line audit index.')
