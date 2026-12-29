import vienna from "./networks/vienna.json";
import badnerBahn from "./extensions/vienna-badnerbahn.json";
import { extendNetwork, extendWithBuses, extendWithRegion, rapidNetwork } from "../domain/extensions.js";
import { landNetwork } from "../domain/lands.js";
import { withFullNames } from "../domain/names.js";
import fullNames from "./full-names.json";
import { validateNetwork } from "../domain/network.js";
const ready = (network) => validateNetwork(withFullNames(network, fullNames));
/** The first map everybody sees. All others are only fetched once somebody selects them. */
export const cityNetwork = ready(rapidNetwork(vienna, badnerBahn));
const files = {
  trams: () => import("./extensions/vienna-trams.json"),
  tramPlan: () => import("./extensions/vienna-tram-plan.json"),
  buses: () => import("./extensions/vienna-buses.json"),
  night: () => import("./extensions/vienna-night.json"),
  ostregion: () => import("./networks/ostregion.json"),
  region: () => import("./extensions/region-buses.json"),
};
const read = (...names) => Promise.all(names.map(async (name) => (await files[name]()).default));
const withTrams = (trams) => extendNetwork(vienna, trams, badnerBahn);
/** Bundesländer beyond the Ostregion, each with a railway map and a map of all buses. */
export const LANDS = { kaernten: "Kärnten", oberoesterreich: "Oberösterreich", salzburg: "Salzburg", steiermark: "Steiermark", tirol: "Tirol", vorarlberg: "Vorarlberg" };
/** These have trams as well. */
export const TRAM_LANDS = ["oberoesterreich", "steiermark", "tirol"];
const lands = import.meta.glob("./lands/*.json", { import: "default" });
const maps = {
  /** Trams as in the official network plan: one lane per line. */
  async trams() {
    const [trams, plan] = await read("trams", "tramPlan");
    return extendWithBuses(withTrams(trams), plan, "trams");
  },
  async buses() {
    const [trams, buses] = await read("trams", "buses");
    return extendWithBuses(withTrams(trams), buses);
  },
  async night() {
    return (await read("night"))[0];
  },
  async region() {
    return (await read("ostregion"))[0];
  },
  /** Every stop of the region: the bus map of Vienna with all regional buses around it. */
  async "region-buses"() {
    const [trams, buses, ostregion, region] = await read("trams", "buses", "ostregion", "region");
    return extendWithRegion(extendWithBuses(withTrams(trams), buses), ostregion, region);
  },
};
/** Name of the map for a region ("" is the Ostregion) and a pool; "" stands for `cityNetwork`. */
export function mapName(region, pool) {
  if (Object.hasOwn(LANDS, region)) return `${region}:${pool}`;
  if (!region) return pool === "buses" ? "region-buses" : "region";
  return pool === "rapid" ? "" : pool;
}
export async function loadMap(name) {
  const [land, pool] = name.split(":");
  return pool
    ? validateNetwork(landNetwork(await lands[`./lands/${land}.json`](), land, pool))
    : ready(await maps[name]());
}
