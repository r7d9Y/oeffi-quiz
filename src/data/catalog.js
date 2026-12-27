import vienna from "./networks/vienna.json";
import trams from "./extensions/vienna-trams.json";
import tramPlan from "./extensions/vienna-tram-plan.json";
import badnerBahn from "./extensions/vienna-badnerbahn.json";
import ostregion from "./networks/ostregion.json";
import { extendNetwork, extendWithBuses, extendWithRegion } from "../domain/extensions.js";
import { landNetwork } from "../domain/lands.js";
import { withFullNames } from "../domain/names.js";
import fullNames from "./full-names.json";
import { validateNetwork } from "../domain/network.js";
export const cityNetwork = validateNetwork(withFullNames(extendNetwork(vienna, trams, badnerBahn), fullNames));
/** Trams as in the official network plan: one lane per line. */
export const tramNetwork = validateNetwork(withFullNames(extendWithBuses(cityNetwork, tramPlan, "trams"), fullNames));
export const regionalNetwork = validateNetwork(withFullNames(ostregion, fullNames));
/** Towns of the region with their own bus network. */
export const TOWNS = {
  amstetten: "Amstetten", baden: "Baden", eisenstadt: "Eisenstadt", hollabrunn: "Hollabrunn",
  klosterneuburg: "Klosterneuburg", korneuburg: "Korneuburg", krems: "Krems", mattersburg: "Mattersburg",
  moedling: "Mödling", "st-poelten": "St. Pölten", stockerau: "Stockerau", waidhofen: "Waidhofen an der Ybbs",
  "wiener-neustadt": "Wiener Neustadt", ybbs: "Ybbs an der Donau",
};
const maps = import.meta.glob("./towns/*.json", { import: "default" });
export async function loadTown(id) {
  return validateNetwork(await maps[`./towns/${id}.json`]());
}
export async function loadNightNetwork() {
  const { default: night } = await import("./extensions/vienna-night.json");
  return validateNetwork(withFullNames(night, fullNames));
}
/** The bus map is large, so it is only fetched once somebody selects it. */
export async function loadBusNetwork() {
  const { default: buses } = await import("./extensions/vienna-buses.json");
  return validateNetwork(withFullNames(extendWithBuses(cityNetwork, buses), fullNames));
}
/** Every stop of the region: the bus map of Vienna with all regional buses around it. */
export async function loadRegionNetwork() {
  const [{ default: buses }, { default: region }] = await Promise.all([
    import("./extensions/vienna-buses.json"), import("./extensions/region-buses.json")]);
  return validateNetwork(withFullNames(extendWithRegion(extendWithBuses(cityNetwork, buses), ostregion, region), fullNames));
}
/** Bundesländer beyond the Ostregion, each with a railway map and a map of all buses. */
export const LANDS = { vorarlberg: "Vorarlberg" };
/** These have trams as well. */
export const TRAM_LANDS = ["oberoesterreich", "steiermark", "tirol"];
const lands = import.meta.glob("./lands/*.json", { import: "default" });
export async function loadLand(id, pool) {
  return validateNetwork(landNetwork(await lands[`./lands/${id}.json`](), id, pool));
}
