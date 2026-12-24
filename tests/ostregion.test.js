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
  for(const [route,terminal] of [['S1','Gänserndorf'],['S2','Laa/Thaya'],['S3','Hollabrunn'],['S40','St. Pölten Hauptbahnhof'],['S50','Neulengbach'],['S7','Wolfsthal'],['REX41','České Velenice'],['REX3','Znojmo'],['REX8','Bratislava hlavná stanica'],['REX6','Bratislava-Petržalka stanica'],['REX62','Hegyeshalom pályaudvar'],['REX63','Fertőszentmiklós pályaudvar'],['R56','Mariazell'],['R59','Waidhofen/Ybbs Pestalozzistraße'],['BB','Baden Josefsplatz']]) {
    assert.ok(stopsOf(route).includes(terminal),route+' → '+terminal);
  }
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
test('Vienna station positions and interchange geometry remain unchanged',()=>{
  const original=trams.map.combinedMap;
  for(const s of [...base.stops,...trams.stops].filter(s=>s.regionIds.includes('at-vienna'))) {
    assert.deepEqual(network.map.positions[s.id],original.positions[s.id],s.name);
  }
  assert.deepEqual(network.map.stationShapes,original.stationShapes);
});
test('new regional stops are distinct, connected and sit on their track endpoints',()=>{
  const original=new Set([...base.stops,...trams.stops].map(s=>s.id));
  for(const s of network.stops.filter(s=>!original.has(s.id))) {
    const p=network.map.positions[s.id];
    const tracks=network.map.segments.filter(t=>t.stopIds?.includes(s.id));
    assert.ok(tracks.length,s.name);
    for(const track of tracks) {
      const values=track.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
      const q=track.stopIds[0]===s.id?values.slice(0,2):values.slice(-2);
      assert.ok(Math.hypot(p.x-q[0],p.y-q[1])<.002,s.name);
    }
  }
  for(let i=0;i<network.stops.length;i++) for(let j=0;j<i;j++) {
    const a=network.stops[i],b=network.stops[j],p=network.map.positions[a.id],q=network.map.positions[b.id];
    assert.ok(Math.hypot(p.x-q.x,p.y-q.y)>=8,a.name+' / '+b.name);
  }
});

test('southern corridor follows the station order without doubling back',()=>{
  const order=['Mödling','Guntramsdorf Thallern','Gumpoldskirchen','Pfaffstätten','Baden','Bad Vöslau','Kottingbrunn','Leobersdorf','Sollenau','Felixdorf','Theresienfeld','Wiener Neustadt Nord','Wiener Neustadt Hauptbahnhof'];
  const points=order.map(name=>network.map.positions[network.stops.find(s=>s.name===name).id]);
  for(let i=1;i<points.length;i++) {
    assert.ok(points[i].y>points[i-1].y,order[i]);
    assert.ok(Math.abs(points[i].x-points[0].x)<.01,order[i]);
  }
});
test('Neusiedl–Pamhagen corridor runs southeast without the old Weiden/Gols zigzag',()=>{
  const order=['Neusiedl am See','Neusiedl am See Bad','Weiden am See','Gols','Mönchhof-Halbturn','Frauenkirchen','St. Andrä am Zicksee','Wallern im Bgld','Pamhagen','Fertőszentmiklós pályaudvar'];
  const points=order.map(name=>network.map.positions[network.stops.find(s=>s.name===name).id]);
  for(let i=1;i<points.length;i++) {
    assert.ok(points[i].x>points[i-1].x,order[i]+' should continue east');
    assert.ok(points[i].y>points[i-1].y,order[i]+' should continue south');
  }
  const rex=network.routes.find(r=>r.name==='REX63');
  const relevant=order.slice(0,-1);
  assert.ok(rex.patterns.some(p=>{
    const sequence=p.stopIds.map(id=>names.get(id)),at=sequence.indexOf('Neusiedl am See');
    return at>=0 && sequence.slice(at,at+relevant.length).join('|')===relevant.join('|');
  }));
});
test('regional joins continue outward and remove old solid stubs',()=>{
  for(const [names,axis,sign] of [
    [['Süßenbrunn','Deutsch-Wagram','Helmahof','Silberwald','Gänserndorf'],'x',1],
    [['Purkersdorf-Sanatorium','Unterpurkersdorf','Purkersdorf Zentrum','Untertullnerbach','Tullnerbach-Pressbaum','Pressbaum','Dürrwien','Rekawinkel','Eichgraben-Altlengbach','Maria Anzbach','Neulengbach Stadt','Neulengbach'],'x',-1],
    [['Flughafen Wien','Fischamend','Maria Ellend','Haslau an der Donau','Regelsbrunn','Wildungsmauer','Petronell-Carnuntum','Bad Deutsch-Altenburg','Hainburg/Donau Kulturfabrik','Hainburg/Donau Personenbhf.','Hainburg/Donau Ungartor/B9','Wolfsthal'],'x',1],
  ]) {
    const points=names.map(name=>network.map.positions[network.stops.find(s=>s.name===name).id]);
    for(let i=1;i<points.length;i++) assert.ok(sign*(points[i][axis]-points[i-1][axis])>0,names[i]);
    const first=points[0],last=points.at(-1),dx=last.x-first.x,dy=last.y-first.y;
    for(const p of points) assert.ok(Math.abs((p.x-first.x)*dy-(p.y-first.y)*dx)/Math.hypot(dx,dy)<.01);
  }
  for(const [track,name] of [['full-rapid-312','Süßenbrunn'],['full-rapid-329','Gerasdorf'],['full-rapid-308','Purkersdorf-Sanatorium']]) {
    const segment=network.map.segments.find(s=>s.id===track);
    assert.ok(!segment.filled);
    const [x,y]=segment.path.match(/-?\d+(?:\.\d+)?/g).map(Number).slice(-2);
    const p=network.map.positions[network.stops.find(s=>s.name===name).id];
    assert.ok(Math.hypot(p.x-x,p.y-y)<.002,name);
  }
});
test('St. Marx is reused and Breitensee in NÖ stays separate from Vienna',()=>{
  assert.equal(network.stops.filter(s=>/St\. Marx/.test(s.name)).length,1);
  const noe=network.stops.find(s=>s.name==='Breitensee NÖ');
  const vienna=network.stops.find(s=>s.name==='Breitensee');
  assert.notEqual(noe.id,vienna.id);
  assert.ok(stopsOf('S45').includes(vienna.name));
  assert.ok(!stopsOf('S45').includes(noe.name));
});
test('both Badner Bahn direction endpoints use the regional coordinates',()=>{
  const id=network.stops.find(s=>s.name==='Baden Josefsplatz').id;
  const p=network.map.positions[id];
  const viadukt=network.map.positions[network.stops.find(s=>s.name==='Baden Viadukt').id];
  assert.ok(Math.hypot(p.x-viadukt.x,p.y-viadukt.y)<60);
  const wn=network.map.positions[network.stops.find(s=>s.name==='Wiener Neustadt Hauptbahnhof').id];
  assert.ok(p.y<wn.y-200);
});
test('every legacy city exit stops at its regional interchange',()=>{
  const expected=['Liesing','Strebersdorf','Nußdorf','Kledering','Blumental','Süßenbrunn','Gerasdorf','Purkersdorf-Sanatorium'];
  const joins=network.map.segments.filter(s=>s.regionalJoinStopId);
  assert.equal(joins.length,expected.length);
  for(const name of expected) {
    const sid=network.stops.find(s=>s.name===name).id;
    const join=joins.find(s=>s.regionalJoinStopId===sid);
    assert.ok(join,name);
    assert.ok(!join.filled,name);
    const values=join.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
    const p=network.map.positions[sid];
    assert.ok(Math.hypot(values.at(-2)-p.x,values.at(-1)-p.y)<.002,name);
    assert.ok(network.map.segments.some(s=>s.id.startsWith('regional-')&&s.stopIds.includes(sid)),name);
  }
});
test('Strasshof lies on the Nordbahn and Oberweiden follows a separate outer corridor',()=>{
  const pos=name=>network.map.positions[network.stops.find(s=>s.name===name).id];
  const a=pos('Helmahof'),p=pos('Strasshof'),b=pos('Silberwald');
  assert.ok(a.x<p.x && p.x<b.x);
  assert.ok(Math.abs((p.x-a.x)*(b.y-a.y)-(p.y-a.y)*(b.x-a.x))<.1);
  const ober=network.stops.find(s=>s.name==='Oberweiden').id;
  const marchegg=network.stops.find(s=>s.name==='Marchegg').id;
  const path=network.map.segments.find(s=>s.stopIds?.includes(ober)&&s.stopIds.includes(marchegg)).path;
  const coords=path.match(/-?\d+(?:\.\d+)?/g).map(Number);
  const points=Array.from({length:coords.length/2},(_,i)=>coords.slice(i*2,i*2+2));
  if(points[0][1]>points.at(-1)[1]) points.reverse();
  for(let i=1;i<points.length;i++) assert.ok(points[i][1]>points[i-1][1]);
  assert.ok(points.slice(1,-1).every(([x])=>x>pos('Raasdorf').x+50));
});
test('Herzogenburg Stadt lies on the straight S40 corridor toward Traismauer',()=>{
  const order=['Herzogenburg','Herzogenburg Stadt','Getzersdorf/Traisen'];
  const points=order.map(name=>network.map.positions[network.stops.find(s=>s.name===name).id]);
  const [a,b]=[points[0],points.at(-1)],dx=b.x-a.x,dy=b.y-a.y;
  for(let i=1;i<points.length;i++) {
    const p=points[i];
    assert.ok(Math.abs((p.x-a.x)*dy-(p.y-a.y)*dx)/Math.hypot(dx,dy)<.01,order[i]);
  }
});
test('Laurenzgasse follows visible BB/tram lanes without mutating stored positions',()=>{
  const sid='at-vienna:tram-stop:laurenzgasse',original={...network.map.positions[sid]};
  const rapid=mapView(network,selectRapidNetwork(network));
  const combined=mapView(network,selectRapidNetwork(network,{includeTrams:true}));
  const ports=network.map.stationLanePorts[sid];
  assert.deepEqual(rapid.map.positions[sid],ports['at-vienna:route:BB']);
  assert.ok(!rapid.map.stationShapes[sid]);
  assert.ok(combined.map.stationShapes[sid]?.interchange);
  const a=ports['at-vienna:route:BB'],b=ports['at-vienna:route:62'];
  assert.ok(Math.hypot(a.x-b.x,a.y-b.y)>5);
  assert.deepEqual(combined.map.positions[sid],{x:(a.x+b.x)/2,y:(a.y+b.y)/2});
  assert.deepEqual(network.map.positions[sid],original);
});
