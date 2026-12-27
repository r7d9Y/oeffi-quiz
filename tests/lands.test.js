import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { landNetwork } from '../src/domain/lands.js';
import { selectRapidNetwork, validateNetwork } from '../src/domain/network.js';
import { mapView } from '../src/domain/mapView.js';
import { pickStop } from '../src/domain/viewport.js';
const folder = new URL('../src/data/lands/',import.meta.url);
const lines = path => path.split('M').slice(1).map(p=>p.split('L').map(q=>q.trim().split(/[ ,]+/).map(Number)));
const toLine = ([x,y],[a,b],[c,d]) => {const u=c-a,v=d-b,t=Math.max(0,Math.min(1,((x-a)*u+(y-b)*v)/(u*u+v*v||1)));return Math.hypot(x-a-t*u,y-b-t*v);};
const expected = { vorarlberg: { stations: 40, stops: 1700, exits: 4,
  names: ['Bregenz','Bregenz Hafen','Langen am Arlberg','Schruns','Dornbirn Treffpunkt an der Ach','Lech Schlosskopf','Pfänder Bergstation','Riezlern Walserschanz','Mittelberg Höfle','Damüls Kirchdorf'], gone: /^(Vaduz|Schaan|Ruggell|Buchs|Lindau|St\. Margrethen)/ } };
for (const file of readdirSync(folder).filter(n=>n.endsWith('.json'))) {
  const id = file.replace('.json',''), land = JSON.parse(readFileSync(new URL(file,folder))), want = expected[id];
  for (const pool of ['rapid','trams','buses'].filter(p=>land[p])) {
    const pack = land[pool], network = validateNetwork(landNetwork(land,id,pool)), chosen = selectRapidNetwork(network,{regionId:id,includeBuses:pool==='buses',includeTrams:true});
    const view = mapView(network,chosen,id), at = view.map.positions, all = network.stops, label = `${land.name} ${pool}`;
    const cells = new Map(), key = (x,y) => Math.floor(x/60)+','+Math.floor(y/60);
    for (const s of all) {const k=key(at[s.id].x,at[s.id].y);cells.set(k,[...(cells.get(k)??[]),s]);}
    const around = (x0,y0,x1,y1) => {const out=[];for(let i=Math.floor(x0/60)-1;i<=Math.floor(x1/60)+1;i++)for(let j=Math.floor(y0/60)-1;j<=Math.floor(y1/60)+1;j++)out.push(...(cells.get(i+','+j)??[]));return out;};
    test(`${label}: every stop is asked, has a full name, a line and a place of its own`,()=>{
      assert.equal(chosen.stops.length,all.length);
      const names=all.map(s=>s.name), served=new Set(network.routes.flatMap(r=>r.stopIds));
      assert.deepEqual(names.filter((n,i)=>names.indexOf(n)!==i),[]);
      assert.equal(new Set(pack.trains.filter(t=>/^(S|REX|CJX|R|IC)$/.test(t[1])).flatMap(t=>t[2])).size,want.stations);
      if (pool==='buses') {assert.ok(pack.stops.length>=want.stops-want.stations); for (const n of want.names) assert.ok(names.includes(n),n);}
      assert.deepEqual(names.filter(n=>want.gone.test(n)),[]);
      assert.deepEqual(names.filter(n=>/str\.|\bAbzw?\.|\bBhf\.|\bHbf\b|\bStr\.|\ba\. ?A\.|\bi\. ?M\.|\bGh\b|\b[A-Z]\.-/.test(n)),[]);
      for (const s of all) {assert.ok(served.has(s.id),s.name);const p=at[s.id];for (const t of around(p.x,p.y,p.x,p.y)) if (t!==s) assert.ok(Math.hypot(p.x-at[t.id].x,p.y-at[t.id].y)>=10,`${s.name} / ${t.name}`);}
    });
    test(`${label}: only 45° angles, no line through a stop of another line`,()=>{
      let skew=0; const hits=[];
      for (const [list,wide] of [[pack.roads,1],[pack.tracks,0]]) for (const {path,half=wide} of list) for (const line of lines(path)) {
        const ends=[line[0],line.at(-1)];
        line.slice(1).forEach((q,i)=>{const p=line[i],dx=Math.abs(q[0]-p[0]),dy=Math.abs(q[1]-p[1]);if(Math.min(dx,dy,Math.abs(dx-dy))>.35)skew++;
          for (const s of around(Math.min(p[0],q[0]),Math.min(p[1],q[1]),Math.max(p[0],q[0]),Math.max(p[1],q[1]))) {const c=at[s.id];
            if (!ends.some(e=>Math.hypot(e[0]-c.x,e[1]-c.y)<1) && toLine([c.x,c.y],p,q)<c.r+half) hits.push(s.name);}});
      }
      assert.equal(skew,0); assert.deepEqual(hits,[]);
    });
    test(`${label}: no stop lies in the water`,()=>{
      const wet=[];
      for (const w of pack.water) {const line=lines(w.path)[0]; for (const s of all) {const p=[at[s.id].x,at[s.id].y];
        if (Math.min(...line.slice(1).map((q,i)=>toLine(p,line[i],q)))<w.width/2+at[s.id].r) wet.push(s.name);
        if (w.area && line.reduce((c,q,i)=>{const o=line[(i+line.length-1)%line.length];return (q[1]>p[1])!==(o[1]>p[1])&&p[0]<(o[0]-q[0])*(p[1]-q[1])/(o[1]-q[1])+q[0]?!c:c;},false)) wet.push(s.name);}}
      assert.deepEqual(wet,[]);
    });
    test(`${label}: trains have no gaps and run on beyond the border`,()=>{
      const station=new Map(pack.stations.map(([n,x,y])=>[`${x} ${y}`,n])), holes=[];
      for (const [name,,list] of pack.trains) {
        const next=new Map(), link=(a,b)=>next.set(a,[...(next.get(a)??[]),b]);
        for (const t of pack.tracks) if (t.routes.includes(name)) {const line=lines(t.path)[0],[a,b]=[line[0],line.at(-1)].map(p=>station.get(p.join(' '))); link(a,b); link(b,a);}
        const own=list.map(k=>[...pack.stops,...pack.stations][k][0]), seen=new Set([own[0]]); for (const a of seen) for (const b of next.get(a)??[]) seen.add(b);
        for (const n of own) if (!seen.has(n)) holes.push(`${name} ${n}`);
      }
      assert.deepEqual(holes,[]);
      const onward=view.segments.filter(s=>s.continuation);
      assert.equal(onward.length,pack.exits.length); assert.equal(pack.exits.filter(e=>!e.bus&&!'FW'.includes(e.kind)).length,want.exits);
      assert.ok(onward.every(s=>s.dash&&s.routeIds.length));
    });
    test(`${label}: a click hits the stop under it`,()=>{
      for (let i=0;i<all.length;i+=pool==='buses'?13:1) assert.equal(pickStop(all,at,at[all[i].id],{radius:9,scale:2}).id,all[i].id);
    });
  }
}
