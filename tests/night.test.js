import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
import { pickStop } from '../src/domain/viewport.js';
const network = JSON.parse(readFileSync(new URL('../src/data/extensions/vienna-night.json',import.meta.url)));
const regionId = 'at-vienna', {map} = network, name = new Map(network.stops.map(s=>[s.id,s.name]));
const pool = selectRapidNetwork(network,{regionId,includeTrams:true,includeBuses:true});
const spots = id => [map.positions[id],...(map.positions[id].also ?? [])];
const pairs = path => {const n=path.match(/-?\d+(?:\.\d+)?/g).map(Number);return Array.from({length:n.length/2},(_,i)=>[n[2*i],n[2*i+1]]);};
const toSegment = (x,y,[a,b],[c,d]) => {const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));return Math.hypot(x-a-t*u,y-b-t*v);};
const near = (id,line) => {
  const points=[...spots(id).map(p=>[p.x,p.y]),...(map.stationShapes[id]?pairs(map.stationShapes[id].path):[])];
  return Math.min(...points.flatMap(([x,y])=>line.slice(1).map((q,i)=>toSegment(x,y,line[i],q))));
};

test('the night map has all N lines, the U-Bahn, the S-Bahn of the plan and the Badner Bahn',()=>{
  validateNetwork(network);
  const lines=network.routes.map(r=>r.name);
  assert.equal(lines.filter(n=>/^N\d+$/.test(n)).length,32);
  assert.deepEqual(lines.filter(n=>!/^N/.test(n)).sort(),['BB','S1','S2','S3','S45','S7','S80','U1','U2','U3','U4','U6']);
  assert.equal(pool.routes.length,lines.length);
  assert.equal(pool.stops.length,network.stops.length);
});
test('night stops have unique names and can all be tapped',()=>{
  const names=network.stops.map(s=>s.name);
  assert.deepEqual(names.filter((n,i)=>names.indexOf(n)!==i),[]);
  const wrong=pool.stops.filter(s=>spots(s.id).some(p=>pickStop(pool.stops,map.positions,p,{radius:6,scale:2.3})?.id!==s.id));
  assert.deepEqual(wrong.map(s=>s.name),[]);
});
test('every night stop touches a stroke of its kind for each of its lines',()=>{
  const kind=r=>r.mode==='bus'?s=>s.layer<=8:r.name==='BB'?s=>s.layer===12:s=>s.layer===20&&(r.name[0]==='U'?s.color===map.segments.find(x=>x.layer===20&&x.routeIds.length===1&&x.routeIds[0]===r.id)?.color:true);
  const drawn=map.segments.map(s=>[s,pairs(s.path)]), off=[];
  for (const r of network.routes) {
    const own=drawn.filter(([s])=>kind(r)(s)).map(([,l])=>l);
    for (const id of r.stopIds) if (Math.min(...own.map(l=>near(id,l)))>4) off.push(`${name.get(id)} not on ${r.name}`);
  }
  assert.deepEqual(off,[]);
});
test('no closure is drawn: the S-Bahn trunk line keeps all its stations',()=>{
  const s1=network.routes.find(r=>r.name==='S1').stopIds.map(id=>name.get(id));
  for (const stop of ['Quartier Belvedere','Rennweg','Matzleinsdorfer Platz']) assert.ok(s1.includes(stop),stop);
  assert.ok(map.segments.every(s=>s.color!=='#636362'));
  const view=mapView(network,pool,regionId);
  assert.ok(view.map.dense&&view.segments.length===map.segments.length);
});
