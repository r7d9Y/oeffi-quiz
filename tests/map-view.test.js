import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { extendNetwork } from '../src/domain/extensions.js';
import { selectRapidNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
const load = name => JSON.parse(readFileSync(new URL('../src/data/'+name,import.meta.url)));
const network=extendNetwork(load('networks/vienna.json'),load('extensions/vienna-trams.json'));
const bb='at-vienna:route:BB';
test('Vienna crops the Badner Bahn to one short boundary continuation and frames the city',()=>{
  const selection=selectRapidNetwork(network,{regionId:'at-vienna',includeTrams:true});
  const city=mapView(network,selection,'at-vienna');
  const all=mapView(network,selectRapidNetwork(network,{includeTrams:true}));
  const visible=new Set(selection.stops.map(s=>s.id));
  const tails=city.segments.filter(s=>s.continuation && s.routeIds.includes(bb));
  assert.equal(tails.length,1);
  assert.equal(city.continuations[0].label,'BB → Baden');
  for(const track of city.segments.filter(s=>s.routeIds.includes(bb))) {
    assert.ok(track.stopIds.some(id=>visible.has(id)));
    if(!track.continuation) assert.ok(track.stopIds.every(id=>visible.has(id)));
  }
  const coords=tails[0].path.match(/-?\d+(?:\.\d+)?/g).map(Number);
  assert.ok(Math.hypot(coords[2]-coords[0],coords[3]-coords[1])<=55.01);
  assert.ok(all.viewBox[3]-city.viewBox[3]>700);
  assert.ok(all.segments.filter(s=>s.routeIds.includes(bb)).length>city.segments.filter(s=>s.routeIds.includes(bb)).length+10);
  assert.ok(!all.continuations.some(c=>c.label.startsWith('BB')));
});
test('regional exits are dotted exactly once in both map layouts',()=>{
  for(const includeTrams of [false,true]) {
    const selection=selectRapidNetwork(network,{regionId:'at-vienna',includeTrams});
    const view=mapView(network,selection,'at-vienna');
    const exits=view.segments.filter(s=>s.id.startsWith('exit-'));
    if (!includeTrams) {
      // The rapid-transit reference already contains its own dotted exits.
      assert.equal(exits.length,0);
      for (const name of ['S1','S2','S3','S7','S40','S50','S60'])
        assert.ok(view.segments.some(s=>s.dash && s.routeIds.includes('at-vienna:route:'+name)),name);
      continue;
    }
    assert.equal(exits.length,9);
    // Every dotted end starts where a drawn track stops.
    const drawn=view.segments.filter(s=>!s.continuation&&s.layer>=18).flatMap(s=>{const n=s.path.match(/-?\d+(?:\.\d+)?/g).map(Number);return n.flatMap((v,i)=>i%2?[]:[[v,n[i+1]]]);});
    for (const s of exits) { const [x,y]=s.path.match(/-?\d+(?:\.\d+)?/g).map(Number); assert.ok(drawn.some(p=>Math.hypot(p[0]-x,p[1]-y)<14),s.id); }
    assert.ok(exits.every(s=>s.continuation && s.dash[0]===.1));
    assert.ok(exits.some(s=>s.routeIds.includes('at-vienna:route:S7')));
    assert.ok(exits.some(s=>s.routeIds.includes('at-vienna:route:S50')));
  }
});
test('BB leaves Schedifkaplatz southwards without returning to Meidling',()=>{
  const tracks=network.map.combinedMap.segments;
  const track=tracks.find(s=>s.routeIds.includes(bb) &&
    s.stopIds?.includes('at-vienna:tram-stop:schedifkaplatz') &&
    s.stopIds.includes('at-vienna:tram-stop:schöpfwerk'));
  const points=track.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
  const station=network.map.combinedMap.positions['at-vienna:tram-stop:schedifkaplatz'];
  for(let i=1;i<points.length;i+=2) assert.ok(points[i]>=station.y-.01);
});
test('shared BB and tram tracks stay parallel with separate lanes',()=>{
  const tracks=network.map.combinedMap.segments;
  const points=s=>{
    const values=s.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
    return Array.from({length:values.length/2},(_,i)=>values.slice(i*2,i*2+2));
  };
  let checked=0;
  for(const blue of tracks.filter(s=>s.routeIds.includes(bb))) {
    const red=tracks.find(s=>!s.routeIds.includes(bb) && s.stopIds?.length===2 &&
      s.stopIds.every(id=>blue.stopIds.includes(id)));
    if(!red) continue;
    const a=points(blue),b=points(red);
    if(red.stopIds[0]!==blue.stopIds[0]) b.reverse();
    assert.equal(a.length,b.length,blue.id);
    for(let i=0;i<a.length;i++) assert.ok(Math.hypot(a[i][0]-b[i][0],a[i][1]-b[i][1])>=5.99,blue.id);
    for(let i=1;i<a.length;i++) {
      const u=[a[i][0]-a[i-1][0],a[i][1]-a[i-1][1]];
      const v=[b[i][0]-b[i-1][0],b[i][1]-b[i-1][1]];
      assert.ok(Math.abs(u[0]*v[1]-u[1]*v[0])<.15,blue.id);
    }
    checked++;
  }
  assert.ok(checked>=12);
});
test('BB-only stations lie exactly on both adjoining track endpoints',()=>{
  const map=network.map.combinedMap;
  const route=network.routes.find(r=>r.id===bb);
  for(const sid of route.stopIds) {
    if(network.routes.some(r=>r.id!==bb && r.stopIds.includes(sid))) continue;
    const position=map.positions[sid];
    const adjoining=map.segments.filter(s=>s.routeIds.includes(bb) && s.stopIds?.includes(sid));
    assert.ok(adjoining.length,sid);
    for(const segment of adjoining) {
      const coords=segment.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
      const point=segment.stopIds[0]===sid?coords.slice(0,2):coords.slice(-2);
      assert.ok(Math.hypot(point[0]-position.x,point[1]-position.y)<.002,sid+' '+segment.id);
    }
  }
});
test('turning trams off restores the original rapid-transit framing',()=>{
  const result=mapView(network,selectRapidNetwork(network,{regionId:'at-vienna'}),'at-vienna');
  assert.deepEqual(result.viewBox,network.map.viewBox);
  assert.ok(!result.segments.some(s=>s.routeIds.includes(bb)));
});
test('every tram pattern connection is present in the full-plan layout',()=>{
  const map=network.map.combinedMap;
  assert.equal(map.positions && Object.keys(map.positions).length,network.stops.length);
  const pair=(a,b)=>[a,b].sort().join('|');
  for(const route of network.routes.filter(r=>r.mode==='tram')) {
    const segments=map.segments.filter(s=>s.routeIds.includes(route.id));
    const connections=new Set(segments.map(s=>pair(...s.stopIds)));
    for(const pattern of route.patterns) {
      for(let i=1;i<pattern.stopIds.length;i++) {
        assert.ok(connections.has(pair(pattern.stopIds[i-1],pattern.stopIds[i])),route.name);
      }
    }
    assert.ok(segments.every(s=>s.sourceEdges?.length),route.name+' source provenance');
  }
});
test('line 18 includes the September 2026 extension and directional terminal loop',()=>{
  const route=network.routes.find(r=>r.name==='18');
  const names=ids=>ids.map(id=>network.stops.find(s=>s.id===id).name);
  assert.equal(route.effectiveFrom,'2026-09-05');
  assert.deepEqual(names(route.patterns[0].stopIds).slice(-9),[
    'Viehmarktgasse','Baumgasse','Schlachthausgasse','Ludwig-Koeßler-Platz',
    'Wasserwiese','Stadionbad','Ernst-Happel-Stadion','Stadion','Stadion U, Handelskai'
  ]);
  assert.deepEqual(names(route.patterns[1].stopIds).slice(0,3),[
    'Stadion U, Handelskai','Dr.-Natterer-Gasse','Stadion'
  ]);
});
test('layout switches are explicit and never mutate the rapid-only map',()=>{
  const rapid=mapView(network,selectRapidNetwork(network,{}));
  const combined=mapView(network,selectRapidNetwork(network,{includeTrams:true}));
  assert.equal(rapid.map,network.map);
  assert.equal(combined.map.segments,network.map.combinedMap.segments);
  assert.ok(combined.map.stationShapes['at-vienna:tram-stop:laurenzgasse']);
  assert.ok(!network.map.combinedMap.stationShapes['at-vienna:tram-stop:laurenzgasse']);
  assert.notDeepEqual(rapid.map.positions,combined.map.positions);
});

test('26 reaches Hausfeldstraße instead of ending above the station',()=>{
  const map=network.map.combinedMap,sid='at-vienna:stop:62';
  const track=map.segments.find(s=>s.routeIds.includes('at-vienna:route:26') && s.stopIds?.includes(sid));
  const values=track.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
  const point=track.stopIds[0]===sid?values.slice(0,2):values.slice(-2);
  assert.ok(Math.hypot(point[0]-map.positions[sid].x,point[1]-map.positions[sid].y)<.002);
});
test('FJB trams share one junction connected by the interchange symbol',()=>{
  const map=network.map.combinedMap,sid='at-vienna:stop:2025-25';
  const tracks=map.segments.filter(s=>s.stopIds?.includes(sid));
  const endpoints=tracks.map(s=>{
    const values=s.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
    return s.stopIds[0]===sid?values.slice(0,2):values.slice(-2);
  });
  assert.equal(tracks.length,6);
  assert.ok(endpoints.every(p=>Math.hypot(p[0]-endpoints[0][0],p[1]-endpoints[0][1])<.002));
  assert.equal(map.stationShapes[sid].interchange,true);
  for(const id of ['full-5-7','full-12-14','full-D-18']) {
    assert.equal(map.segments.find(s=>s.id===id).path.split(' L').length,2);
  }
});

test('Gumpendorfer Straße and Stadion keep tram platforms beside the U-Bahn stop',()=>{
  const map=network.map.combinedMap;
  const tramOnly=mapView(network,{
    stops:network.stops.filter(s=>network.routes.some(r=>r.mode==='tram'&&r.stopIds.includes(s.id))),
    routes:network.routes.filter(r=>r.mode==='tram'),
  });
  const cases=[
    ['at-vienna:stop:14','at-vienna:route:U6','at-vienna:route:6',{x:867.612,y:1010.165}],
    ['at-vienna:stop:69','at-vienna:route:U2','at-vienna:route:18',{x:1565.92,y:771.93}],
  ];
  for(const [sid,rapid,tram,tramPoint] of cases) {
    const ports=map.stationLanePorts[sid];
    assert.deepEqual(ports[tram],tramPoint);
    assert.deepEqual(ports[rapid],map.positions[sid]);
    assert.ok(Math.hypot(ports[tram].x-ports[rapid].x,ports[tram].y-ports[rapid].y)>10);
    assert.deepEqual(tramOnly.map.positions[sid],tramPoint);
    const adjacent=map.segments.filter(s=>s.routeIds.includes(tram)&&s.stopIds?.includes(sid));
    assert.ok(adjacent.length>=2);
    for(const segment of adjacent) {
      const values=segment.path.match(/-?\d+(?:\.\d+)?/g).map(Number);
      const endpoint=segment.stopIds[0]===sid?values.slice(0,2):values.slice(-2);
      assert.ok(Math.hypot(endpoint[0]-tramPoint.x,endpoint[1]-tramPoint.y)<.002);
    }
  }
});
