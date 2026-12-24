import { readdir, readFile } from "node:fs/promises";
import { extendNetwork } from "../src/domain/extensions.js";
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
const combined = validateNetwork(extendNetwork(vienna, trams));
console.log(`Wien mit Straßenbahnen/BB: ${combined.stops.length} stops, ${combined.routes.length} routes — valid`);
