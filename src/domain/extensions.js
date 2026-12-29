/**
 * Extend a pack without changing the rapid-transit source or station identity.
 * `localRail` draws the Badner Bahn on the rapid-transit map and counts it as rail;
 * there it only has the stations of the printed plan (`stopIds`), elsewhere all.
 */
export function extendNetwork(base, extension, localRail) {
  const seen = new Set(base.stops.map((stop) => stop.id));
  for (const stop of extension.stops) {
    if (seen.has(stop.id)) throw new Error(`Duplicate extension stop: ${stop.id}`);
    seen.add(stop.id);
  }
  return {
    ...base,
    regions: base.regions.map((r) => r.id === 'at-surroundings' ? { ...r, name: 'Umland' } : r),
    extensionSource: extension.source,
    stops: [...base.stops, ...extension.stops],
    routes: [...base.routes, ...extension.routes.map((route) =>
      route.id === localRail?.routeId ? { ...route, mode: 'rail', rapidStopIds: localRail.stopIds } : route)],
    map: {
      ...base.map,
      positions: { ...base.map.positions, ...extension.map.positions, ...localRail?.positions },
      stationShapes: { ...base.map.stationShapes, ...localRail?.stationShapes },
      segments: [...base.map.segments, ...extension.map.segments, ...(localRail?.segments ?? [])],
      routePaths: { ...base.map.routePaths, ...extension.map.routePaths,
        ...(localRail && { [localRail.routeId]: localRail.segments[0].path }) },
      tramViewBox: extension.map.tramViewBox,
      combinedMap: extension.map.combinedMap,
    },
  };
}

/** The rapid-transit map alone: the Badner Bahn with its few stations there, without any tram. */
export function rapidNetwork(base, localRail) {
  const { route, stops, stopIds } = localRail;
  return extendNetwork(base, {
    stops,
    routes: [{ ...route, stopIds }],
    map: { positions: {}, segments: [], routePaths: {} },
  }, localRail);
}

/**
 * Vienna in the layout of the official network plan: a separate, dense network.
 * With the pack `vienna-tram-plan` it has all lanes of the trams but no buses.
 * Trams and buses come from the bus pack; rapid transit, water and the
 * Badner Bahn outside the city keep the geometry of the tram map.
 */
export function extendWithBuses(city, buses, id = "buses") {
  const seen = new Set(city.stops.map((stop) => stop.id));
  for (const stop of buses.stops) {
    if (seen.has(stop.id)) throw new Error(`Duplicate extension stop: ${stop.id}`);
    seen.add(stop.id);
  }
  const plan = city.map.combinedMap;
  // Stations just outside the city belong to it as soon as a city bus goes there.
  const reached = new Set(buses.routes.flatMap((route) => route.stopIds));
  const cityStops = city.stops.map((stop) =>
    !reached.has(stop.id) || stop.regionIds.includes("at-vienna")
      ? stop : { ...stop, regionIds: ["at-vienna", ...stop.regionIds] });
  const inCity = new Set(cityStops.filter((s) => s.regionIds.includes("at-vienna")).map((s) => s.id));
  const kept = plan.segments.filter((segment) =>
    ![10, 18].includes(segment.layer) && (!segment.stopIds || segment.stopIds.some((id) => !inCity.has(id))));
  return {
    ...city,
    id: `${city.id}-${id}`,
    busSource: buses.source,
    stops: [...cityStops, ...buses.stops],
    routes: [...city.routes, ...buses.routes],
    map: {
      viewBox: plan.viewBox,
      backgroundAreas: plan.backgroundAreas,
      dense: true,
      ...(buses.map.stopSize && { stopSize: buses.map.stopSize }),
      positions: { ...plan.positions, ...buses.map.positions },
      stationShapes: buses.map.stationShapes,
      segments: [...buses.map.segments, ...kept],
      routePaths: { ...plan.routePaths, ...buses.map.routePaths },
    },
  };
}

// Trains side by side in the colours of the regional rail map, S-Bahn on top.
export const LANES = { S: ["#009fdc", 19.4], REX: ["#7b8085", 19.3], CJX: ["#9a7389", 19.2], R: ["#a3b1b9", 19.1], BB: ["#2f7fc1", 19], IC: ["#7a4f9e", 19.1] };

// Town buses look like those of Vienna; regional buses (101, B1 …) are darker, as in the WienMobil app.
const TOWN_BUS = /^(\d{1,2}|\d[A-Z]|[A-D])$/;
export const REGIONAL_BUS = "#0a295d";

/**
 * The whole region on one map: Vienna keeps its bus map unchanged, around it lie
 * all stations and regional bus stops of `pack` (`scripts/build-region-map.py`).
 * Numbers in the lines point into its stops, followed by the `known` IDs.
 */
export function extendWithRegion(city, region, pack) {
  const inCity = new Set(city.stops.filter((s) => s.regionIds.includes("at-vienna")).map((s) => s.id));
  const regionIds = ["at-surroundings"];
  const stops = pack.stops.map(([name]) => ({ id: `at-ostregion:bus-stop:${name}`, name, regionIds }));
  const ids = [...stops.map((s) => s.id), ...pack.known];
  const color = "#3f6fc4";
  const buses = pack.routes.map(([name, list], i) =>
    ({ id: `at-ostregion:bus:${i}`, name, mode: "bus", color: TOWN_BUS.test(name) ? color : REGIONAL_BUS, regionIds, stopIds: list.map((k) => ids[k]) }));
  const rail = region.routes.filter((r) => r.mode === "rail");
  const railIds = new Set(rail.map((r) => r.id));
  const at = ([x, y], r) => ({ x, y, r });
  // Bus and tram lines of the city never change separately here: one path per colour.
  const merged = new Map();
  const single = [];
  for (const segment of city.map.segments) {
    if (segment.stopIds?.some((id) => !inCity.has(id))) continue;
    if (![8, 10].includes(segment.layer) || segment.dash) { single.push(segment); continue; }
    const key = `${segment.layer}-${segment.width}`;
    const same = merged.get(key);
    if (same) { same.path += segment.path; segment.routeIds.forEach((id) => same.routes.add(id)); }
    else merged.set(key, { id: `city-${key}`, path: segment.path, layer: segment.layer, width: segment.width, color: segment.color, routes: new Set(segment.routeIds) });
  }
  const busIds = buses.map((r) => r.id);
  // Trains that only run inside the city share the tracks of the S-Bahn.
  const drawn = new Set([...single.flatMap((s) => s.routeIds), ...pack.rail.flatMap((r) => r.routes)]);
  const shared = rail.map((r) => r.id).filter((id) => !drawn.has(id));
  const track = single.findIndex((s) => s.layer >= 20 && s.routeIds.some((id) => id.includes(":route:S")));
  if (shared.length) single[track] = { ...single[track], routeIds: [...single[track].routeIds, ...shared] };
  return {
    ...city,
    id: "ostregion-buses",
    regionSource: pack.source,
    stops: [...city.stops.filter((s) => inCity.has(s.id)), ...region.stops.filter((s) => pack.stations[s.id]), ...stops],
    routes: [...city.routes.filter((r) => !railIds.has(r.id)), ...rail, ...buses],
    map: {
      viewBox: pack.viewBox,
      backgroundAreas: city.map.backgroundAreas.filter((a) => !pack.replaces.includes(a.id)),
      backgroundPaths: pack.water.map((w, i) => ({ id: `water-${i}`, ...w })),
      dense: true,
      vast: true,
      exits: pack.exits.map(({ stop, to: [x, y], bus }) => ({ stopId: Number.isInteger(stop) ? ids[stop] : stop, to: { x, y }, bus })),
      positions: {
        ...Object.fromEntries([...inCity].map((id) => [id, city.map.positions[id]])),
        ...Object.fromEntries(Object.entries(pack.stations).map(([id, [x, y, r]]) => [id, at([x, y], r)])),
        ...Object.fromEntries(pack.stops.map(([, x, y], i) => [ids[i], at([x, y], 2.8)])),
      },
      stationShapes: Object.fromEntries(Object.entries(city.map.stationShapes).filter(([id]) => inCity.has(id))),
      segments: [
        ...pack.roads.map(({ town, ...road }, i) =>
          ({ id: `road-${i}`, ...road, layer: town ? 8 : 6, width: 2, color: town ? color : REGIONAL_BUS, routeIds: busIds })),
        ...[...merged.values()].map(({ routes, ...track }) => ({ ...track, routeIds: [...routes] })),
        ...pack.rail.map(({ kind, path, routes }, i) =>
          ({ id: `rail-${i}`, path, layer: LANES[kind][1], width: kind === "BB" ? 2.6 : 2.8, color: LANES[kind][0], routeIds: routes })),
        ...single,
      ],
      routePaths: { ...city.map.routePaths,
        ...Object.fromEntries([...rail, ...buses].map((r) => [r.id, city.map.routePaths[r.id] ?? "M0 0"])) },
    },
  };
}
