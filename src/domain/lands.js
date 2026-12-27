import { LANES, REGIONAL_BUS } from "./extensions.js";
const TOWN_BUS = "#3f6fc4";
const TRAIN_NAMES = { IC: "RJX/IC" };
/**
 * Network of a Bundesland from `scripts/build-land.py`: `rapid` holds the railways,
 * `buses` every stop. Numbers in the lines point into the stops, followed by the stations.
 */
export function landNetwork(land, id, pool) {
  const pack = land[pool === "rapid" ? "rapid" : "buses"];
  const regionIds = [id];
  const stops = [
    ...pack.stops.map(([name]) => ({ id: `${id}:stop:${name}`, name, regionIds })),
    ...pack.stations.map(([name]) => ({ id: `${id}:station:${name}`, name, regionIds })),
  ];
  const stopIds = (list) => list.map((k) => stops[k].id);
  const trains = pack.trains.map(([name, kind, list]) =>
    ({ id: `${id}:train:${name}`, name: TRAIN_NAMES[name] ?? name, mode: "rail", color: LANES[kind][0], regionIds, stopIds: stopIds(list) }));
  const buses = pack.routes.map(([name, town, list], i) =>
    ({ id: `${id}:bus:${i}`, name, mode: "bus", color: town ? TOWN_BUS : REGIONAL_BUS, regionIds, stopIds: stopIds(list) }));
  const busIds = buses.map((r) => r.id);
  const width = pack.laneWidth;
  return {
    schemaVersion: 1,
    id: `${id}-${pool}`,
    name: land.name,
    regionSource: land.source,
    regions: [{ id, name: land.name }],
    stops,
    routes: [...trains, ...buses],
    map: {
      viewBox: pack.viewBox,
      backgroundPaths: pack.water.map((w, i) => ({ id: `water-${i}`, ...w })),
      dense: true,
      vast: true,
      exits: pack.exits.map(({ stop, to: [x, y], bus, kind }) => ({ stopId: stops[stop].id, to: { x, y },
        style: bus ? { color: REGIONAL_BUS, width: 2, layer: 6, gap: 6 } : { color: LANES[kind][0], width, layer: 19, gap: width * 3.2 } })),
      positions: Object.fromEntries([
        ...pack.stops.map(([, x, y], i) => [stops[i].id, { x, y, r: 2.8 }]),
        ...pack.stations.map(([name, x, y, r]) => [`${id}:station:${name}`, { x, y, r }]),
      ]),
      stationShapes: {},
      segments: [
        ...pack.roads.map(({ town, ...road }, i) =>
          ({ id: `road-${i}`, ...road, layer: town ? 8 : 6, width: 2, color: town ? TOWN_BUS : REGIONAL_BUS, routeIds: busIds })),
        ...pack.rail.map(({ kind, path, routes }, i) =>
          ({ id: `rail-${i}`, path, layer: LANES[kind][1], width, color: LANES[kind][0], routeIds: routes.map((name) => `${id}:train:${name}`) })),
      ],
      routePaths: Object.fromEntries([...trains, ...buses].map((r) => [r.id, "M0 0"])),
    },
  };
}
