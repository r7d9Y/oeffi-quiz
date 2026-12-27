/** Transport types are metadata, never separate game implementations. */
export const MODES = Object.freeze({
  metro: "U-Bahn",
  tram: "Straßenbahn",
  bus: "Bus",
  rail: "Bahn",
  cable: "Bergbahn",
  ship: "Schiff",
});
export function validateNetwork(network) {
  const fail = (message) => {
    throw new Error(`Network ${network?.id ?? "?"}: ${message}`);
  };
  if (network?.schemaVersion !== 1 || !network.id || !network.name)
    fail("invalid metadata");
  const unique = (items, label) => {
    if (!Array.isArray(items) || !items.length) fail(`missing ${label}`);
    const ids = new Set();
    for (const item of items) {
      if (!item.id || !item.name || ids.has(item.id))
        fail(`invalid or duplicate ${label} ID`);
      ids.add(item.id);
    }
    return ids;
  };
  const regions = unique(network.regions, "regions");
  const stops = unique(network.stops, "stops");
  const routeIds = unique(network.routes, "routes");
  const checkRegions = (entity) => {
    if (
      !entity.regionIds?.length ||
      entity.regionIds.some((id) => !regions.has(id))
    )
      fail(`unknown region on ${entity.id}`);
  };
  const box = network.map?.viewBox;
  if (
    !Array.isArray(box) ||
    box.length !== 4 ||
    !box.every(Number.isFinite) ||
    box[2] <= 0 ||
    box[3] <= 0
  )
    fail("invalid viewBox");
  const tramBox = network.map.tramViewBox;
  if (tramBox && (!Array.isArray(tramBox) || tramBox.length !== 4 ||
      !tramBox.every(Number.isFinite) || tramBox[2] <= 0 || tramBox[3] <= 0))
    fail("invalid tram viewBox");
  for (const stop of network.stops) {
    checkRegions(stop);
    const point = network.map.positions?.[stop.id];
    if (!point || !Number.isFinite(point.x) || !Number.isFinite(point.y))
      fail(`missing map position: ${stop.id}`);
  }
  for (const route of network.routes) {
    checkRegions(route);
    if (!MODES[route.mode] || !/^#[0-9a-f]{6}$/i.test(route.color))
      fail(`invalid route metadata: ${route.id}`);
    if (
      !route.stopIds?.length ||
      new Set(route.stopIds).size !== route.stopIds.length ||
      route.stopIds.some((id) => !stops.has(id))
    )
      fail(`invalid stop references: ${route.id}`);
    if (
      typeof network.map.routePaths?.[route.id] !== "string" ||
      !network.map.routePaths[route.id].trim()
    )
      fail(`missing path: ${route.id}`);
  }
  for (const path of network.map.backgroundPaths ?? []) {
    if (!path.path || !Number.isFinite(path.width) || path.width <= 0)
      fail("invalid background path");
  }
  const segments = network.map.segments;
  if (segments) {
    if (!Array.isArray(segments) || !segments.length)
      fail("empty track segments");
    const ids = new Set();
    for (const segment of segments) {
      if (!segment.id || ids.has(segment.id)) fail("duplicate track segment");
      ids.add(segment.id);
      if (
        !segment.path ||
        !segment.routeIds?.length ||
        segment.routeIds.some((id) => !routeIds.has(id))
      )
        fail("invalid track route references");
      if (segment.stopIds && (segment.stopIds.length !== 2 || segment.stopIds.some(id => !stops.has(id))))
        fail("invalid segment stop references");
      if (
        !Number.isFinite(segment.width) ||
        segment.width <= 0 ||
        !/^#[0-9a-f]{6}$/i.test(segment.color)
      )
        fail("invalid track appearance");
      if (
        segment.dash &&
        (!Array.isArray(segment.dash) ||
          segment.dash.some((n) => !Number.isFinite(n) || n <= 0))
      )
        fail("invalid track dashes");
    }
    for (const route of network.routes) {
      // A line with one stop inside the region only shows where it goes on.
      if (!segments.some((s) => s.routeIds.includes(route.id)) &&
          !network.map.exits?.some((e) => e.routeIds?.includes(route.id)) &&
          !network.map.combinedMap?.segments?.some(s => s.routeIds.includes(route.id)))
        fail(`missing segments: ${route.id}`);
    }
  }
  for (const [id, shape] of Object.entries(network.map.stationShapes ?? {})) {
    if (
      !stops.has(id) ||
      !shape.path ||
      !Number.isFinite(shape.width) ||
      !Number.isFinite(shape.height) ||
      shape.width <= 0 ||
      shape.height <= 0
    )
      fail("invalid station shape");
  }
  for (const area of network.map.backgroundAreas ?? []) {
    if (!area.id || !area.path ||
      (area.fillRule && !["nonzero", "evenodd"].includes(area.fillRule)))
      fail("invalid background area");
  }
  if (network.map.combinedMap) {
    validateNetwork({ ...network, map: network.map.combinedMap });
  }
  return network;
}
/** A stop belongs to regions independently of a route, including cross-border services. */
export function selectNetwork(
  network,
  { regionIds = [], modes = [], routeIds = [] } = {},
) {
  const inRegion = (entity) =>
    !regionIds.length || entity.regionIds.some((id) => regionIds.includes(id));
  const routes = network.routes.filter(
    (route) =>
      (!modes.length || modes.includes(route.mode)) &&
      (!routeIds.length || routeIds.includes(route.id)),
  );
  const served = new Set(routes.flatMap((route) => route.stopIds));
  const stops = network.stops.filter(
    (stop) => served.has(stop.id) && inRegion(stop),
  );
  const selected = new Set(stops.map((stop) => stop.id));
  return {
    stops,
    routes: routes.filter((route) =>
      route.stopIds.some((id) => selected.has(id)),
    ),
  };
}

/** Rapid transit is always one combined pool; trams and buses are additive. */
export function selectRapidNetwork(
  network,
  { regionId = "", includeTrams = false, includeBuses = false } = {},
) {
  // Without trams the Badner Bahn only has the stations of the rapid-transit plan.
  const shown = includeTrams ? network : {
    ...network,
    routes: network.routes.map((route) => route.rapidStopIds ? { ...route, stopIds: route.rapidStopIds } : route),
  };
  return selectNetwork(shown, {
    regionIds: regionId ? [regionId] : [],
    modes: ["metro", "rail", "cable", "ship", ...(includeTrams ? ["tram"] : []), ...(includeBuses ? ["bus"] : [])],
  });
}
