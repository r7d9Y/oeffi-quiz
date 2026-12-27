import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const towns = readdirSync(new URL('../src/data/towns/',import.meta.url)).map(f=>f.replace('.json',''));
const maps = towns.map(id=>[id,load(`towns/${id}.json`),id]);
const pairs = path => {const n=path.match(/-?\d+(?:\.\d+)?/g).map(Number);return Array.from({length:n.length/2},(_,i)=>[n[2*i],n[2*i+1]]);};
const distance = ([x,y],[a,b],[c,d]) => {const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));return Math.hypot(x-a-t*u,y-b-t*v);};
const toPath = (p,line) => Math.min(...line.slice(1).map((q,i)=>distance(p,line[i],q)));

test('every town in the settings has a map and the other way round',()=>{
  const catalog=readFileSync(new URL('../src/data/catalog.js',import.meta.url),'utf8');
  const listed=[...catalog.match(/TOWNS = \{([^}]*)\}/)[1].matchAll(/"?([a-z-]+)"?: "/g)].map(m=>m[1]);
  assert.deepEqual(listed.sort(),[...towns].sort());
});
for (const [title,network,region] of maps) test(`${title}: complete, unambiguous and cleanly drawn`,()=>{
  validateNetwork(network);
  const pool=selectRapidNetwork(network,{regionId:region,includeTrams:true,includeBuses:true}), view=mapView(network,pool,region);
  assert.equal(pool.stops.length,network.stops.length);
  assert.equal(new Set(pool.stops.map(s=>s.name)).size,pool.stops.length);
  const {positions,stationShapes,stopRadius,backgroundPaths}=network.map, name=new Map(network.stops.map(s=>[s.id,s.name]));
  const half=(id,k)=>stationShapes[id]?stationShapes[id][k]/2:stopRadius;
  const lines=view.segments.map(s=>[s,pairs(s.path)]);
  const problems=[];
  for (const route of network.routes) for (const id of route.stopIds) {
    const p=[positions[id].x,positions[id].y], reach=Math.hypot(half(id,'width'),half(id,'height'));
    if (!lines.some(([s,l])=>s.routeIds.includes(route.id)&&toPath(p,l)<reach)) problems.push(`${name.get(id)} not on ${route.name}`);
  }
  const ids=network.stops.map(s=>s.id);
  ids.forEach((a,i)=>ids.slice(0,i).forEach(b=>{
    const dx=Math.abs(positions[a].x-positions[b].x)-half(a,'width')-half(b,'width'), dy=Math.abs(positions[a].y-positions[b].y)-half(a,'height')-half(b,'height');
    if (dx<0&&dy<0&&Math.hypot(positions[a].x-positions[b].x,positions[a].y-positions[b].y)<2*stopRadius+1) problems.push(`${name.get(a)} covers ${name.get(b)}`);
  }));
  // Large interchanges must not run into each other.
  const inside=([x,y],ring)=>{let c=false;for(let i=0,j=ring.length-1;i<ring.length;j=i++){const [a,b]=ring[i],[d,e]=ring[j];if((b>y)!==(e>y)&&x<(d-a)*(y-b)/(e-b)+a)c=!c;}return c;};
  const outline=new Map(ids.filter(id=>stationShapes[id]&&!stationShapes[id].path.includes('a')).map(id=>[id,[...stationShapes[id].path.matchAll(/(?:[ML]|1 )(-?[\d.]+) (-?[\d.]+)(?= L| A| Z|$)/g)].map(m=>[+m[1],+m[2]])]));
  for (const [a,ring] of outline) for (const b of ids) if (a!==b) {
    const corners=outline.get(b)??[[positions[b].x,positions[b].y]];
    if (corners.some(p=>inside(p,ring))) problems.push(`${name.get(a)} overlaps ${name.get(b)}`);
  }
  for (const id of ids) {
    const p=[positions[id].x,positions[id].y];
    for (const water of backgroundPaths) if (toPath(p,pairs(water.path))<water.width/2) problems.push(`${name.get(id)} in water`);
    // Trains never run through a bus stop that is not theirs.
    for (const [s,l] of lines) if (s.width===6&&!s.routeIds.some(r=>network.routes.find(x=>x.id===r).stopIds.includes(id))&&!s.stopIds?.includes(id)&&toPath(p,l)<stopRadius+2) problems.push(`${name.get(id)} on a foreign railway`);
  }
  assert.deepEqual([...new Set(problems)],[]);
});
test('towns show their trains',()=>{
  const names=id=>maps.find(m=>m[0]===id)[1].routes.map(r=>r.name);
  for (const [id,network] of maps) assert.ok(network.routes.some(r=>r.mode==='rail'),id);
  assert.ok(names('baden').includes('BB')&&names('st-poelten').includes('S40')&&names('st-poelten').includes('13'));
});
test('the Rudolfsbahn goes on from Waidhofen to Upper Austria',()=>{
  const {map,routes}=maps.find(m=>m[0]==='waidhofen')[1];
  const ends=map.segments.filter(s=>s.continuation).filter(s=>s.routeIds.includes(routes.find(r=>r.name==='R5').id));
  assert.equal(ends.length,2);
});
test('every railway that goes on beyond a town ends in dots',()=>{
  for (const [id,{map}] of maps) {
    const {exits}=JSON.parse(readFileSync(new URL(`../scripts/reference/schematic/${id}.json`,import.meta.url))).rail;
    const ends=map.segments.filter(s=>s.continuation), [x,y,w,h]=map.viewBox;
    assert.ok(exits.length>1,id); assert.equal(ends.length,exits.length,id);
    for (const s of ends) {
      const n=s.path.match(/-?\d+(?:\.\d+)?/g).map(Number), long=Math.hypot(n.at(-2)-n[0],n.at(-1)-n[1]);
      assert.ok(s.dash&&long>=45&&long>=.05*Math.max(w,h),`${id}: ${s.id} too short to see`);
      assert.ok(n.at(-2)>x&&n.at(-2)<x+w&&n.at(-1)>y&&n.at(-1)<y+h,`${id}: ${s.id} outside`);
    }
  }
});
