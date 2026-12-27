import { railContinuations, regionContinuations } from './continuations.js';
/** Region-aware track geometry: keep a short continuation at the boundary. */
export function mapView(network, selection, regionId = '') {
  const routes = new Set(selection.routes.map(r => r.id));
  const trams = selection.routes.some(r => r.mode === 'tram');
  let map = trams && network.map.combinedMap ? network.map.combinedMap : network.map;
  let segments = map.segments?.filter(s => s.routeIds.some(id => routes.has(id))) ??
    selection.routes.map(r => ({id:r.id,path:map.routePaths[r.id],color:r.color,
      width:map.regional ? (r.mode === 'rail' ? 9 : 8) : (r.mode === 'rail' ? 14 : 17)}));
  // Next to the thin trams, rail lines are only slightly wider.
  if (map.regional && trams) segments = segments.map(s =>
    s.layer >= 22 ? {...s,width:4.2} : s.layer >= 20 ? {...s,width:3.4} : s);
  // Use only visible lane ports for station markers. When both parallel
  // services are enabled, one capsule spans their ports; with one lane the
  // marker and its click/tooltip position sit directly on that lane.
  if (map.stationLanePorts) {
    const positions={...map.positions}, stationShapes={...map.stationShapes};
    for (const [sid, lanePorts] of Object.entries(map.stationLanePorts)) {
      const ports=Object.entries(lanePorts).filter(([rid])=>routes.has(rid)).map(([,p])=>p)
        .filter((p,i,all)=>all.findIndex(q=>Math.hypot(p.x-q.x,p.y-q.y)<.01)===i);
      if (!ports.length) continue;
      const a=ports[0],b=ports.at(-1),length=Math.hypot(b.x-a.x,b.y-a.y);
      positions[sid]={x:(a.x+b.x)/2,y:(a.y+b.y)/2};
      delete stationShapes[sid];
      if (length>.01) {
        const r=3.7,nx=-(b.y-a.y)/length*r,ny=(b.x-a.x)/length*r;
        stationShapes[sid]={interchange:true,width:Math.abs(b.x-a.x)+2*r,height:Math.abs(b.y-a.y)+2*r,
          path:`M${a.x+nx} ${a.y+ny} L${b.x+nx} ${b.y+ny} A${r} ${r} 0 0 0 ${b.x-nx} ${b.y-ny} L${a.x-nx} ${a.y-ny} A${r} ${r} 0 0 0 ${a.x+nx} ${a.y+ny} Z`};
      }
    }
    map={...map,positions,stationShapes};
  }
  let viewBox = trams ? map.tramViewBox ?? map.viewBox : map.viewBox;
  const continuations = [];
  if (regionId && trams) {
    const visible = new Set(selection.stops.map(s => s.id));
    segments = segments.flatMap(segment => {
      if (!segment.stopIds) return [segment];
      const [a,b] = segment.stopIds;
      if (visible.has(a) && visible.has(b)) return [segment];
      if (!visible.has(a) && !visible.has(b)) return [];
      const from = map.positions[visible.has(a) ? a : b];
      const to = map.positions[visible.has(a) ? b : a];
      const length = Math.hypot(to.x-from.x, to.y-from.y);
      const local = segment.routeIds.includes('at-vienna:route:BB');
      const ratio = local ? 55 / length : Math.min(0.7, 55 / length);
      // The Vienna plans let the Badner Bahn run on straight south.
      const end = local && regionId === 'at-vienna' ? {x:from.x,y:from.y+55} :
        {x:from.x+(to.x-from.x)*ratio,y:from.y+(to.y-from.y)*ratio};
      if (local)
        continuations.push({...end, label: regionId === 'at-vienna' ? 'BB → Baden' : 'BB → Wien'});
      return [{...segment,id:segment.id+'-continuation',path:`M${from.x} ${from.y} L${end.x} ${end.y}`,dash:[.1,local ? 7 : 10],continuation:true}];
    });
    // Frame the selected stations, not the hidden rural continuation.
    const points = selection.stops.map(s => map.positions[s.id]).concat(continuations);
    if (points.length) {
      const left=Math.min(...points.map(p=>p.x))-85, top=Math.min(...points.map(p=>p.y))-85;
      viewBox=[left,top,Math.max(...points.map(p=>p.x))-left+140,Math.max(...points.map(p=>p.y))-top+110];
    }
  }
  // The rapid-transit reference already draws its own dotted exits.
  const rail = trams && !map.regional && !map.vast ? railContinuations(selection) : {segments:[],labels:[]};
  segments = segments.concat(rail.segments, !regionId && (map.regional || map.vast) ? regionContinuations(map, selection) : []);
  continuations.push(...rail.labels);
  if (trams) {
    const [x,y,w,h]=viewBox;
    const left=Math.min(x,...continuations.map(p=>p.x-25));
    const top=Math.min(y,...continuations.map(p=>p.y-25));
    viewBox=[left,top,Math.max(x+w,...continuations.map(p=>p.x+25))-left,
      Math.max(y+h,...continuations.map(p=>p.y+25))-top];
  }
  return {map,segments,viewBox,continuations};
}
