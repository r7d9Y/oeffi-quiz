import { DIFFICULTIES, ROUND_LENGTHS } from "./game.js";
/** From 1100 rounds on, the 100 worst are dropped, again and again. */
export const KEEP = 1000;
export const SURPLUS = 100;
/** Share of the possible points, 0 to 1. The learning mode has no points. */
export function share({ score, total, difficulty }) {
  const best = total * 3 * (DIFFICULTIES[difficulty]?.multiplier ?? 1);
  return best > 0 ? score / best : 0;
}
/** Length of a round as in the settings; 0 stands for all stations, however many the map has by now. */
export const roundLength = ({ total }) => (ROUND_LENGTHS.includes(total) ? total : 0);
/** Only rounds of the same map, difficulty and length can be compared. */
export const category = (result) =>
  [result.networkName, result.pool, result.difficulty, roundLength(result)].join("|");
const pace = ({ seconds, total }) => (Number.isFinite(seconds) && total ? seconds / total : Infinity);
const found = ({ difficulty, solved, total }) => (difficulty === "learn" && total ? (solved ?? 0) / total : 0);
/** Best first: points, in the learning mode stations found, then time. */
export function compare(a, b) {
  const slower = pace(a) - pace(b);
  return share(b) - share(a) || found(b) - found(a) || (Number.isNaN(slower) ? 0 : slower);
}
/** A round without a single point or station found is no record. */
export const counts = ({ difficulty, score, solved }) => (difficulty === "learn" ? solved : score) > 0;
/** The best round of every category, with the number of rounds played there. */
export function records(results) {
  const best = new Map();
  for (const result of results) {
    const key = category(result), known = best.get(key);
    best.set(key, {
      key,
      rounds: (known?.rounds ?? 0) + 1,
      best: known && compare(known.best, result) <= 0 ? known.best : result,
    });
  }
  return [...best.values()];
}
/** Drops the worst rounds once there are too many. Records always stay. */
export function prune(results) {
  if (results.length < KEEP + SURPLUS) return results;
  const kept = new Set(records(results).map(({ best }) => best));
  const worst = results.filter((r) => !kept.has(r)).sort(compare).slice(-(results.length - KEEP));
  const dropped = new Set(worst);
  return results.filter((r) => !dropped.has(r));
}
