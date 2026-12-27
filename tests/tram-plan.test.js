import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extendNetwork, extendWithBuses } from '../src/domain/extensions.js';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const trams = load('extensions/vienna-trams.json'), plan = load('extensions/vienna-tram-plan.json'), buses = load('extensions/vienna-buses.json');
const city = extendNetwork(load('networks/vienna.json'),trams,load('extensions/vienna-badnerbahn.json'));
const network = extendWithBuses(city,plan,'trams'), regionId = 'at-vienna';
const pool = selectRapidNetwork(network,{regionId,includeTrams:true}), view = mapView(network,pool,regionId);
const numbers = path => path.match(/-?\d+(?:\.\d+)?/g).map(Number);
const points = path => {const n=numbers(path);return Array.from({length:n.length/2},(_,i)=>[n[2*i],n[2*i+1]]);};
const distance = ([x,y],[a,b],[c,d]) => {const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));return Math.hypot(x-a-t*u,y-b-t*v);};

test('the tram map asks for the same stations as before and has no buses',()=>{
  validateNetwork(network);
  const before=selectRapidNetwork(city,{regionId,includeTrams:true});
  assert.deepEqual(new Set(pool.stops.map(s=>s.id)),new Set(before.stops.map(s=>s.id)));
  assert.ok(pool.routes.every(r=>r.mode!=='bus'));
  assert.ok(view.segments.every(s=>s.layer!==8));
});
test('all trams share one red, in the question and on the map',()=>{
  assert.deepEqual([...new Set(trams.routes.filter(r=>r.name!=='BB').map(r=>r.color))],['#d8323c']);
  assert.deepEqual([...new Set(plan.map.segments.filter(s=>s.layer===10).map(s=>s.color))],['#d8323c']);
});
test('tram lanes are those of the network plan on the bus map',()=>{
  const lanes=map=>map.segments.filter(s=>s.layer===10).map(s=>s.path);
  assert.deepEqual(lanes(plan.map),lanes(buses.map));
});
test('lines that share a street have a lane of their own',()=>{
  // 37, 38, 40, 41 and 42 towards Schottentor; the Ring at the Burgtheater.
  const across=(a,b)=>plan.map.segments.filter(s=>s.layer===10&&points(s.path).slice(1).some((q,i)=>{
    const p=points(s.path)[i], side=(o,u,v)=>(u[0]-o[0])*(v[1]-o[1])-(u[1]-o[1])*(v[0]-o[0]);
    return side(p,q,a)*side(p,q,b)<0&&side(a,b,p)*side(a,b,q)<0;
  })).length;
  assert.ok(across([1056,735],[1106,685])===5);
  assert.ok(across([1105,832],[1140,832])===4);
});
test('every tram station touches a drawn line',()=>{
  const lines=view.segments.map(s=>points(s.path)), {positions,stationShapes}=network.map;
  const off=pool.stops.filter(({id})=>{
    const p=positions[id], q=stationShapes[id], reach=q?Math.hypot(q.width,q.height)/2+1:3.2;
    return !lines.some(l=>l.length>1?l.slice(1).some((b,i)=>distance([p.x,p.y],l[i],b)<reach):false);
  });
  assert.deepEqual(off.map(s=>s.name),[]);
});
