import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { validateNetwork, selectNetwork } from "../src/domain/network.js";
import {
  createGame,
  answer,
  currentStopId,
  skip,
  reveal,
} from "../src/domain/game.js";
import { readSaved, writeSaved } from "../src/domain/storage.js";
const vienna = JSON.parse(
  readFileSync(new URL("../src/data/networks/vienna.json", import.meta.url)),
);
const fixture = {
  schemaVersion: 1,
  id: "test",
  name: "Cross-border fixture",
  regions: [
    { id: "city", name: "City" },
    { id: "outside", name: "Outside" },
  ],
  stops: [
    { id: "a", name: "A", regionIds: ["city"] },
    { id: "b", name: "B", regionIds: ["city", "outside"] },
    { id: "c", name: "C", regionIds: ["outside"] },
  ],
  routes: [
    {
      id: "tram",
      name: "T",
      mode: "tram",
      color: "#aabbcc",
      regionIds: ["city"],
      stopIds: ["a", "b"],
    },
    {
      id: "bus",
      name: "B",
      mode: "bus",
      color: "#123456",
      regionIds: ["city", "outside"],
      stopIds: ["b", "c"],
    },
  ],
  map: {
    viewBox: [0, 0, 100, 100],
    positions: {
      a: { x: 10, y: 10 },
      b: { x: 20, y: 20 },
      c: { x: 30, y: 30 },
    },
    routePaths: { tram: "M10 10 L20 20", bus: "M20 20 L30 30" },
  },
};
test("all supplied Vienna routes and stops validate", () => {
  assert.equal(validateNetwork(vienna), vienna);
  assert.equal(selectNetwork(vienna).stops.length, vienna.stops.length);
});
test("shared stops are deduplicated across tram and bus routes", () => {
  validateNetwork(fixture);
  assert.equal(selectNetwork(fixture).stops.length, 3);
});
test("region filtering retains cross-border service and shared stops", () => {
  assert.deepEqual(
    selectNetwork(fixture, {
      regionIds: ["outside"],
      modes: ["bus"],
    }).stops.map((s) => s.id),
    ["b", "c"],
  );
  assert.deepEqual(
    selectNetwork(fixture, {
      regionIds: ["city"],
      routeIds: ["bus"],
    }).stops.map((s) => s.id),
    ["b"],
  );
  assert.equal(selectNetwork(fixture, { modes: ["metro"] }).stops.length, 0);
});
test("invalid packs fail early with useful errors", () => {
  const bad = structuredClone(fixture);
  bad.routes[0].stopIds.push("missing");
  assert.throws(() => validateNetwork(bad), /invalid stop references/);
  delete bad.map.positions.a;
  assert.throws(() => validateNetwork(bad), /missing map position/);
});
test("game completes exactly once and never mutates source data", () => {
  const ids = ["a", "b", "c"];
  let game = createGame(ids);
  const original = structuredClone(game);
  const next = answer(game, currentStopId(game));
  assert.deepEqual(game, original);
  game = next;
  while (!game.done) game = answer(game, currentStopId(game));
  assert.equal(game.score, 9);
  assert.equal(game.solved.length, 3);
  assert.equal(currentStopId(game), null);
  assert.equal(answer(game, "a"), game);
  assert.deepEqual(ids, ["a", "b", "c"]);
});
test("original scoring counts repeated wrong clicks and caps attempts at three", () => {
  for (const [difficulty, factor] of [
    ["standard", 1],
    ["expert", 2],
    ["learn", 0],
  ]) {
    for (let misses = 0; misses <= 5; misses++) {
      let game = createGame(["a", "b"], difficulty, () => 0.99);
      for (let n = 0; n < misses; n++) game = answer(game, "b");
      assert.equal(game.attempts, Math.min(3, misses));
      assert.equal(game.mistakes, misses);
      const scored = answer(game, "a");
      assert.equal(scored.score, Math.max(0, 3 - misses) * factor);
      assert.equal(scored.attempts, 0);
    }
  }
});
test("solved stations are ignored when visible but count as wrong in hard mode", () => {
  for (const difficulty of ["standard", "expert"]) {
    let game = answer(
      createGame(["a", "b"], difficulty, () => 0.99),
      "a",
    );
    const next = answer(game, "a");
    assert.equal(next.attempts, difficulty === "expert" ? 1 : 0);
    assert.equal(next.score, game.score);
  }
});
test("hints and skips award no points, learning awards no points", () => {
  let game = createGame(["a", "b"], "standard", () => 0.99);
  game = answer(reveal(game), "a");
  assert.equal(game.score, 0);
  game = skip(game);
  assert.equal(game.done, true);
  assert.deepEqual(game.skipped, ["b"]);
  assert.equal(answer(createGame(["a"], "learn"), "a").score, 0);
});
test("empty games, invalid selections, and duplicate IDs are safe", () => {
  assert.equal(createGame([]).done, true);
  const game = createGame(["a", "a"]);
  assert.equal(game.queue.length, 1);
  assert.equal(answer(game, "unknown"), game);
});
test("saved data tolerates denied storage, corruption, and incompatible versions", () => {
  assert.deepEqual(readSaved(undefined), { settings: {}, results: [] });
  assert.equal(writeSaved(undefined, {}), false);
  for (const value of [
    "{bad",
    '{"version":2}',
    '{"version":1,"results":[null,{}]}',
  ])
    assert.deepEqual(readSaved({ getItem: () => value }).results, []);
  let raw;
  const storage = {
    getItem: () => raw,
    setItem: (_, value) => {
      raw = value;
    },
  };
  assert.equal(
    writeSaved(storage, { settings: { mode: "bus" }, results: [] }),
    true,
  );
  assert.equal(readSaved(storage).settings.mode, "bus");
});

test("documented example is a valid pack with tram and bus beyond city limits", () => {
  const example = validateNetwork(
    JSON.parse(
      readFileSync(
        new URL("../examples/two-region-network.json", import.meta.url),
      ),
    ),
  );
  assert.deepEqual(
    selectNetwork(example, {
      modes: ["bus"],
      regionIds: ["surroundings"],
    }).stops.map((s) => s.id),
    ["demo:edge", "demo:village"],
  );
});

test("rapid transit includes subway and S-Bahn by default without duplicate stops", async () => {
  const { selectRapidNetwork } = await import("../src/domain/network.js");
  const selection = selectRapidNetwork(vienna);
  assert.equal(selection.stops.length, 139);
  const u2 = selection.routes.find((r) => r.name === "U2");
  const u2Names = u2.stopIds.map((id) => selection.stops.find((s) => s.id === id).name);
  assert.deepEqual(u2Names.slice(1, 5), ["Aspern Nord", "Hausfeldstraße", "Lina-Loos-Platz", "Aspernstraße"]);
  assert.equal(selection.routes.filter((r) => r.mode === "metro").length, 5);
  assert.equal(selection.routes.filter((r) => r.mode === "rail").length, 10);
  assert.equal(
    new Set(selection.stops.map((s) => s.id)).size,
    selection.stops.length,
  );
});

test("trams are additive and never replace the rapid transit network or add buses", async () => {
  const { selectRapidNetwork } = await import("../src/domain/network.js");
  const mixed = structuredClone(fixture);
  mixed.routes.push({ ...mixed.routes[1], id: "metro", mode: "metro" });
  assert.deepEqual(
    selectRapidNetwork(mixed).stops.map((s) => s.id),
    ["b", "c"],
  );
  const expanded = selectRapidNetwork(mixed, { includeTrams: true });
  assert.deepEqual(
    expanded.stops.map((s) => s.id),
    ["a", "b", "c"],
  );
  assert.deepEqual(
    expanded.routes.map((r) => r.id),
    ["tram", "metro"],
  );
  assert.deepEqual(
    selectRapidNetwork(mixed, {
      includeTrams: true,
      regionId: "outside",
    }).stops.map((s) => s.id),
    ["b", "c"],
  );
});

test("2025 reference contains every depicted S-Bahn service and named rail stop", () => {
  const rail = vienna.routes.filter((r) => r.mode === "rail");
  assert.deepEqual(
    rail.map((r) => r.name).sort(),
    ["S1", "S2", "S3", "S4", "S7", "S40", "S45", "S50", "S60", "S80"].sort(),
  );
  const served = new Set(rail.flatMap((r) => r.stopIds));
  const names = vienna.stops
    .filter((s) => served.has(s.id))
    .map((s) => s.name)
    .sort();
  const expected = [
    "Breitensee",
    "Liesing",
    "Weidlingau",
    "Hadersdorf",
    "Wolf in der Au",
    "Purkersdorf-Sanatorium",
    "Speising",
    "Hetzendorf",
    "Atzgersdorf",
    "Blumental",
    "Grillgasse",
    "Kledering",
    "Mannswörth",
    "Schwechat",
    "Kaiserebersdorf",
    "Zentralfriedhof",
    "Geiselbergstraße",
    "St. Marx (Vienna Biocenter)",
    "Haidestraße",
    "Praterkai",
    "Erzherzog-Karl-Straße",
    "Hirschstetten",
    "Süßenbrunn",
    "Gerasdorf",
    "Siemensstraße",
    "Nußdorf",
    "Franz-Josefs-Bahnhof",
    "Brünner Straße",
    "Jedlersdorf",
    "Strebersdorf",
    "Hernals",
    "Oberdöbling",
    "Krottenbachstraße",
    "Gersthof",
    "Traisengasse",
    "Quartier Belvedere",
    "Ottakring",
    "Heiligenstadt",
    "Spittelau",
    "Leopoldau",
    "Stadlau",
    "Simmering",
    "Handelskai",
    "Hütteldorf",
    "Bahnhof Meidling",
    "Westbahnhof",
    "Landstraße (Wien Mitte)",
    "Praterstern",
    "Aspern Nord",
    "Penzing",
    "Flughafen Wien",
    "Floridsdorf",
    "Matzleinsdorfer Platz",
    "Südtiroler Platz Hauptbahnhof",
    "Rennweg",
  ];
  assert.deepEqual(names, expected.sort());
});

test("2025 branch topology keeps airport, southern and eastern services distinct", () => {
  const stops = Object.fromEntries(vienna.stops.map((s) => [s.id, s.name]));
  const sequence = (name) =>
    vienna.routes.find((r) => r.name === name).stopIds.map((id) => stops[id]);
  assert.deepEqual(sequence("S7").slice(-7), [
    "St. Marx (Vienna Biocenter)",
    "Geiselbergstraße",
    "Zentralfriedhof",
    "Kaiserebersdorf",
    "Schwechat",
    "Mannswörth",
    "Flughafen Wien",
  ]);
  assert.ok(!sequence("S7").includes("Bahnhof Meidling"));
  assert.deepEqual(sequence("S60"), [
    "Blumental",
    "Bahnhof Meidling",
    "Südtiroler Platz Hauptbahnhof",
    "Grillgasse",
    "Kledering",
  ]);
  assert.deepEqual(sequence("S80").slice(-6), [
    "Haidestraße",
    "Praterkai",
    "Stadlau",
    "Erzherzog-Karl-Straße",
    "Hirschstetten",
    "Aspern Nord",
  ]);
  assert.deepEqual(sequence("S1").slice(0, 4), [
    "Liesing",
    "Atzgersdorf",
    "Hetzendorf",
    "Bahnhof Meidling",
  ]);
  assert.equal(sequence("S2").at(-1), "Gerasdorf");
  assert.equal(sequence("S3").at(-1), "Strebersdorf");
  assert.ok(vienna.stops.some((s) => s.name === "Lina-Loos-Platz"));
  assert.ok(!vienna.stops.some((s) => ["Tulln", "Wolfsthal"].includes(s.name)));
});

test("shared trunk is represented by shared segments and map geometry is validated", () => {
  const trunk = vienna.map.segments.find((s) => s.id === "curve-64");
  assert.equal(trunk.routeIds.length, 5);
  assert.ok(trunk.sleepers);
  assert.equal(
    Object.keys(vienna.map.stationShapes).length,
    vienna.stops.length,
  );
  const invalid = structuredClone(vienna);
  invalid.map.segments[0].routeIds = ["missing"];
  assert.throws(
    () => validateNetwork(invalid),
    /invalid track route references/,
  );
});

import { extendNetwork } from '../src/domain/extensions.js';
import { selectRapidNetwork } from '../src/domain/network.js';
const tramExtension = JSON.parse(readFileSync(new URL('../src/data/extensions/vienna-trams.json', import.meta.url)));
const expanded = extendNetwork(vienna, tramExtension);
test('Floridsdorf keeps its original interchange symbol and the 18 terminal loop is orderly', () => {
  const floridsdorf = vienna.stops.find((s) => s.name === 'Floridsdorf');
  const rapidShape = vienna.map.stationShapes[floridsdorf.id];
  const combinedShape = tramExtension.map.combinedMap.stationShapes[floridsdorf.id];
  assert.equal((rapidShape.path.match(/M/g) || []).length, 1);
  assert.equal((combinedShape.path.match(/M/g) || []).length, 1);
  const loopSegments = tramExtension.map.combinedMap.segments.filter((s) =>
    ['full-18-24', 'full-18-25', 'full-18-26'].includes(s.id),
  );
  assert.equal(loopSegments.length, 3);
  assert.deepEqual(loopSegments.map((s) => s.stopIds), [
    ['at-vienna:stop:69', 'at-vienna:tram-stop:stadionuhandelskai'],
    ['at-vienna:tram-stop:stadionuhandelskai', 'at-vienna:tram-stop:drnatterergasse'],
    ['at-vienna:tram-stop:drnatterergasse', 'at-vienna:stop:69'],
  ]);
  assert.ok(loopSegments.every((s) => s.sourceEdges.includes('reviewed-platform-corridor')));
});
test('real Vienna tram extension validates and keeps rapid transit the default', () => {
  validateNetwork(expanded);
  const rapid = selectRapidNetwork(expanded);
  const all = selectRapidNetwork(expanded, { includeTrams: true });
  assert.equal(rapid.stops.length, 139);
  assert.equal(rapid.routes.length, 15);
  assert.equal(all.stops.length, 510);
  assert.equal(all.routes.length, 45);
  assert.deepEqual(all.routes.filter(r => r.mode === 'tram').map(r => r.name).sort(),
    ['1','2','5','6','9','10','11','12','18','25','26','27','30','31','37','38','40','41','42','43','44','46','49','52','60','62','71','D','O','BB'].sort());
  assert.equal(new Set(all.stops.map(s => s.id)).size, all.stops.length);
  assert.equal(tramExtension.source.serviceDate, '20251215');
  for (const [id, point] of Object.entries(vienna.map.positions)) assert.deepEqual(expanded.map.positions[id], point);
});
test('Badner Bahn is complete across the city boundary, including the one-way Karlsplatz stop', () => {
  const bb = expanded.routes.find(r => r.name === 'BB');
  assert.equal(bb.stopIds.length, 38);
  const names = bb.stopIds.map(id => expanded.stops.find(s => s.id === id).name);
  for (const name of ['Oper/Karlsplatz','Karlsplatz','Bahnhof Meidling','Schedifkaplatz','Schöpfwerk','Inzersdorf Lokalbahn','Vösendorf-Siebenhirten','Wiener Neudorf','Traiskirchen Lokalbahn','Baden Josefsplatz']) assert.ok(names.includes(name), name);
  const city = selectRapidNetwork(expanded, { regionId: 'at-vienna', includeTrams: true });
  const outside = selectRapidNetwork(expanded, { regionId: 'at-surroundings', includeTrams: true });
  assert.ok(city.stops.some(s => s.name === 'Rodaun'));
  assert.ok(city.stops.some(s => s.name === 'Gerasdorf'));
  assert.ok(!city.stops.some(s => s.name === 'Baden Josefsplatz'));
  assert.ok(outside.stops.some(s => s.name === 'Baden Josefsplatz'));
  assert.ok(outside.stops.some(s => s.name === 'Gerasdorf'));
  assert.ok(outside.stops.some(s => s.name === 'Vösendorf-Siebenhirten'));
  assert.ok(outside.routes.some(r => r.id === bb.id));
  const vorgarten = expanded.stops.filter(s => s.name.startsWith('Vorgartenstraße'));
  assert.equal(vorgarten.length, 1);
});
test('tram and Badner Bahn questions use the original score rules and finish correctly', () => {
  const pool = selectNetwork(expanded, { modes: ['tram'] }).stops.map(s => s.id);
  let game = createGame(pool, 'standard', () => 0.99);
  game = answer(game, pool[1]);
  game = answer(game, currentStopId(game));
  assert.equal(game.score, 2);
  while (!game.done) game = answer(game, currentStopId(game));
  assert.equal(game.score, pool.length * 3 - 1);
  assert.equal(game.solved.length, pool.length);
});
