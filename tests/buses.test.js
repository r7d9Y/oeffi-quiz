import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extendNetwork, extendWithBuses } from '../src/domain/extensions.js';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
import { pickStop } from '../src/domain/viewport.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const pack = load('extensions/vienna-buses.json');
const city = extendNetwork(load('networks/vienna.json'),load('extensions/vienna-trams.json'));
const before = JSON.stringify(city);
const network = extendWithBuses(city,pack);
const regionId = 'at-vienna';
const trams = selectRapidNetwork(city,{regionId,includeTrams:true});
const buses = selectRapidNetwork(network,{regionId,includeTrams:true,includeBuses:true});
const {map} = network;
const spots = id => [map.positions[id],...(map.positions[id].also ?? [])];
const numbers = path => path.match(/-?\d+(?:\.\d+)?/g).map(Number);

test('bus network validates and leaves the other networks untouched',()=>{
  validateNetwork(network);
  assert.equal(JSON.stringify(city),before);
  assert.ok(trams.routes.every(r=>r.mode!=='bus'));
  assert.ok(selectRapidNetwork(network,{regionId,includeTrams:true}).routes.every(r=>r.mode!=='bus'));
});
test('buses are additive: every rapid transit and tram stop of the city stays in the pool',()=>{
  const ids=new Set(buses.stops.map(s=>s.id));
  assert.equal(ids.size,buses.stops.length);
  assert.ok(trams.stops.every(s=>ids.has(s.id)));
  assert.ok(ids.size>1600);
});
test('only day lines with suffix A or B are included, each with ordered patterns',()=>{
  const lines=network.routes.filter(r=>r.mode==='bus');
  assert.equal(lines.length,119);
  for (const line of lines) {
    assert.match(line.name,/^\d+[AB]$/);
    assert.ok(line.patterns.length>=1,line.name);
    assert.deepEqual(new Set(line.patterns.flatMap(p=>p.stopIds)),new Set(line.stopIds),line.name);
  }
  for (const name of ['1A','13A','26A','48A','59A','92B']) assert.ok(lines.some(r=>r.name===name),name);
});
test('question names are unique, so no question has two right places',()=>{
  const names=buses.stops.map(s=>s.name);
  assert.deepEqual(names.filter((n,i)=>names.indexOf(n)!==i),[]);
});
test('every bus stop lies on a drawn bus or tram line or belongs to an interchange',()=>{
  const lines=map.segments.filter(s=>s.layer<=10).map(s=>numbers(s.path));
  const off=[];
  for (const stop of new Set(network.routes.filter(r=>r.mode==='bus').flatMap(r=>r.stopIds))) {
    if (map.stationShapes[stop]) continue;
    const near=spots(stop).some(p=>lines.some(c=>{
      for (let i=0;i+3<c.length;i+=2) {
        const dx=c[i+2]-c[i],dy=c[i+3]-c[i+1];
        const t=Math.max(0,Math.min(1,((p.x-c[i])*dx+(p.y-c[i+1])*dy)/(dx*dx+dy*dy||1)));
        if (Math.hypot(c[i]+t*dx-p.x,c[i+1]+t*dy-p.y)<1.5) return true;
      }
      return false;
    }));
    if (!near) off.push(stop);
  }
  assert.deepEqual(off,[]);
});
test('a tap on any drawn symbol selects its own station',()=>{
  for (const stop of buses.stops) for (const p of spots(stop.id))
    assert.equal(pickStop(buses.stops,map.positions,p,{radius:6,scale:2.3}).id,stop.id,stop.name);
});
test('the bus view draws selected lines only and marks where trains leave the city',()=>{
  const view=mapView(network,buses,regionId);
  const drawn=new Set(buses.routes.map(r=>r.id));
  assert.ok(view.map.dense);
  assert.ok(view.segments.every(s=>s.routeIds.some(id=>drawn.has(id))));
  assert.equal(view.continuations.filter(c=>c.label==='BB → Baden').length,1);
  assert.equal(view.segments.filter(s=>s.id.startsWith('exit-')).length,9);
  const ends=view.segments.filter(s=>!s.continuation&&!(s.layer<18)).flatMap(s=>{const n=numbers(s.path);return n.flatMap((v,i)=>i%2?[]:[[v,n[i+1]]]);});
  for (const s of view.segments.filter(s=>s.id.startsWith('exit-'))) { const [a,b]=numbers(s.path); assert.ok(ends.some(p=>Math.hypot(p[0]-a,p[1]-b)<14),s.id); }
  const [x,y,w,h]=view.viewBox;
  for (const s of buses.stops) {
    const p=map.positions[s.id];
    assert.ok(p.x>x && p.y>y && p.x<x+w && p.y<y+h,s.name);
  }
});
test('U-Bahn and S-Bahn stations touch every railway line that stops there',()=>{
  const inside=(x,y,ring)=>{let c=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const [a,b]=ring[i],[d,e]=ring[j];if((b>y)!==(e>y)&&x<(d-a)*(y-b)/(e-b)+a)c=!c;}return c;};
  const pairs=path=>{const n=numbers(path);return Array.from({length:n.length/2},(_,i)=>[n[2*i],n[2*i+1]]);};
  const tracks=map.segments.filter(s=>s.layer===undefined||s.layer>12).map(s=>[s.routeIds,pairs(s.path)]);
  for (const name of ['Quartier Belvedere','Praterkai']) {
    const stop=buses.stops.find(s=>s.name===name), rings=map.stationShapes[stop.id].path.split('Z').filter(Boolean).map(pairs);
    for (const route of buses.routes.filter(r=>r.mode==='rail'&&r.stopIds.includes(stop.id))) {
      const hit=tracks.some(([ids,line])=>ids.includes(route.id)&&line.slice(1).some(([x,y],i)=>{
        const [a,b]=line[i];return Array.from({length:201},(_,k)=>k/200).some(t=>rings.some(r=>inside(a+(x-a)*t,b+(y-b)*t,r)));
      }));
      assert.ok(hit,`${name} ${route.name}`);
    }
  }
});
