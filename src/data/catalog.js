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
/** The bus map is large, so it is only fetched once somebody selects it. */
export async function loadBusNetwork() {
  const { default: buses } = await import("./extensions/vienna-buses.json");
  return validateNetwork(withFullNames(extendWithBuses(cityNetwork, buses), fullNames));
}
