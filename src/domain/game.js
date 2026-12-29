export const DIFFICULTIES = Object.freeze({
  learn: {
    name: "Lernmodus",
    description: "Perfekt für das erstmalige Lernen",
    multiplier: 0,
  },
  standard: {
    name: "Standard",
    description: "Für die erste Herausforderung",
    multiplier: 1,
  },
  expert: {
    name: "Schwierig",
    description: "Ohne Farbhilfe, dafür gibt’s doppelte Punkte",
    multiplier: 2,
  },
});
/** Stations per round; 0 asks for all of them. */
export const ROUND_LENGTHS = Object.freeze([0, 10, 25, 50]);
/**
 * @param stopIds all stations of the map
 * @param length  how many of them to ask for, 0 for all
 * @param ask     the only stations to ask for, to practise mistakes
 */
export function createGame(
  stopIds,
  difficulty = "standard",
  random = Math.random,
  { length = 0, ask = stopIds } = {},
) {
  if (!DIFFICULTIES[difficulty]) throw new Error("Unknown difficulty");
  const known = [...new Set(stopIds)];
  let queue = ask === stopIds ? [...known] : known.filter((id) => ask.includes(id));
  for (let i = queue.length - 1; i > 0; i--) {
    const j = Math.floor(random() * (i + 1));
    [queue[i], queue[j]] = [queue[j], queue[i]];
  }
  if (length) queue = queue.slice(0, length);
  return {
    stopIds: known,
    queue,
    difficulty,
    index: 0,
    score: 0,
    mistakes: 0,
    attempts: 0,
    solved: [],
    skipped: [],
    missed: [],
    wrongIds: [],
    hintUsed: false,
    done: !queue.length,
  };
}
export const currentStopId = (game) =>
  game.done ? null : game.queue[game.index];
export function answer(game, stopId) {
  if (
    game.done ||
    !game.stopIds.includes(stopId) ||
    (game.solved.includes(stopId) && game.difficulty !== "expert") ||
    game.skipped.includes(stopId)
  )
    return game;
  if (stopId !== currentStopId(game)) {
    return {
      ...game,
      attempts: Math.min(3, game.attempts + 1),
      mistakes: game.mistakes + 1,
      wrongIds: [...new Set([...game.wrongIds, stopId])],
    };
  }
  const points = game.hintUsed
    ? 0
    : Math.max(0, 3 - game.attempts) * DIFFICULTIES[game.difficulty].multiplier;
  return advance({
    ...game,
    score: game.score + points,
    solved: [...game.solved, stopId],
  });
}
function advance(game) {
  const index = game.index + 1;
  const id = game.queue[game.index];
  const missed = game.attempts || game.hintUsed || game.skipped.includes(id);
  return {
    ...game,
    index,
    missed: missed ? [...game.missed, id] : game.missed,
    attempts: 0,
    wrongIds: [],
    hintUsed: false,
    done: index >= game.queue.length,
  };
}
export function skip(game) {
  return game.done
    ? game
    : advance({ ...game, skipped: [...game.skipped, currentStopId(game)] });
}
export function reveal(game) {
  return game.done ? game : { ...game, hintUsed: true };
}
