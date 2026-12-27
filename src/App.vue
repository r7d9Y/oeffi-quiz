<script setup>
import { computed, ref, shallowRef, watch, onMounted } from "vue";
import TransitMap from "./components/TransitMap.vue";
import { cityNetwork, loadBusNetwork, regionalNetwork } from "./data/catalog.js";
import { selectRapidNetwork } from "./domain/network.js";
import { DIFFICULTIES } from "./domain/game.js";
import { readSaved, writeSaved } from "./domain/storage.js";
import { useQuiz } from "./composables/useQuiz.js";
let storage;
try {
  storage = window.localStorage;
} catch {
  /* Storage is optional. */
}
const saved = readSaved(storage);
// "at-vienna" restricts the quiz to the city; an empty ID is Vienna plus surroundings.
// New visitors start in the city; an explicitly saved empty ID keeps the larger area.
const regionId = ref(saved.settings.regionId === "" ? "" : "at-vienna");
// Rapid transit, plus trams, plus city buses. The buses exist for Vienna only.
const pool = ref(
  ["rapid", "trams", "buses"].includes(saved.settings.pool)
    ? saved.settings.pool
    : saved.settings.includeTrams === true ? "trams" : "rapid",
);
if (!regionId.value && pool.value === "buses") pool.value = "trams";
const busNetwork = shallowRef(null),
  loading = ref(false),
  loadFailed = ref(false);
const network = computed(() => {
  if (!regionId.value) return regionalNetwork;
  return pool.value === "buses" && busNetwork.value ? busNetwork.value : cityNetwork;
});
const difficulty = ref(
  DIFFICULTIES[saved.settings.difficulty]
    ? saved.settings.difficulty
    : "standard",
);
const draftDifficulty = ref(difficulty.value),
  draftPool = ref(pool.value);
const draftRegion = ref(regionId.value);
const REGIONS = { "at-vienna": "Wien", "": "Wien und Umland" };
const POOLS = {
  rapid: "Schnellverbindungen",
  trams: "Schnellverbindungen + Bims",
  buses: "Schnellverbindungen + Bims + Busse",
};
// City buses only exist on the Vienna map: choosing them switches to it.
const draftPools = computed(() =>
  Object.entries(POOLS).map(([id, name]) =>
    [id, id === "buses" && !draftRegion.value ? `${name} (nur Wien)` : name]),
);
watch(draftRegion, (region) => {
  if (!region && draftPool.value === "buses") draftPool.value = "trams";
});
watch(draftPool, (id) => {
  if (id === "buses" && !draftRegion.value) draftRegion.value = "at-vienna";
});
const poolDescription = computed(() => {
  const rail = draftRegion.value
    ? "U-Bahn, S-Bahn und Badner Bahn in Wien"
    : "U-Bahn, S-Bahn, Regionalzüge und Badner Bahn";
  if (draftPool.value === "rapid") return `${rail}.`;
  if (draftPool.value === "buses")
    return `${rail}, dazu alle Straßenbahnen und alle Stadtbuslinien (A und B). Sehr groß: rund 1.700 Stationen.`;
  return `${rail}, dazu alle Wiener Straßenbahnen.`;
});
const dark = ref(
  saved.settings.theme
    ? saved.settings.theme === "dark"
    : window.matchMedia("(prefers-color-scheme: dark)").matches,
);
const settingsDialog = ref(null),
  resultDialog = ref(null),
  storageFailed = ref(false);
const results = ref(saved.results);
const selection = computed(() =>
  selectRapidNetwork(network.value, {
    regionId: regionId.value,
    includeTrams: pool.value !== "rapid",
    includeBuses: pool.value === "buses",
  }),
);
function persist() {
  storageFailed.value = !writeSaved(storage, {
    settings: {
      regionId: regionId.value,
      pool: pool.value,
      difficulty: difficulty.value,
      theme: dark.value ? "dark" : "light",
    },
    results: results.value,
  });
}
watch(
  dark,
  (value) => {
    document.documentElement.classList.toggle("dark", value);
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", value ? "#1a1a1a" : "#ffffff");
    persist();
  },
  { immediate: true },
);
const {
  game,
  target,
  elapsed,
  feedback,
  award,
  start,
  choose,
  skipQuestion,
  showHint,
} = useQuiz((finished, seconds) => {
  results.value = [
    {
      id: `${Date.now()}`,
      networkName: REGIONS[regionId.value],
      difficulty: difficulty.value,
      pool: pool.value,
      score: finished.score,
      total: finished.queue.length,
      solved: finished.solved.length,
      skipped: finished.skipped.length,
      seconds,
      date: new Date().toISOString(),
    },
    ...results.value,
  ].slice(0, 20);
  persist();
  resultDialog.value.showModal();
});
const question = computed(() =>
  network.value.stops.find((s) => s.id === target.value),
);
const questionRoutes = computed(() =>
  selection.value.routes.filter((r) => r.stopIds.includes(target.value)),
);
const time = computed(
  () =>
    `${Math.floor(elapsed.value / 60)
      .toString()
      .padStart(2, "0")}:${(elapsed.value % 60).toString().padStart(2, "0")}`,
);
const progress = computed(() =>
  game.value?.queue.length
    ? (game.value.index / game.value.queue.length) * 100
    : 0,
);
function begin() {
  resultDialog.value?.close();
  start(
    selection.value.stops.map((s) => s.id),
    difficulty.value,
  );
}
function openSettings() {
  draftRegion.value = regionId.value;
  draftDifficulty.value = difficulty.value;
  draftPool.value = pool.value;
  settingsDialog.value.showModal();
}
async function loadBuses() {
  if (busNetwork.value) return true;
  loading.value = true;
  loadFailed.value = false;
  try {
    busNetwork.value = await loadBusNetwork();
  } catch {
    loadFailed.value = true;
  }
  loading.value = false;
  return !loadFailed.value;
}
async function applySettings() {
  if (loading.value) return;
  if (draftPool.value === "buses" && !(await loadBuses())) return;
  regionId.value = draftRegion.value;
  pool.value = draftPool.value;
  difficulty.value = draftDifficulty.value;
  persist();
  settingsDialog.value.close();
  begin();
}
onMounted(async () => {
  if (pool.value === "buses" && !(await loadBuses())) pool.value = "trams";
  begin();
});
</script>

<template>
  <main class="quiz-page">
    <div class="game-header">
      <div class="timer">{{ time }}</div>
      <div v-if="question" class="question" aria-live="polite">
        <span>Wo ist</span>
        <span v-if="difficulty !== 'expert'" class="question-lines"
          ><span
            v-for="route in questionRoutes"
            :key="route.id"
            class="line-badge"
            :style="{ background: route.color }"
            >{{ route.name }}</span
          ></span
        >
        <strong>{{ question.name }}?</strong>
      </div>
      <button
        v-else
        class="finished-button"
        @click="resultDialog.showModal()"
        aria-label="Ergebnis anzeigen"
      >
        ✓
      </button>
      <div class="header-actions">
        <span v-if="difficulty !== 'learn'" class="score"
          >{{ game?.score ?? 0 }} <small>Punkte</small
          ><span
            v-if="award"
            :key="award.sequence"
            class="score-award"
            aria-hidden="true"
            >+{{ award.points }}</span
          ></span
        ><button
          class="settings-button"
          @click="openSettings"
          aria-label="Einstellungen"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 7h7m4 0h5M4 17h2m4 0h10M11 4v6M6 14v6" />
          </svg>
        </button>
      </div>
    </div>
    <div
      class="progress-track"
      role="progressbar"
      aria-label="Quizfortschritt"
      :aria-valuenow="Math.round(progress)"
      aria-valuemin="0"
      aria-valuemax="100"
    >
      <div :style="{ width: `${progress}%` }"></div>
    </div>
    <TransitMap
      :network="network"
      :region-id="regionId"
      :selection="selection"
      :game="game"
      :target="target"
      @choose="choose"
    />
    <p class="sr-only" role="status">{{ feedback }}</p>
    <div v-if="game && !game.done" class="quiz-tools">
      <button
        @click="showHint"
        :disabled="game.hintUsed"
        aria-label="Hinweis anzeigen (0 Punkte für diese Station)"
      >
        Hinweis</button
      ><button @click="skipQuestion">Überspringen</button>
    </div>

    <dialog
      ref="settingsDialog"
      class="settings-dialog"
      aria-labelledby="settings-title"
      @click="
        (event) => {
          if (event.target === settingsDialog) settingsDialog.close();
        }
      "
    >
      <button
        class="close-button"
        aria-label="Einstellungen schließen"
        @click="settingsDialog.close()"
      >
        ×
      </button>
      <h2 id="settings-title">Einstellungen</h2>
      <button @click="dark = !dark">
        {{ dark ? "☀ Light Mode" : "☾ Dark Mode" }}
      </button>
      <hr />
      <fieldset>
        <legend>Schwierigkeit ändern:</legend>
        <div class="difficulty-switch">
          <label
            v-for="(level, key) in DIFFICULTIES"
            :key="key"
            :class="{ active: draftDifficulty === key }"
            :title="level.description"
            ><input
              type="radio"
              v-model="draftDifficulty"
              :value="key"
              name="difficulty"
            /><span>{{ level.name }}</span></label
          >
        </div>
        <p class="setting-description">
          {{ DIFFICULTIES[draftDifficulty].description }}
        </p>
      </fieldset>
      <p class="setting-description scoring-rules">
        Standard: 3 / 2 / 1 Punkte, abhängig von den Fehlversuchen. Schwierig: 6
        / 4 / 2 Punkte. Ab 3 Fehlversuchen wird die Station markiert und es gibt
        0 Punkte. Lernmodus ohne Wertung.
      </p>
      <hr />
      <fieldset>
        <legend>Gebiet:</legend>
        <div class="option-switch">
          <label
            v-for="(name, id) in REGIONS"
            :key="id"
            :class="{ active: draftRegion === id }"
            ><input
              type="radio"
              v-model="draftRegion"
              :value="id"
              name="region"
            /><span>{{ name }}</span></label
          >
        </div>
      </fieldset>
      <fieldset>
        <legend>Netz:</legend>
        <div class="option-switch">
          <label
            v-for="[id, name] in draftPools"
            :key="id"
            :class="{ active: draftPool === id }"
            ><input
              type="radio"
              v-model="draftPool"
              :value="id"
              name="pool"
            /><span>{{ name }}</span></label
          >
        </div>
        <p class="setting-description">{{ poolDescription }}</p>
      </fieldset>
      <hr />
      <p v-if="loadFailed" role="alert" class="setting-description">
        Die Buskarte konnte nicht geladen werden. Bitte noch einmal versuchen.
      </p>
      <button class="restart-button" :disabled="loading" @click="applySettings">
        {{
          loading ? "Buskarte wird geladen …" :
          draftDifficulty !== difficulty ||
          draftPool !== pool ||
          draftRegion !== regionId
            ? "Anwenden und Neustarten"
            : "Neustarten"
        }}
      </button>
      <details class="data-note">
        <summary>Quellen und Lizenz</summary>
        <p>
          Öffi-Quiz ist eine geänderte Version des
          <a href="https://github.com/fontainm/ubahnquiz" target="_blank" rel="noopener noreferrer">U-Bahn Quiz</a>
          von Mathias Fontain (© 2026), lizenziert unter der GNU GPL v3.
          <a href="https://github.com/r7d9Y/oeffi-quiz" target="_blank" rel="noopener noreferrer">Quellcode dieser Version</a>
          · ohne Gewähr.
        </p>
        <p>
          Haltestellen- und Fahrplandaten, bearbeitet:
          <a href="https://www.data.gv.at/katalog/dataset/wiener-linien-fahrplandaten-gtfs-wien" target="_blank" rel="noopener noreferrer">Stadt Wien – Wiener Linien und Wiener Lokalbahnen</a>
          und
          <a href="https://data.oebb.at/de/datensaetze~soll-fahrplan-gtfs~" target="_blank" rel="noopener noreferrer">ÖBB</a>,
          jeweils
          <a href="https://creativecommons.org/licenses/by/4.0/deed.de" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>.
        </p>
        <p>
          Schematische Anordnung nach Netzplänen von Wiener Linien und VOR.
          Inoffizielles Projekt, kein aktueller Fahrplan.
        </p>
      </details>
      <p v-if="storageFailed" role="status" class="setting-description">
        Dein Browser erlaubt gerade kein Speichern.
      </p>
    </dialog>
    <dialog
      ref="resultDialog"
      class="settings-dialog"
      aria-labelledby="result-title"
    >
      <button
        class="close-button"
        aria-label="Ergebnis schließen"
        @click="resultDialog.close()"
      >
        ×
      </button>
      <h2 id="result-title">Geschafft!</h2>
      <p>
        {{ game?.solved.length }} von {{ game?.queue.length }} Stationen
        gefunden.
      </p>
      <p v-if="difficulty !== 'learn'">{{ game?.score }} Punkte</p>
      <p>Zeit: {{ time }}</p>
      <button @click="begin">Neustarten</button
      ><button
        @click="
          resultDialog.close();
          openSettings();
        "
      >
        Einstellungen ändern
      </button>
    </dialog>
  </main>
</template>
