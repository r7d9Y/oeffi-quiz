import { readdir, readFile } from "node:fs/promises";
import { extendNetwork, extendWithBuses, extendWithRegion } from "../src/domain/extensions.js";
import { landNetwork } from "../src/domain/lands.js";
import { validateNetwork } from "../src/domain/network.js";
const directory = new URL("../src/data/networks/", import.meta.url);
for (const file of await readdir(directory)) {
  if (!file.endsWith(".json")) continue;
  const network = validateNetwork(
    JSON.parse(await readFile(new URL(file, directory), "utf8")),
  );
  console.log(
    `${network.name}: ${network.stops.length} stops, ${network.routes.length} routes — valid`,
  );
}

const vienna = JSON.parse(await readFile(new URL("vienna.json", directory), "utf8"));
const trams = JSON.parse(await readFile(new URL("../src/data/extensions/vienna-trams.json", import.meta.url), "utf8"));
const badnerBahn = JSON.parse(await readFile(new URL("../src/data/extensions/vienna-badnerbahn.json", import.meta.url), "utf8"));
const combined = validateNetwork(extendNetwork(vienna, trams, badnerBahn));
console.log(`Wien mit Straßenbahnen/BB: ${combined.stops.length} stops, ${combined.routes.length} routes — valid`);
const buses = JSON.parse(await readFile(new URL("../src/data/extensions/vienna-buses.json", import.meta.url), "utf8"));
const withBuses = validateNetwork(extendWithBuses(combined, buses));
console.log(`Wien mit Straßenbahnen/BB und Stadtbussen: ${withBuses.stops.length} stops, ${withBuses.routes.length} routes — valid`);
const ostregion = JSON.parse(await readFile(new URL("ostregion.json", directory), "utf8"));
const region = JSON.parse(await readFile(new URL("../src/data/extensions/region-buses.json", import.meta.url), "utf8"));
const everything = validateNetwork(extendWithRegion(extendWithBuses(combined, buses), ostregion, region));
console.log(`Ostregion mit allen Bussen: ${everything.stops.length} stops, ${everything.routes.length} routes — valid`);
const lands = new URL("../src/data/lands/", import.meta.url);
for (const file of (await readdir(lands)).filter((name) => name.endsWith(".json"))) {
  const land = JSON.parse(await readFile(new URL(file, lands), "utf8"));
  for (const pool of ["rapid", "trams", "buses"].filter((p) => land[p])) {
    const map = validateNetwork(landNetwork(land, file.replace(".json", ""), pool));
    console.log(`${land.name}, ${pool}: ${map.stops.length} stops, ${map.routes.length} routes — valid`);
  }
}
