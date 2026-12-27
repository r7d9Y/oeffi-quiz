import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extendNetwork, extendWithBuses, extendWithRegion } from '../src/domain/extensions.js';
import { withFullNames } from '../src/domain/names.js';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
import { pickStop } from '../src/domain/viewport.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const full = load('full-names.json'), region = load('networks/ostregion.json'), pack = load('extensions/region-buses.json');
const city = withFullNames(extendWithBuses(extendNetwork(load('networks/vienna.json'),load('extensions/vienna-trams.json'),load('extensions/vienna-badnerbahn.json')),load('extensions/vienna-buses.json')),full);
const network = validateNetwork(withFullNames(extendWithRegion(city,region,pack),full));
const pool = selectRapidNetwork(network,{includeTrams:true,includeBuses:true}), view = mapView(network,pool), at = view.map.positions;
const lines = path => path.split('M').slice(1).map(p=>p.split('L').map(q=>q.trim().split(/[ ,]+/).map(Number)));
const toLine = ([x,y],[a,b],[c,d]) => {const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));return Math.hypot(x-a-t*u,y-b-t*v);};
const outer = pool.stops.filter(s=>!s.regionIds.includes('at-vienna'));
/** Stops by square, so that the checks stay fast. */
const cells = new Map(), key = (x,y) => Math.floor(x/60)+','+Math.floor(y/60);
for (const s of pool.stops) {const k=key(at[s.id].x,at[s.id].y);cells.set(k,[...(cells.get(k)??[]),s]);}
const around = (x0,y0,x1,y1) => {const out=[];for(let i=Math.floor(x0/60)-1;i<=Math.floor(x1/60)+1;i++)for(let j=Math.floor(y0/60)-1;j<=Math.floor(y1/60)+1;j++)out.push(...(cells.get(i+','+j)??[]));return out;};
test('one map has every stop of Vienna, every station and every regional bus stop',()=>{
  const names=new Set(pool.stops.map(s=>s.name));
  assert.equal(pool.stops.length,network.stops.length);
  assert.ok(outer.length>=9000 && pool.stops.length>=10700);
  for (const s of city.stops) if (s.regionIds.includes('at-vienna')) assert.ok(names.has(s.name),s.name);
  for (const s of withFullNames(region,full).stops) assert.ok(names.has(s.name),s.name);
  for (const n of ['Zwettl Hauptplatz','Güssing Schulzentrum','Oberwart Busbahnhof','Marbach an der Kleinen Erlauf Nord']) assert.ok([...names].some(m=>m.startsWith(n.split(' ')[0])),n);
  assert.ok(![...names].some(n=>n.startsWith('Graz ')));
});
test('regional stops have full names, a line and a place of their own',()=>{
  const served=new Set(pool.routes.flatMap(r=>r.stopIds)), names=outer.map(s=>s.name);
  assert.equal(new Set(names).size,names.length);
  for (const s of outer) assert.ok(served.has(s.id),s.name);
  const short=names.filter(n=>/str\.|gasse\.|\bAbzw\.|\bBhf\.|\bHbf\.|[a-zäöüß]{3}g\.(?=\s|$)|\bStr\./.test(n));
  assert.deepEqual(short,[]);
  for (const s of outer) {const p=at[s.id];for (const t of around(p.x,p.y,p.x,p.y)) if (t!==s) assert.ok(Math.hypot(p.x-at[t.id].x,p.y-at[t.id].y)>=10,`${s.name} / ${t.name}`);}
});
test('Vienna keeps exactly the positions of its bus map',()=>{
  for (const s of city.stops) if (s.regionIds.includes('at-vienna')) assert.deepEqual(at[s.id],city.map.positions[s.id]);
});
test('roads and railways only run at the angles of the Vienna plan and never through another stop',()=>{
  let skew=0,total=0; const hits=[];
  for (const [list,wide] of [[pack.roads,1],[pack.tracks,0]]) for (const {path,half=wide} of list) for (const line of lines(path)) {
    const ends=[line[0],line.at(-1)];
    line.slice(1).forEach((q,i)=>{const p=line[i],dx=Math.abs(q[0]-p[0]),dy=Math.abs(q[1]-p[1]);total++;if(Math.min(dx,dy,Math.abs(dx-dy))>.35)skew++;
      for (const s of around(Math.min(p[0],q[0]),Math.min(p[1],q[1]),Math.max(p[0],q[0]),Math.max(p[1],q[1]))) {const c=at[s.id];
        if (s.regionIds.includes('at-vienna')||ends.some(e=>Math.hypot(e[0]-c.x,e[1]-c.y)<1)) continue;
        if (toLine([c.x,c.y],p,q)<c.r+half) hits.push(s.name);}});
  }
  assert.ok(total>10000); assert.equal(skew,0); assert.deepEqual(hits,[]);
});
test('no stop lies in the Danube or in the Neusiedler See',()=>{
  const wet=[];
  for (const w of pack.water) {const line=lines(w.path)[0];
    for (const s of outer) {const p=[at[s.id].x,at[s.id].y];
      if (Math.min(...line.slice(1).map((q,i)=>toLine(p,line[i],q)))<w.width/2+at[s.id].r) wet.push(s.name);
      if (w.area && line.reduce((c,q,i)=>{const o=line[(i+line.length-1)%line.length];return (q[1]>p[1])!==(o[1]>p[1])&&p[0]<(o[0]-q[0])*(p[1]-q[1])/(o[1]-q[1])+q[0]?!c:c;},false)) wet.push(s.name);}}
  assert.deepEqual(wet,[]);
});
test('lines that leave the region end in dots, trains as well as the buses to Graz',()=>{
  const onward=view.segments.filter(s=>s.continuation);
  assert.equal(onward.length,18);
  assert.ok(onward.every(s=>s.dash&&s.routeIds.length));
  const names=onward.filter(s=>s.layer===6).flatMap(s=>pool.routes.filter(r=>s.routeIds.includes(r.id)).map(r=>r.name));
  for (const n of ['B1','B2']) assert.ok(names.includes(n),n);
  assert.equal(mapView(region,selectRapidNetwork(region),'').segments.filter(s=>s.id.startsWith('onward-')).length,16);
});
test('a click hits the stop under it, even among 10,000',()=>{
  for (let i=0;i<outer.length;i+=97) {const p=at[outer[i].id];assert.equal(pickStop(pool.stops,at,p,{radius:9,scale:2}).id,outer[i].id);}
});
test('trains are drawn in their own colours and without gaps',()=>{
  const colours=new Set(view.segments.filter(s=>s.id.startsWith('rail-')).map(s=>s.color));
  assert.deepEqual([...colours].sort(),['#009fdc','#2f7fc1','#7b8085','#9a7389','#a3b1b9']);
  // The stations of every train hang together; trains through Vienna may meet inside the city.
  const station=new Map(Object.entries(pack.stations).map(([id,[x,y]])=>[`${x} ${y}`,id]));
  // The REX1 around Linz is a line of its own that only shares the name.
  const linz=new Set(region.routes.find(r=>r.id.endsWith(':REX1-OOE')).stopIds);
  const holes=[];
  for (const route of region.routes.filter(r=>r.mode==='rail')) {
    const next=new Map(), link=(a,b)=>next.set(a,[...(next.get(a)??[]),b]);
    for (const t of pack.tracks) if (t.routes.includes(route.id)) {
      const line=lines(t.path)[0],[a,b]=[line[0],line.at(-1)].map(p=>station.get(p.join(' '))??'city'); link(a,b); link(b,a);
    }
    const own=route.stopIds.filter(id=>pack.stations[id]&&!(route.id==='at-vienna:route:REX1'&&linz.has(id))); if (own.length<2) continue;
    const seen=new Set([own[0]]); for (const a of seen) for (const b of next.get(a)??[]) seen.add(b);
    for (const id of own) if (!seen.has(id)) holes.push(`${route.name} ${id}`);
  }
  assert.deepEqual(holes,[]);
});
test('regional buses are darker than the buses of the towns',()=>{
  const colour=(name)=>new Set(network.routes.filter(r=>r.id.startsWith('at-ostregion:bus:')&&r.name===name).map(r=>r.color));
  for (const n of ['101','B1','B10','7900','VAB 1']) assert.deepEqual([...colour(n)],['#0a295d'],n);
  for (const n of ['1','13','5A','4F','C']) assert.deepEqual([...colour(n)],['#3f6fc4'],n);
  const roads=view.segments.filter(s=>s.id.startsWith('road-'));
  assert.deepEqual([...new Set(roads.map(s=>s.color))].sort(),['#0a295d','#3f6fc4']);
  assert.ok(roads.every(s=>(s.layer===8)===(s.color==='#3f6fc4')));
});
