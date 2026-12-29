<script setup>
import { computed, ref } from "vue";
import { DIFFICULTIES } from "../domain/game.js";
import { records, roundLength, share } from "../domain/records.js";
const props = defineProps({ results: Array, clock: Function });
const POOLS = { rapid: "Schnellverbindungen", trams: "mit Bims", buses: "mit Bussen", night: "Nachtlinien" };
const VIEWS = { best: "Je Karte", all: "Alle Runden" };
const view = ref("best"), shown = ref(50);
const day = new Intl.DateTimeFormat("de-AT", { day: "numeric", month: "numeric", year: "numeric" });
function date(result) {
  const time = Date.parse(result.date);
  return Number.isNaN(time) ? "" : day.format(time);
}
const title = (r) => [r.networkName, POOLS[r.pool]].filter(Boolean).join(" · ");
const details = (r) => [
  DIFFICULTIES[r.difficulty]?.name,
  roundLength(r) ? `${r.total} Stationen` : "alle Stationen",
].filter(Boolean).join(" · ");
const value = (r) => (r.difficulty === "learn" ? "" : `${Math.round(share(r) * 100)} %`);
const facts = (r) => [
  r.difficulty === "learn" ? "" : `${r.score} Punkte`,
  Number.isFinite(r.seconds) ? props.clock(r.seconds) : "",
].filter(Boolean).join(" · ");
const rows = computed(() =>
  view.value === "best"
    ? records(props.results)
        .sort((a, b) => title(a.best).localeCompare(title(b.best), "de") || share(b.best) - share(a.best))
        .map(({ key, best, rounds }) => ({ key, best, more: rounds === 1 ? "1 Runde" : `${rounds} Runden` }))
    : props.results.map((r) => ({ key: r.id, best: r, more: "" })),
);
</script>

<template>
  <div class="difficulty-switch record-views">
    <label v-for="(name, id) in VIEWS" :key="id" :class="{ active: view === id }"
      ><input type="radio" v-model="view" :value="id" name="record-view" /><span>{{ name }}</span></label
    >
  </div>
  <p v-if="!rows.length" class="setting-description">Noch keine Runde beendet.</p>
  <ol class="record-list">
    <li v-for="{ key, best, more } in rows.slice(0, shown)" :key="key">
      <span class="record-title">{{ title(best) }}</span>
      <strong>{{ value(best) }}</strong>
      <span class="record-details">{{ details(best) }}<br />{{ [more, date(best)].filter(Boolean).join(" · ") }}</span>
      <span class="record-details">{{ facts(best) }}</span>
    </li>
  </ol>
  <button v-if="rows.length > shown" class="record-more" @click="shown += 100">Mehr anzeigen</button>
</template>
