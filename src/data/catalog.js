import vienna from "./networks/vienna.json";
import trams from "./extensions/vienna-trams.json";
import ostregion from "./networks/ostregion.json";
import { extendNetwork } from "../domain/extensions.js";
import { validateNetwork } from "../domain/network.js";
export const cityNetwork = validateNetwork(extendNetwork(vienna, trams));
export const regionalNetwork = validateNetwork(ostregion);
