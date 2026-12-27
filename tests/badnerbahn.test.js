import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extendNetwork } from '../src/domain/extensions.js';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const vienna=load('networks/vienna.json'), trams=load('extensions/vienna-trams.json'), pack=load('extensions/vienna-badnerbahn.json');
const plain=extendNetwork(vienna,trams), network=extendNetwork(vienna,trams,pack), regionId='at-vienna';
const names=new Map(network.stops.map(s=>[s.id,s.name]));
const rapid=selectRapidNetwork(network,{regionId}), view=mapView(network,rapid,regionId);
const bb=rapid.routes.find(r=>r.id===pack.routeId);
const visible=bb?.stopIds.filter(id=>rapid.stops.some(s=>s.id===id)) ?? [];
const points=path=>{const v=path.match(/-?\d+(?:\.\d+)?/g).map(Number);return Array.from({length:v.length/2},(_,i)=>[v[2*i],v[2*i+1]]);};
const distance=([x,y],[a,b],[c,d])=>{const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));return Math.hypot(x-a-t*u,y-b-t*v);};

test('the Vienna rapid pool has the Badner Bahn stations of the printed plan, the tram map all',()=>{
  validateNetwork(network);
  assert.deepEqual(visible.map(id=>names.get(id)),['Karlsplatz','Matzleinsdorfer Platz','Bahnhof Meidling','Schedifkaplatz','Schöpfwerk',
    'Gutheil-Schoder-Gasse','Inzersdorf Lokalbahn','Neu Erlaa','Schönbrunner Allee','Vösendorf-Siebenhirten']);
  assert.ok(!rapid.stops.some(s=>s.name.startsWith('Baden')||s.name==='Kliebergasse'));
  const full=selectRapidNetwork(network,{regionId,includeTrams:true}).stops.map(s=>s.name);
  for (const name of ['Kliebergasse','Eichenstraße','Resselgasse','Vösendorf-Siebenhirten']) assert.ok(full.includes(name),name);
  assert.ok(!rapid.routes.some(r=>r.mode==='tram'));
});
test('it is drawn on the rapid map with a dotted exit and every stop lies on it',()=>{
  assert.equal(view.map,network.map);
  const drawn=view.segments.filter(s=>s.routeIds.includes(pack.routeId));
  assert.equal(drawn.filter(s=>s.dash).length,1);
  const line=points(drawn.find(s=>!s.dash).path);
  for (const id of visible) {
    const p=network.map.positions[id], shape=network.map.stationShapes[id];
    const d=Math.min(...line.slice(1).map((q,i)=>distance([p.x,p.y],line[i],q)));
    // Long capsules are entered above their centre.
    assert.ok(d<(shape?Math.max(shape.width,shape.height)/2-7:1),`${names.get(id)} ${d}`);
  }
});
test('its symbols keep clear of all other rapid transit stations',()=>{
  const shape=id=>network.map.stationShapes[id];
  for (const id of visible) for (const other of rapid.stops) {
    if (id===other.id) continue;
    const a=network.map.positions[id], b=network.map.positions[other.id];
    // Largest painted size: 17 units for circles, capsules grow by 18 percent.
    const half=(s,k)=>shape(s)?.interchange?shape(s)[k]*.59:shape(s)?20:14.2;
    const gap=Math.max(Math.abs(a.x-b.x)-half(id,'width')-half(other.id,'width'),Math.abs(a.y-b.y)-half(id,'height')-half(other.id,'height'));
    assert.ok(gap>0||Math.hypot(a.x-b.x,a.y-b.y)>34,`${names.get(id)} / ${other.name}`);
  }
});
test('the tram map does not change',()=>{
  assert.deepEqual(network.map.combinedMap,plain.map.combinedMap);
  const pick=n=>selectRapidNetwork(n,{regionId,includeTrams:true});
  assert.deepEqual(pick(network).stops,pick(plain).stops);
  assert.deepEqual(mapView(network,pick(network),regionId).segments,mapView(plain,pick(plain),regionId).segments);
});
