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

// Stations of the regional map where trains run on beyond the region (railway
// timetable 2027): station, end of the dotted stub, colour of the track.
const regionalExits = [
  ['linz-donau-hauptbahnhof', [140.9,1127.2], '#009fdc'],   // Wels
  ['kittsee-bahnhof', [2607.4,1501.9], '#7b8085'],          // Bratislava-Petržalka
  ['nickelsdorf-bahnhof', [2582.2,1637.1], '#7b8085'],      // Hegyeshalom
  ['unterretzbach-bahnhof', [1397,347.5], '#7b8085'],       // Šatov
  ['garsten-bahnhof', [182.8,1477.6], '#7b8085'],           // Kleinreifling
  ['st-pantaleon', [317.7,1106.5], '#7b8085'],              // Mauthausen
  ['friedberg-bahnhof', [1739.2,2062.5], '#7b8085'],        // Hartberg
  ['gmund-bahnhof', [281.9,592.9], '#7b8085'],              // České Velenice
  ['bernhardsthal-bahnhof', [2395.8,352.7], '#7b8085'],     // Břeclav
  ['marchegg-bahnhof', [2477,1245], '#7b8085'],             // Bratislava
  ['mogersdorf', [1979,2022.1], '#7b8085'],                 // Szentgotthárd
  ['jennersdorf', [1868.3,2022.1], '#7b8085'],              // Fehring
  ['weyer-enns-bahnhof', [281.3,1704.5], '#a3b1b9'],        // Kleinreifling
  ['pamhagen-bahnhof', [2526.2,1871.7], '#7b8085'],         // Fertőszentmiklós
  ['semmering-bahnhof', [1033.9,2087.3], '#a3b1b9'],        // Mürzzuschlag
  ['sopron-palyaudvar', [2363.4,1915.8], '#7b8085'],        // Győr
];

/** Dotted stubs at the edge of the region; the large bus map brings its own `exits`. */
export function regionContinuations(map, selection) {
  const thin = selection.routes.some((r) => r.mode === "tram");
  const stub = (id, stopId, from, to, { gap, ...style }) => {
    const dx = to.x - from.x, dy = to.y - from.y, start = gap / (Math.hypot(dx, dy) || 1);
    return { id: `onward-${id}`, path: `M${from.x + dx * start} ${from.y + dy * start} L${to.x} ${to.y}`, ...style,
      dash: [0.1, style.width * 1.6], continuation: true,
      routeIds: selection.routes.filter((r) => r.stopIds.includes(stopId)).map((r) => r.id) };
  };
  const stubs = map.vast
    ? (map.exits ?? []).map(({ stopId, to, bus, style }, i) => stub(i, stopId, map.positions[stopId], to,
        style ? style : bus ? { color: "#0a295d", width: 2, layer: 6, gap: 6 } : { color: regionalExits.find(([id]) => stopId.endsWith(`:${id}`))[2], width: 2.8, layer: 19, gap: 9 }))
    : regionalExits.map(([id, [x, y], color]) => {
        const stopId = `at-ostregion:stop:${id}`;
        return stub(id, stopId, map.positions[stopId], { x, y }, { color, width: thin ? 3.4 : 4.7, layer: 20, gap: 11 });
      });
  return stubs.filter((s) => s.routeIds.length);
}
