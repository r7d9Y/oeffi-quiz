// Where railway lines leave the tram and bus map of Vienna: the end of the drawn
// track and its direction. Labels are not additional selectable stations.
const exits = [
  ['liesing', ['S1','S2','S3','S4'], 'Mödling / Wiener Neustadt', [415.4,1639.8], [0,1]],
  ['suessenbrunn', ['S1'], 'Gänserndorf / Marchegg', [2201.4,31.5], [.966,-.259]],
  ['gerasdorf', ['S2'], 'Mistelbach / Laa', [2064.9,31.5], [.5,-.866]],
  ['strebersdorf', ['S3','S4'], 'Stockerau', [1164,31.6], [-.707,-.707]],
  ['nussdorf', ['S40'], 'Tulln', [882.4,31.6], [-.707,-.707]],
  ['weidlingau', ['S50'], 'Eichgraben-Altlengbach', [32.2,787.1], [-.707,-.707]],
  ['kledering', ['S60'], 'Bruck an der Leitha', [1774.8,1639.4], [.707,.707]],
  ['blumental', ['S60'], 'Wiener Neustadt', [1359.9,1639.1], [.499,.867]],
  ['schwechat', ['S7'], 'Wolfsthal', [2039.7,1583.5], [.707,.707]],
];

export function railContinuations(selection) {
  const selected = new Set(selection.routes.map(r=>r.name));
  const segments=[], labels=[];
  for (const [id, names, destination, [x,y], [dx,dy]] of exits) {
    const routes=names.filter(name=>selected.has(name));
    if (!routes.length) continue;
    // The first dot follows the solid track, the last one stays inside the frame.
    const end={x:x+dx*77,y:y+dy*77};
    segments.push({id:'exit-'+id,path:`M${x+dx*10} ${y+dy*10} L${end.x} ${end.y}`,
      routeIds:routes.map(name=>'at-vienna:route:'+name), color:'#009ee3',
      width:6, dash:[.1,9.5], layer:22, continuation:true});
    labels.push({...end,label:routes.join('/')+' → '+destination,
      anchor:dx<0?'start':dx>0?'end':'start'});
  }
  return {segments,labels};
}
