/** Extend a pack without changing the rapid-transit source or station identity. */
export function extendNetwork(base, extension) {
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
    routes: [...base.routes, ...extension.routes],
    map: {
      ...base.map,
      positions: { ...base.map.positions, ...extension.map.positions },
      segments: [...base.map.segments, ...extension.map.segments],
      routePaths: { ...base.map.routePaths, ...extension.map.routePaths },
      tramViewBox: extension.map.tramViewBox,
      combinedMap: extension.map.combinedMap,
    },
  };
}
