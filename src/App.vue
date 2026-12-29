<script setup>
import { computed, nextTick, ref, shallowRef, watch, onMounted } from "vue";
import TransitMap from "./components/TransitMap.vue";
import RecordList from "./components/RecordList.vue";
import { LANDS, TRAM_LANDS, cityNetwork, loadMap, mapName } from "./data/catalog.js";
import { selectRapidNetwork } from "./domain/network.js";
import { DIFFICULTIES, ROUND_LENGTHS } from "./domain/game.js";
import { addResult, clearRound, readRound, readSaved, writeProgress, writeRound, writeSettings } from "./domain/storage.js";
import { category, compare, counts, share } from "./domain/records.js";
import { useQuiz } from "./composables/useQuiz.js";
import { isOutdated, useApp } from "./composables/useApp.js";
let storage;
try {
  storage = window.localStorage;
} catch {
  /* Storage is optional. */
}
const saved = readSaved(storage);
// Vienna, the whole region (an empty ID) or another Bundesland.
const REGIONS = { "at-vienna": "Wien", "": "Ostregion", ...LANDS };
const isLand = (region) => Object.hasOwn(LANDS, region);
const AREAS = { vienna: "Wien", region: "Ostregion", land: "Bundesländer" };
// New visitors start in the city.
const regionId = ref(
  Object.hasOwn(REGIONS, saved.settings.regionId ?? "at-vienna")
    ? saved.settings.regionId ?? "at-vienna"
    : "at-vienna",
);
const POOLS = {
  rapid: "Schnellverbindungen",
  trams: "Schnellverbindungen/Bims",
  buses: "Schnellverbindungen/Bims/Busse",
  night: "Nachtlinien",
};
// Night lines only exist on the Vienna map.
const CITY_POOLS = ["night"];
// Outside the Ostregion there are the railways or everything.
const landPools = (land) => TRAM_LANDS.includes(land)
  ? { rapid: POOLS.rapid, trams: POOLS.trams, buses: POOLS.buses }
  : { rapid: POOLS.rapid, buses: "Schnellverbindungen/Busse" };
const pool = ref(
  Object.hasOwn(POOLS, saved.settings.pool ?? "")
    ? saved.settings.pool
    : saved.settings.includeTrams === true ? "trams" : "rapid",
);
if (!regionId.value && CITY_POOLS.includes(pool.value)) pool.value = "trams";
if (isLand(regionId.value) && !landPools(regionId.value)[pool.value]) pool.value = "rapid";
// Larger maps are only fetched once somebody selects them.
const loaded = shallowRef({}),
  loading = ref(false),
  loadFailed = ref(false);
const network = computed(() => loaded.value[mapName(regionId.value, pool.value)] ?? cityNetwork);
const difficulty = ref(
  DIFFICULTIES[saved.settings.difficulty]
    ? saved.settings.difficulty
    : "standard",
);
const roundLength = ref(
  ROUND_LENGTHS.includes(saved.settings.roundLength)
    ? saved.settings.roundLength
    : 0,
);
const draftLength = ref(roundLength.value);
const draftDifficulty = ref(difficulty.value),
  draftPool = ref(pool.value);
const draftRegion = ref(regionId.value);
watch(draftRegion, (region) => {
  if (!region && CITY_POOLS.includes(draftPool.value)) draftPool.value = "trams";
  if (isLand(region) && !landPools(region)[draftPool.value]) draftPool.value = "rapid";
  if (isLand(region)) lastLand.value = region;
});
const lastLand = ref(isLand(regionId.value) ? regionId.value : Object.keys(LANDS)[0]);
const draftArea = computed({
  get: () => isLand(draftRegion.value) ? "land" : draftRegion.value === "at-vienna" ? "vienna" : "region",
  set: (area) => {
    draftRegion.value = { vienna: "at-vienna", region: "", land: lastLand.value }[area];
  },
});
const draftPools = computed(() => isLand(draftRegion.value) ? Object.entries(landPools(draftRegion.value)) : Object.entries(POOLS).filter(([id]) => draftRegion.value || !CITY_POOLS.includes(id)));
const dark = ref(
  saved.settings.theme
    ? saved.settings.theme === "dark"
    : window.matchMedia("(prefers-color-scheme: dark)").matches,
);
const settingsDialog = ref(null),
  resultDialog = ref(null),
  storageFailed = ref(false);
const recordsDialog = ref(null);
const results = shallowRef(saved.results);
const selection = computed(() =>
  selectRapidNetwork(network.value, {
    regionId: regionId.value,
    includeTrams: pool.value !== "rapid",
    includeBuses: ["buses", "night"].includes(pool.value),
  }),
);
const settings = () => ({
  regionId: regionId.value,
  pool: pool.value,
  difficulty: difficulty.value,
  roundLength: roundLength.value,
  theme: dark.value ? "dark" : "light",
});
function persist() {
  storageFailed.value = !writeSettings(storage, settings());
}
// The best round before the one just finished; both are null after practising.
const finishedResult = shallowRef(null),
  recordBefore = shallowRef(null);
const isRecord = computed(() => recordBefore.value && counts(finishedResult.value) && compare(finishedResult.value, recordBefore.value) < 0);
const two = (number) => Math.floor(number).toString().padStart(2, "0");
const clock = (seconds) =>
  `${seconds < 3600 ? "" : `${Math.floor(seconds / 3600)}:`}${two((seconds % 3600) / 60)}:${two(seconds % 60)}`;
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
  resume,
  choose,
  skipQuestion,
  showHint,
} = useQuiz((finished, seconds) => {
  finishedResult.value = recordBefore.value = null;
  // Practice is not a result of its own.
  if (!round.practice) {
    const result = {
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
    };
    const added = addResult(storage, settings(), result, results.value);
    const before = added.results.filter((r) => r !== result && counts(r) && category(r) === category(result));
    finishedResult.value = result;
    recordBefore.value = before.sort(compare)[0] ?? null;
    results.value = added.results;
    storageFailed.value = !added.stored;
  }
  resultDialog.value.showModal();
});
const question = computed(() =>
  network.value.stops.find((s) => s.id === target.value),
);
const questionRoutes = computed(() =>
  selection.value.routes.filter((r) => r.stopIds.includes(target.value)),
);
const time = computed(() => clock(elapsed.value));
const progress = computed(() =>
  game.value?.queue.length
    ? (game.value.index / game.value.queue.length) * 100
    : 0,
);
// The round in progress goes on after a reload.
let round = {};
function begin(ask) {
  const stopIds = selection.value.stops.map((s) => s.id);
  resultDialog.value?.close();
  start(stopIds, difficulty.value, ask ? { ask } : { length: roundLength.value });
  round = { id: `${Date.now()}`, regionId: regionId.value, pool: pool.value, practice: Boolean(ask) };
  writeRound(storage, round, game.value);
}
function resumeOrBegin() {
  const kept = readRound(storage, {
    regionId: regionId.value,
    pool: pool.value,
    difficulty: difficulty.value,
    stopIds: selection.value.stops.map((s) => s.id),
  });
  if (!kept) return begin();
  round = kept.round;
  resume(kept.game, kept.elapsed);
}
function keepRound() {
  if (!game.value) return;
  if (game.value.done) clearRound(storage);
  else if (game.value.index || game.value.attempts || game.value.hintUsed) writeProgress(storage, round.id, game.value, elapsed.value);
}
watch(game, keepRound);
window.addEventListener("pagehide", keepRound);
const recordsOpen = ref(false);
async function showRecords() {
  results.value = [...new Map([...readSaved(storage).results, ...results.value].map((r) => [r.id, r])).values()];
  recordsOpen.value = true;
  await nextTick();
  recordsDialog.value.showModal();
}
function openSettings() {
  draftRegion.value = regionId.value;
  draftDifficulty.value = difficulty.value;
  draftPool.value = pool.value;
  draftLength.value = roundLength.value;
  settingsDialog.value.showModal();
}
// After an update the server no longer has the maps of the version that is still open.
function openMap(id) {
  return import.meta.env.DEV ? loadMap(id) : loadMap(id).catch(async (error) => {
    if (await isOutdated()) outdated = true;
    throw error;
  });
}
let outdated = false;
async function ensureMap(id) {
  if (!id || loaded.value[id]) return true;
  loading.value = true;
  loadFailed.value = false;
  try {
    const map = await openMap(id);
    loaded.value = { ...loaded.value, [id]: map };
  } catch {
    loadFailed.value = true;
  }
  loading.value = false;
  return !loadFailed.value;
}
async function applySettings() {
  if (loading.value) return;
  const available = await ensureMap(mapName(draftRegion.value, draftPool.value));
  if (!available && !outdated) return;
  regionId.value = draftRegion.value;
  pool.value = draftPool.value;
  difficulty.value = draftDifficulty.value;
  roundLength.value = draftLength.value;
  persist();
  if (outdated) return location.reload();
  settingsDialog.value.close();
  begin();
}
onMounted(async () => {
  if (!(await ensureMap(mapName(regionId.value, pool.value)))) {
    regionId.value = "at-vienna";
    pool.value = "rapid";
  }
  resumeOrBegin();
});
// A new version starts while nobody looks; the round in progress goes on.
const { canInstall, install, version } = useApp(() => {
  keepRound();
  return !game.value?.done;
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
      <div v-else-if="!game" class="question" role="status">Karte wird geladen …</div>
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
      <button @click="settingsDialog.close(); showRecords()">Bestleistungen</button>
      <button v-if="canInstall" @click="install">Als App installieren</button>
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
        <div class="difficulty-switch area-switch">
          <label
            v-for="(name, id) in AREAS"
            :key="id"
            :class="{ active: draftArea === id }"
            ><input
              type="radio"
              v-model="draftArea"
              :value="id"
              name="area"
            /><span>{{ name }}</span></label
          >
        </div>
      </fieldset>
      <fieldset v-if="draftArea === 'land'">
        <legend><label for="land">Bundesland:</label></legend>
        <select id="land" v-model="draftRegion" class="region-select">
          <option v-for="(name, id) in LANDS" :key="id" :value="id">
            {{ name }}
          </option>
        </select>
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
      </fieldset>
      <fieldset>
        <legend>Stationen pro Runde:</legend>
        <div class="difficulty-switch area-switch">
          <label
            v-for="count in ROUND_LENGTHS"
            :key="count"
            :class="{ active: draftLength === count }"
            ><input
              type="radio"
              v-model="draftLength"
              :value="count"
              name="length"
            /><span>{{ count || "Alle" }}</span></label
          >
        </div>
      </fieldset>
      <hr />
      <p v-if="loadFailed" role="alert" class="setting-description">
        Die Karte konnte nicht geladen werden. Bitte noch einmal versuchen.
      </p>
      <button class="restart-button" :disabled="loading" @click="applySettings">
        {{
          loading ? "Karte wird geladen …" :
          draftDifficulty !== difficulty ||
          draftPool !== pool ||
          draftLength !== roundLength ||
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
          Regionalbusse, bearbeitet: Datenquelle: Mobilitätsverbünde Österreich OG –
          <a href="https://data.mobilitaetsverbuende.at/" target="_blank" rel="noopener noreferrer">data.mobilitaetsverbuende.at</a>.
        </p>
        <p>
          Walserbus, Bergbahnen und Gewässer:
          <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">© OpenStreetMap-Mitwirkende</a>, ODbL.
          Schiffe ab Bregenz: Schiffsfahrplan Bodensee 2026.
        </p>
        <p>
          Schematische Anordnung nach Netzplänen von Wiener Linien und VOR.
          Inoffizielles Projekt, kein aktueller Fahrplan.
        </p>
        <p v-if="version">Version: {{ version }}</p>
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
      <p v-if="isRecord" class="new-record">Neue Bestleistung!</p>
      <p v-else-if="recordBefore">
        Bestleistung: <template v-if="difficulty !== 'learn'">{{ recordBefore.score }} Punkte<template v-if="recordBefore.total !== finishedResult.total"> ({{ Math.round(share(recordBefore) * 100) }} %)</template> in </template>{{ clock(recordBefore.seconds) }}
      </p>
      <button v-if="game?.missed.length" @click="begin(game.missed)">
        Fehler üben ({{ game.missed.length }})</button
      ><button @click="begin()">Neustarten</button
      ><button @click="resultDialog.close(); showRecords()">Bestleistungen</button
      ><button
        @click="
          resultDialog.close();
          openSettings();
        "
      >
        Einstellungen ändern
      </button>
    </dialog>
    <dialog
      ref="recordsDialog"
      class="settings-dialog records-dialog"
      aria-labelledby="records-title"
      @click="
        (event) => {
          if (event.target === recordsDialog) recordsDialog.close();
        }
      "
      @close="recordsOpen = false"
    >
      <button
        class="close-button"
        aria-label="Bestleistungen schließen"
        @click="recordsDialog.close()"
      >
        ×
      </button>
      <h2 id="records-title">Bestleistungen</h2>
      <RecordList v-if="recordsOpen" :results="results" :clock="clock" />
    </dialog>
  </main>
</template>
