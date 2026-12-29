import { ref, computed, onUnmounted } from "vue";
import {
  createGame,
  answer,
  skip,
  reveal,
  currentStopId,
} from "../domain/game.js";
export function useQuiz(onComplete) {
  const game = ref(null);
  const elapsed = ref(0);
  const feedback = ref("");
  const award = ref(null);
  let awardTimer = null,
    awardSequence = 0;
  function clearAward() {
    clearTimeout(awardTimer);
    award.value = null;
  }
  let startedAt = 0,
    timer = null;
  const stopTimer = () => {
    clearInterval(timer);
    timer = null;
  };
  function start(ids, difficulty, options) {
    resume(createGame(ids, difficulty, Math.random, options), 0);
  }
  /** Go on with a saved game; the clock runs again from the first answer. */
  function resume(saved, seconds) {
    stopTimer();
    clearAward();
    game.value = saved;
    elapsed.value = seconds;
    feedback.value = "";
    startedAt = 0;
  }
  function startTimer() {
    if (startedAt || !game.value || game.value.done) return;
    startedAt = Date.now() - elapsed.value * 1000;
    timer = setInterval(() => {
      elapsed.value = Math.floor((Date.now() - startedAt) / 1000);
    }, 500);
  }
  function update(next) {
    const wasDone = game.value.done;
    game.value = next;
    if (next.done && !wasDone) {
      elapsed.value = Math.floor((Date.now() - startedAt) / 1000);
      stopTimer();
      onComplete(next, elapsed.value);
    }
  }
  function choose(id) {
    if (!game.value || game.value.done) return;
    const previous = game.value;
    const next = answer(previous, id);
    if (next === previous) return;
    startTimer();
    const points = next.score - previous.score;
    if (points > 0) {
      clearAward();
      award.value = { points, sequence: ++awardSequence };
      awardTimer = setTimeout(clearAward, 1600);
    }
    feedback.value =
      id === currentStopId(previous)
        ? previous.difficulty === "learn"
          ? "Richtig! Weiter zur nächsten Station."
          : `Richtig! +${points} ${points === 1 ? "Punkt" : "Punkte"}.`
        : "Noch nicht ganz. Versuch es noch einmal.";
    update(next);
  }
  function skipQuestion() {
    if (game.value) {
      startTimer();
      feedback.value = "Station übersprungen.";
      update(skip(game.value));
    }
  }
  function showHint() {
    if (game.value) {
      startTimer();
      game.value = reveal(game.value);
      feedback.value =
        "Die gesuchte Station ist markiert. Für diese Frage gibt es keine Punkte.";
    }
  }
  function close() {
    stopTimer();
    clearAward();
    game.value = null;
    feedback.value = "";
  }
  onUnmounted(() => {
    stopTimer();
    clearAward();
  });
  return {
    game,
    elapsed,
    feedback,
    award,
    start,
    resume,
    choose,
    skipQuestion,
    showHint,
    close,
    target: computed(() => game.value && currentStopId(game.value)),
  };
}
