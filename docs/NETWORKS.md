# Network pack authoring

Each JSON pack has `schemaVersion: 1`, a stable `id`, a display `name`, optional `description` and `dataNote`, and these collections:

| Field                 | Meaning                                                                                                        |
| --------------------- | -------------------------------------------------------------------------------------------------------------- |
| `regions`             | `{ id, name }` entries. A region can be a city, district, or surrounding area.                                 |
| `stops`               | `{ id, name, regionIds }`. Use stable namespaced IDs, never names as identity.                                 |
| `routes`              | `{ id, name, mode, color, regionIds, stopIds }`. Modes: `metro`, `tram`, `bus`, `rail`. Colors: six-digit hex. |
| `map.viewBox`         | `[x, y, width, height]` in schematic coordinates.                                                              |
| `map.positions`       | A dictionary from stop ID to `{ x, y }`.                                                                       |
| `map.routePaths`      | A dictionary from route ID to an SVG path string.                                                              |
| `map.backgroundPaths` | Optional decorative paths with `{ id, path, width }`.                                                          |

## Add a pack

1. Copy `examples/two-region-network.json` into `src/data/networks/` under a new filename.
2. Replace the fictional stops, paths, and region names with verified data.
3. Import the file in `src/data/catalog.js`. The interface currently offers exactly two packs, `cityNetwork` and `regionalNetwork`; another pack also needs a choice in `src/App.vue`.
4. Run `npm run validate:data`, `npm test`, and `npm run build`.
5. Check the map visually and play at least one complete round.

Tram routes are added when “Schnellverbindungen + Bims” is selected. Metro and rail routes are always included. City buses are added by “Schnellverbindungen + Bims + Busse”, which exists for Vienna only; see [BUSLINIEN.md](BUSLINIEN.md). To extend Vienna, add routes/stops to its existing pack and extend its map geometry as needed.

## Shared stops and boundaries

Use one stop record when multiple lines serve the same quiz location. All route stop references use that ID. Two platforms may share a stop; distinct quiz locations need different IDs. A border stop can list multiple `regionIds`. Selecting a region includes matching stops served by the selected routes; it does not discard the entire cross-border route. Its full schematic path remains visible for context.

Empty filter arrays mean “all” in the generic `selectNetwork` domain function. The interface uses `selectRapidNetwork`: metro and rail routes together, plus tram routes when `includeTrams` and bus routes when `includeBuses` is enabled. All selected routes share one deduplicated question pool. Region filtering still applies to the combined selection.

`stopIds` is currently a membership list, **not a guaranteed travel order**. The map uses explicit SVG geometry. If future quizzes ask for the next stop, model ordered route patterns, directions and branches separately. For a GTFS importer, normalize stop/platform identity, route patterns and region assignment before generating map geometry. The Vienna tram importer (`scripts/import-vienna-trams.py`) selects the most frequent pattern per direction on a fixed service date and stores it in `routes[].patterns`. The optional `map.combinedMap` provides a separate detailed layout for the combined selection. Vienna uses reviewed source anchors and corridors rather than automatically displacing stations around the rapid-only map. `scripts/build-combined-map.py` rebuilds it from `scripts/reference/vienna-full-plan.json`. The registered pack merges the extension through `extendNetwork`; no live data request is made by the app.

## Validation limits

The validator checks IDs, references, mode/color values, numeric map positions and view box, and presence of paths. It cannot establish that an SVG path matches the real route or that stops are correctly placed. Inspect imported geometry and verify data sources manually. The renderer uses Vue text interpolation and SVG attributes; packs do not contain executable HTML.

## Optional detailed schematic geometry

`map.segments` can describe shared tracks as `{ id, path, routeIds, color, width, sleepers?, dash?, filled? }`. A segment appears when any referenced route is selected, so a shared trunk is not painted once per service. `routePaths` remains available for simpler renderers and packs. Optional `map.stationShapes` maps stop IDs to `{ path, width, height, interchange? }`, and `map.backgroundAreas` accepts filled `{ id, path, fillRule? }` areas. Without these fields the renderer falls back to route paths, circular markers and background strokes.

`map.combinedMap` is validated as a complete alternative layout, with its own positions, segments, water and station shapes. The renderer uses it whenever tram routes are selected. `map.tramViewBox` optionally supplies the larger framing needed by an additive tram network. The original `viewBox` stays in use when trams are disabled. Compound water contours use `fillRule: "evenodd"` to preserve land inside them.

The combined-map builder aligns overlapping parallel PDF strokes to shared centrelines before routing, then removes small import artifacts. Tram marker positions use the routed station ports, not the printed glyph offsets. `scripts/check-layout.py` verifies that every marker touches one of its own routes, in addition to water and collision checks. Shared routes use the same corridor graph so straightening the 30 also straightens its shared sections with the 31.

Reviewed `routeConnections` in the reference file override ambiguous platform routing at interchanges (notably BB Meidling/Schedifkaplatz and line 5 at Westbahnhof). `stationPositions` aligns shared stops along the cemetery/Leberberg corridor. Floridsdorf, Praterstern and Westbahnhof have explicit connected interchange shapes. Map continuations are non-interactive dotted strokes without destination text; BB is clipped to a short continuation in the Vienna-only selection and ends at Baden in the full selection.

`python3 scripts/align-badnerbahn.py` regenerates the shared BB/tram reference paths from a continuous city corridor, offset by three map units on either side. Stops are inserted before the offset so neighboring segments have identical joins. Run the combined-map builder afterwards. Tests verify parallel shared segments and separation of their lanes. Leopoldau uses the U1/S-Bahn junction, and Hauptbahnhof uses a compact vertical interchange between the tram and railway platforms.

Segments can carry endpoint `stopIds: [from, to]`. For the optional tram layer, these support region clipping and short boundary continuations in `src/domain/mapView.js`. Full geometry remains available for the all-regions view.

Station names come from the timetables. `src/data/full-names.json` spells out what is abbreviated there (“Bruck/Leitha” → “Bruck an der Leitha”); `withFullNames` applies it to every network, so it survives new imports. “St.” and “Dr.” stay because they are part of the official names.
