import { prune } from "./records.js";
const KEY = "transit-quiz:v1";
export function readSaved(storage) {
  try {
    const value = JSON.parse(storage.getItem(KEY));
    return {
      settings:
        value?.version === 1 &&
        value.settings &&
        typeof value.settings === "object"
          ? value.settings
          : {},
      results:
        value?.version === 1 && Array.isArray(value.results)
          ? value.results.filter(
              (r) =>
                r &&
                typeof r.id === "string" &&
                Number.isFinite(r.score) &&
                Number.isFinite(r.total),
            )
          : [],
    };
  } catch {
    return { settings: {}, results: [] };
  }
}
export function writeSaved(storage, value) {
  try {
    storage.setItem(KEY, JSON.stringify({ ...value, version: 1 }));
    return true;
  } catch {
    return false;
  }
}
/** Saves the settings only; rounds finished in another tab stay. */
export function writeSettings(storage, settings) {
  return writeSaved(storage, { settings, results: readSaved(storage).results });
}
/**
 * Adds a finished round, newest first.
 * @param known the results so far, in case the browser does not store anything
 * @returns { results, stored }
 */
export function addResult(storage, settings, result, known = []) {
  const kept = readSaved(storage).results;
  const results = prune([result, ...(kept.length ? kept : known)]);
  return { results, stored: writeSaved(storage, { settings, results }) };
}
// The round in progress. The questions are written once, the progress after every answer.
const ROUND = "transit-quiz:round:v1";
const PROGRESS = "transit-quiz:progress:v1";
const COUNTERS = ["index", "score", "mistakes", "attempts"];
const LISTS = ["skipped", "missed", "wrongIds"];
/** @param round { id, regionId, pool, practice } of a game that starts now */
export function writeRound(storage, round, game) {
  try {
    storage.removeItem(PROGRESS);
    storage.setItem(ROUND, JSON.stringify({ ...round, difficulty: game.difficulty, queue: game.queue }));
  } catch {
    clearRound(storage);
  }
}
export function writeProgress(storage, id, game, elapsed) {
  try {
    const kept = Object.fromEntries([...COUNTERS, ...LISTS, "hintUsed"].map((key) => [key, game[key]]));
    storage.setItem(PROGRESS, JSON.stringify({ ...kept, id, elapsed }));
  } catch {
    /* The round goes on, it just cannot be continued later. */
  }
}
export function clearRound(storage) {
  try {
    storage.removeItem(ROUND);
    storage.removeItem(PROGRESS);
  } catch {
    /* Storage is optional. */
  }
}
/** The saved round, or null if there is none for this map, its stations have changed or nothing was answered yet. */
export function readRound(storage, { regionId, pool, difficulty, stopIds }) {
  try {
    const round = JSON.parse(storage.getItem(ROUND)), progress = JSON.parse(storage.getItem(PROGRESS));
    if (!round || !progress || round.id !== progress.id) return null;
    if (round.regionId !== regionId || round.pool !== pool || round.difficulty !== difficulty) return null;
    const known = new Set(stopIds), { queue } = round;
    if (!Array.isArray(queue) || new Set(queue).size !== queue.length || !queue.every((id) => known.has(id))) return null;
    if (!COUNTERS.every((key) => Number.isInteger(progress[key]) && progress[key] >= 0) || !Number.isFinite(progress.elapsed)) return null;
    if (!LISTS.every((key) => Array.isArray(progress[key]) && progress[key].every((id) => known.has(id)))) return null;
    if (progress.index >= queue.length) return null;
    const { id, elapsed, ...state } = progress, skipped = new Set(state.skipped);
    return {
      round: { id, regionId, pool, practice: Boolean(round.practice) },
      elapsed: Math.max(0, elapsed),
      game: {
        ...state,
        stopIds: [...known],
        queue,
        difficulty,
        solved: queue.slice(0, state.index).filter((stop) => !skipped.has(stop)),
        hintUsed: Boolean(state.hintUsed),
        done: false,
      },
    };
  } catch {
    return null;
  }
}
