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
const expected = {
  steiermark: { stations: 210, stops: 6850, exits: 11,
  names: ['Graz Hauptbahnhof','Weststeiermark','Murau','Bruck an der Mur','Reith Ort (Paldau)','Reith Ort (Sölk)','Lannach Bahnhofstraße','Graz Schloßbergbahn Bergstation','St. Kathrein am Offenegg Zisler Kapelle'], gone: /^(Tamsweg|Radstadt|Friesach(?! bei Peggau)|Šentilj|Spielfeld Tarifpunkt|Güssing)/ },
  vorarlberg: { stations: 40, stops: 1700, exits: 4,
  names: ['Bregenz','Bregenz Hafen','Langen am Arlberg','Schruns','Dornbirn Treffpunkt an der Ach','Lech Schlosskopf','Pfänder Bergstation','Riezlern Walserschanz','Mittelberg Höfle','Damüls Kirchdorf'], gone: /^(Vaduz|Schaan|Ruggell|Buchs|Lindau|St\. Margrethen)/ },
  kaernten: { stations: 97, stops: 2800, exits: 7,
  names: ['Klagenfurt Hauptbahnhof','Villach Hauptbahnhof','Klagenfurt Heiligengeistplatz','St. Veit an der Glan','St. Paul im Lavanttal','Feistritz an der Drau Ortsmitte','Thörl-Maglern','Maria Luggau Ort','Pöckstein-Zwischenwässern','Klagenfurt Schiffsanlegestelle'], gone: /^(Lienz|Nikolsdorf|Tarvisio|Jesenice|Maribor|Weststeiermark|Neumarkt|Bad Gastein|Böckstein|Mikro ÖV|SEV|TP )/ },
  oberoesterreich: { stations: 272, stops: 4700, exits: 13,
  names: ['Linz Hauptbahnhof','Linz Rudolfstraße','Linz Bergbahnhof/Talstation','Linz Urfahr','Leonding','Vorchdorf Lindacher Straße Bahnhaltestelle','Attersee','Gmunden Rathausplatz','Mondsee Busterminal (Franz-Kreutzberger-Straße)','Maria Neustift Ortsmitte','Wels Hauptbahnhof','Linz Pöstlingberg'], gone: /^(Passau|Salzburg|Straßwalchen Bahnhof|St\. Valentin|TP )/ },
  tirol: { stations: 110, stops: 3500, exits: 9, names: ['Innsbruck Hauptbahnhof','Reutte in Tirol','Lienz','Kals am Großglockner Lucknerhaus','St. Anton am Arlberg','Hopfgarten in Defereggen Gemeindeamt','Mayrhofen','Wörgl Franz Grillparzer-Straße/Skaterpark'], gone: /^(Mittenwald|Garmisch|Brennero|Mittersill|Leogang|Lofer|Füssen|TP )/ },
  salzburg: { stations: 129, stops: 2300, exits: 8,
  names: ['Salzburg Hauptbahnhof','Krimml','Lintsching','Böckstein','Tamsweg','St. Martin am Tennengebirge Ortsmitte','St. Martin bei Lofer Abzweigung Ort','Salzburg Fanny-von-Lehnert-Straße','Mühlbach Ortsmitte','Mühlbach am Hochkönig Ortsmitte','Strobl Hotel Seethurn'], gone: /^(Freilassing|Bad Reichenhall|Bad Ischl|Mondsee|Hochfilzen|Schladming|Bischofswiesen)/ } };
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
      assert.deepEqual(names.filter(n=>/str\.|\bAbzw?\.|\bBhf\.|\bHbf\b|\bStr\.|\ba\. ?A\.|\bi\. ?M\.|\bGh\b|(?<!-)\b[A-Z]\.-/.test(n)),[]);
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
        // A line may leave the Land and come back (REX1 at St. Valentin): then every part has to run on beyond the border.
        const parts=[seen]; for (const n of own) if (!parts.some(p=>p.has(n))) {const part=new Set([n]); for (const a of part) for (const b of next.get(a)??[]) part.add(b); parts.push(part);}
        const leaves=part=>pack.exits.some(e=>!e.bus&&e.lines.includes(name.split('|').at(-1))&&part.has([...pack.stops,...pack.stations][e.stop][0]));
        const main=parts.reduce((a,b)=>b.size>a.size?b:a); // the longest part may also begin and end here
        for (const part of parts) if (part!==main && !leaves(part)) holes.push(`${name} ${[...part].join(', ')}`);
      }
      assert.deepEqual(holes,[]);
      const onward=view.segments.filter(s=>s.continuation);
      assert.equal(onward.length,pack.exits.length); assert.equal(pack.exits.filter(e=>/^(S|REX|CJX|R|IC)$/.test(e.kind)).length,want.exits);
      assert.ok(onward.every(s=>s.dash&&s.routeIds.length));
    });
    test(`${label}: a click hits the stop under it`,()=>{
      for (let i=0;i<all.length;i+=pool==='buses'?13:1) assert.equal(pickStop(all,at,at[all[i].id],{radius:9,scale:2}).id,all[i].id);
    });
  }
}
test('Traunseetram, Pöstlingbergbahn and Museumstramway are trams: red on the tram and bus map, not on the railway map',()=>{
  for (const [id,name,count] of [['oberoesterreich','Traunseetram',27],['oberoesterreich','Pöstlingbergbahn',15],['steiermark','Museumstramway',5]]) {
    const land = JSON.parse(readFileSync(new URL(id+'.json',folder)));
    assert.ok(!landNetwork(land,id,'rapid').routes.some(r=>r.name===name),name);
    for (const pool of ['trams','buses']) {
      const {routes,map} = landNetwork(land,id,pool), line = routes.find(r=>r.name===name), other = routes.find(r=>r.mode==='tram'&&r.name==='1');
      assert.equal(line.mode,'tram',name); assert.equal(line.color,other.color); assert.equal(line.stopIds.length,count);
      const own = map.segments.filter(s=>s.routeIds.includes(line.id)); assert.ok(own.length); assert.ok(own.every(s=>s.color===line.color));
    }
  }
});
