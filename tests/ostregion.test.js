import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { validateNetwork, selectRapidNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
const load=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url)));
const network=load('src/data/networks/ostregion.json');
const base=load('src/data/networks/vienna.json');
const trams=load('src/data/extensions/vienna-trams.json');
const names=new Map(network.stops.map(s=>[s.id,s.name]));
const stopsOf=name=>network.routes.filter(r=>r.name===name).flatMap(r=>r.stopIds.map(id=>names.get(id)));
test('regional pack validates and contains every numbered category from the VOR plan',()=>{
  validateNetwork(network);
  const routes=new Set(network.routes.map(r=>r.name));
  for(const line of ['S1','S2','S3','S4','S7','S40','S45','S50','S60','S80','REX1','REX2','REX3','REX4','REX6','REX7','REX8','REX41','REX50','REX51','REX62','REX63','REX64','REX65','REX92','REX93','REX97','R1','R3','R40','R44','R52','R53','R54','R55','R56','R57','R58','R59','R62','R81','R91','R92','R93','R95','R96','R97','R98','CJX5','CJX9','BB']) assert.ok(routes.has(line),line);
});
test('regional lines reach their outer and cross-border terminals',()=>{
  for(const [route,terminal] of [['S1','Gänserndorf'],['S2','Laa/Thaya'],['S3','Hollabrunn'],['S40','St. Pölten Hauptbahnhof'],['S50','Eichgraben-Altlengbach'],['S7','Wolfsthal'],['REX41','Gmünd'],['REX3','Unterretzbach'],['REX8','Marchegg'],['REX6','Kittsee'],['REX62','Nickelsdorf'],['REX63','Pamhagen'],['REX1','Bernhardsthal'],['REX1','Linz/Donau Hauptbahnhof'],['REX6','Deutschkreutz'],['S60','Himberg'],['REX65','Müllendorf'],['R33','St. Pantaleon'],['R56','Mariazell'],['R59','Waidhofen/Ybbs Pestalozzistraße'],['BB','Baden Josefsplatz']]) {
    assert.ok(stopsOf(route).includes(terminal),route+' → '+terminal);
  }
});
test('excursion trains are on the map with all their stops',()=>{
  for(const [route,count,from,to] of [['Wachaubahn',14,'Krems','Weitenegg'],['Reblaus-Express',10,'Retz','Drosendorf'],['Waldviertelbahn',5,'Alt-Nagelberg','Heidenreichstein']]) {
    const own=stopsOf(route); assert.equal(own.length,count); assert.equal(own[0],from); assert.equal(own.at(-1),to);
  }
});
test('only stations inside the VOR tariff area are part of the quiz',()=>{
  const all=[...names.values()];
  for(const outside of ['Asten-Fisching','Linz/Donau Pichling','Linz/Donau Ebelsberg','České Velenice','Znojmo','Břeclav','Devínska Nová Ves','Bratislava hlavná stanica','Hegyeshalom pályaudvar','Fertőszentmiklós pályaudvar','Fehring','Szentgotthárd']) assert.ok(!all.includes(outside),outside);
  for(const id of Object.keys(network.map.positions)) assert.ok(names.has(id),id);
});
test('closures and single diverted trains do not add lines to a station',()=>{
  const at=name=>network.routes.filter(r=>r.mode==='rail' && r.stopIds.some(id=>names.get(id)===name)).map(r=>r.name);
  for(const [name,line] of [['Stadlau','REX1'],['Simmering','REX1'],['Südtiroler Platz Hauptbahnhof','S7'],['Südtiroler Platz Hauptbahnhof','REX7'],['Praterstern','S80'],['Leopoldau','S7'],['Leopoldau','S3'],['Flughafen Wien','REX2']]) assert.ok(!at(name).includes(line),line+' '+name);
  for(const name of ['Praterstern','Rennweg','Südtiroler Platz Hauptbahnhof']) for(const line of ['S1','S2','S3','S4','REX1','REX3','CJX9']) assert.ok(at(name).includes(line),line+' '+name);
  for(const line of ['S7','REX7']) assert.ok(at('Rennweg').includes(line),line);
  for(const name of ['Speising','Mattersburg','Gramatneusiedl']) assert.ok(at(name).length,name);
});
test('regional rapid pool includes all 38 BB stops while city trams remain optional',()=>{
  const rapid=selectRapidNetwork(network),all=selectRapidNetwork(network,{includeTrams:true});
  const bb=rapid.routes.find(r=>r.name==='BB');
  assert.equal(bb.stopIds.length,38);
  assert.ok(bb.stopIds.every(id=>rapid.stops.some(s=>s.id===id)));
  assert.ok(!rapid.routes.some(r=>r.mode==='tram'));
  assert.equal(all.routes.filter(r=>r.mode==='tram').length,29);
  assert.ok(rapid.stops.length>500);
  const view=mapView(network,rapid);
  assert.ok(!view.segments.some(s=>s.id.startsWith('exit-')));
});
test('St. Marx is reused and Breitensee in NÖ stays separate from Vienna',()=>{
  assert.equal(network.stops.filter(s=>/St\. Marx/.test(s.name)).length,1);
  const noe=network.stops.find(s=>s.name==='Breitensee NÖ');
  const vienna=network.stops.find(s=>s.name==='Breitensee');
  assert.notEqual(noe.id,vienna.id);
  assert.ok(stopsOf('S45').includes(vienna.name));
  assert.ok(!stopsOf('S45').includes(noe.name));
});
const pos=name=>network.map.positions[network.stops.find(s=>s.name===name && !s.id.includes('tram-stop')).id];
const points=path=>{const v=path.match(/-?\d+(?:\.\d+)?/g).map(Number);return Array.from({length:v.length/2},(_,i)=>[v[2*i],v[2*i+1]]);};
const tramRoutes=new Set(network.routes.filter(r=>r.mode==='tram').map(r=>r.id));
const isTram=t=>t.routeIds.every(id=>tramRoutes.has(id));
const toSegment=(p,a,b)=>{const dx=b[0]-a[0],dy=b[1]-a[1],t=Math.max(0,Math.min(1,((p.x-a[0])*dx+(p.y-a[1])*dy)/(dx*dx+dy*dy||1)));return Math.hypot(p.x-a[0]-t*dx,p.y-a[1]-t*dy);};
test('stations follow the order and axes of the VOR plan',()=>{
  const south=['Hetzendorf','Atzgersdorf','Liesing','Perchtoldsdorf','Brunn-Maria Enzersdorf','Mödling','Guntramsdorf Thallern','Gumpoldskirchen','Pfaffstätten','Baden','Bad Vöslau','Kottingbrunn','Leobersdorf','Sollenau','Felixdorf','Theresienfeld','Wiener Neustadt Nord','Wiener Neustadt Hauptbahnhof'].map(pos);
  for(let i=1;i<south.length;i++) assert.ok(south[i].y>south[i-1].y);
  const west=['Hütteldorf','Wolf in der Au','Hadersdorf','Weidlingau','Purkersdorf-Sanatorium','Unterpurkersdorf','Purkersdorf Zentrum','Eichgraben-Altlengbach','Neulengbach','St. Pölten Hauptbahnhof','Melk','Pöchlarn','Amstetten','St. Valentin'].map(pos);
  for(let i=1;i<west.length;i++) {assert.ok(west[i].x<west[i-1].x);assert.ok(Math.abs(west[i].y-west[0].y)<15);}
  const wulka=['Neusiedl am See','Jois','Winden am See','Breitenbrunn','Purbach am Neusiedler See','Donnerskirchen','Schützen am Gebirge Ruster Straße','Schützen am Gebirge','Eisenstadt Schule','Eisenstadt','Wulkaprodersdorf Rathausgasse','Wulkaprodersdorf'].map(pos);
  for(let i=1;i<wulka.length;i++) assert.ok(wulka[i].x<wulka[i-1].x && wulka[i].y>wulka[i-1].y);
  assert.ok(pos('Herzogenburg-Wielandsthal').y<pos('Herzogenburg').y);
});
test('parallel tracks keep a constant distance on the Southern Railway',()=>{
  const id=network.stops.find(s=>s.name==='Gumpoldskirchen').id;
  const xs=network.map.segments.filter(t=>t.stopIds?.[0]===id && !isTram(t)).map(t=>points(t.path)[0][0]).sort((a,b)=>a-b);
  assert.equal(xs.length,3);
  for(let i=1;i<3;i++) assert.ok(xs[i]-xs[i-1]>8.5 && xs[i]-xs[i-1]<10);
});
test('every stop lies on a track of one of its lines',()=>{
  for(const s of network.stops) {
    const routes=new Set(network.routes.filter(r=>r.stopIds.includes(s.id)).map(r=>r.id)),p=network.map.positions[s.id];
    const shape=network.map.stationShapes[s.id],reach=shape?Math.hypot(shape.width,shape.height)/2:6;
    const d=Math.min(...network.map.segments.filter(t=>t.stopIds?.includes(s.id)&&t.routeIds.some(id=>routes.has(id))).flatMap(t=>{const v=points(t.path);return v.slice(1).map((b,i)=>toSegment(p,v[i],b));}));
    assert.ok(d<=reach,s.name+' '+d);
  }
});
test('station symbols do not cover each other',()=>{
  for(let i=0;i<network.stops.length;i++) for(let j=0;j<i;j++) {
    const a=network.stops[i],b=network.stops[j],p=network.map.positions[a.id],q=network.map.positions[b.id];
    assert.ok(Math.hypot(p.x-q.x,p.y-q.y)>=5.5,a.name+' / '+b.name);
  }
});
test('rail lines are slightly wider than trams, and trams share one colour',()=>{
  const view=mapView(network,selectRapidNetwork(network,{includeTrams:true}));
  const width=id=>Math.max(...view.segments.filter(s=>s.routeIds.includes('at-vienna:route:'+id)).map(s=>s.width));
  assert.ok(width('U4')>width('S50') && width('S50')>width('43'));
  assert.ok(width('U4')<2*width('43'));
  assert.equal(new Set(view.segments.filter(isTram).map(s=>s.color)).size,1);
});
test('lines sharing a street run side by side',()=>{
  const lanes=network.map.segments.filter(isTram);
  assert.ok(lanes.every(s=>s.routeIds.length===1));
  const pair=lanes.filter(s=>s.routeIds[0].endsWith(':40'));
  assert.ok(pair.some(a=>lanes.some(b=>b.routeIds[0].endsWith(':41') && a.stopIds.join()===b.stopIds.join() && a.path!==b.path)));
});
