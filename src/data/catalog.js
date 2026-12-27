import vienna from "./networks/vienna.json";
import trams from "./extensions/vienna-trams.json";
import badnerBahn from "./extensions/vienna-badnerbahn.json";
import ostregion from "./networks/ostregion.json";
import { extendNetwork, extendWithBuses } from "../domain/extensions.js";
import { withFullNames } from "../domain/names.js";
import fullNames from "./full-names.json";
import { validateNetwork } from "../domain/network.js";
export const cityNetwork = validateNetwork(withFullNames(extendNetwork(vienna, trams, badnerBahn), fullNames));
export const regionalNetwork = validateNetwork(withFullNames(ostregion, fullNames));
/** Towns of the region with their own bus network. */
export const TOWNS = {
  amstetten: "Amstetten", baden: "Baden", eisenstadt: "Eisenstadt", hollabrunn: "Hollabrunn",
  klosterneuburg: "Klosterneuburg", korneuburg: "Korneuburg", krems: "Krems", mattersburg: "Mattersburg",
  moedling: "Mödling", "st-poelten": "St. Pölten", stockerau: "Stockerau", waidhofen: "Waidhofen an der Ybbs",
  "wiener-neustadt": "Wiener Neustadt", ybbs: "Ybbs an der Donau",
};
const towns = import.meta.glob("./towns/*.json", { import: "default" });
export async function loadTown(id) {
  return validateNetwork(await towns[`./towns/${id}.json`]());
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
