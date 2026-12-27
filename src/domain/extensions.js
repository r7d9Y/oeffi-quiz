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

/**
 * Vienna with city buses: a separate network with its own dense layout.
 * Trams and buses come from the bus pack; rapid transit, water and the
 * Badner Bahn outside the city keep the geometry of the tram map.
 */
export function extendWithBuses(city, buses) {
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
    id: `${city.id}-buses`,
    busSource: buses.source,
    stops: [...cityStops, ...buses.stops],
    routes: [...city.routes, ...buses.routes],
    map: {
      viewBox: plan.viewBox,
      backgroundAreas: plan.backgroundAreas,
      dense: true,
      positions: { ...plan.positions, ...buses.map.positions },
      stationShapes: buses.map.stationShapes,
      segments: [...buses.map.segments, ...kept],
      routePaths: { ...plan.routePaths, ...buses.map.routePaths },
    },
  };
}
