// Destinations shown beyond the quiz area in the 2025 reference plan.
// They are labels, not additional selectable stations.
const exits = [
  ['2025-0', ['S1','S2','S3','S4'], 'Mödling / Wiener Neustadt', [0,1], [0,1]],
  ['2025-21', ['S1'], 'Gänserndorf / Marchegg', [.5,-.866], [0,-1]],
  ['2025-22', ['S2'], 'Mistelbach / Laa', [.966,-.259], [0,-1]],
  ['2025-28', ['S3','S4'], 'Stockerau', [-.707,-.707], [0,-1]],
  ['2025-24', ['S40'], 'Tulln', [-.707,-.707], [0,-1]],
  ['2025-4', ['S50'], 'Eichgraben-Altlengbach', [-.707,-.707], [-1,0]],
  ['2025-10', ['S60'], 'Bruck an der Leitha', [.707,.707], [0,1]],
  ['2025-139', ['S7'], 'Wolfsthal', [.707,.707], [0,1]],
];

export function railContinuations(map, selection, combined) {
  const visible = new Set(selection.stops.map(s=>s.id));
  const selected = new Set(selection.routes.map(r=>r.name));
  const segments=[], labels=[];
  for (const [stop, names, destination, detailed, rapid] of exits) {
    let sid='at-vienna:stop:'+stop;
    const routes=names.filter(name=>selected.has(name));
    if (!routes.length) continue;
    if (!visible.has(sid)) {
      const route=selection.routes.find(r=>r.name===routes[0]);
      sid=route?.stopIds.filter(id=>visible.has(id)).at(-1);
      if (!sid) continue;
    }
    let start=map.positions[sid];
    const direction=combined?detailed:rapid;
    // Start the dots beyond the existing solid stroke, rather than on top of it.
    let reach=0;
    for (const segment of map.segments ?? []) {
      if (!segment.routeIds.some(id=>routes.some(name=>id==='at-vienna:route:'+name))) continue;
      const coords=segment.path.match(/-?\d+(?:\.\d+)?/g)?.map(Number) ?? [];
      for (let i=0;i+1<coords.length;i+=2) {
        const dx=coords[i]-start.x,dy=coords[i+1]-start.y;
        const along=dx*direction[0]+dy*direction[1];
        const across=Math.abs(dx*direction[1]-dy*direction[0]);
        if (along>=0 && along<450 && across<(combined?8:20)) reach=Math.max(reach,along);
      }
    }
    start={x:start.x+direction[0]*reach,y:start.y+direction[1]*reach};
    const length=combined?36:45;
    const end={x:start.x+direction[0]*length,y:start.y+direction[1]*length};
    segments.push({id:'exit-'+stop,path:`M${start.x} ${start.y} L${end.x} ${end.y}`,
      routeIds:routes.map(name=>'at-vienna:route:'+name), color:'#009ee3',
      width:combined?4:10, dash:combined?[.1,12]:[.1,15], layer:22, continuation:true});
    labels.push({...end,label:routes.join('/')+' → '+destination,
      anchor:direction[0]<0?'start':direction[0]>0?'end':'start'});
  }
  return {segments,labels};
}
