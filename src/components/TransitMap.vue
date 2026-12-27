<script setup>
import { computed, ref, shallowRef, watch, watchEffect, onMounted, onUnmounted } from "vue";
import { mapView } from "../domain/mapView.js";
import { clampView, fitScale, homeView, moveView, pickStop } from "../domain/viewport.js";
const props = defineProps({
  regionId: String,
  network: Object,
  selection: Object,
  game: Object,
  target: String,
});
const emit = defineEmits(["choose"]);
const svg = ref(null),
  hovered = ref(null);
const presentation = computed(() => mapView(props.network, props.selection, props.regionId));
const activeMap = computed(() => presentation.value.map);
const base = computed(() => presentation.value.viewBox);
const viewport = shallowRef({ width: 1200, height: 800 });
const view = shallowRef({ x: 0, y: 0, zoom: 1 });
const maxZoom = computed(() => activeMap.value.vast ? 120 : (activeMap.value.regional || activeMap.value.dense ? 30 : 12));
const liveScale = computed(() => fitScale(base.value, viewport.value) * view.value.zoom);
// Symbol sizes and labels follow only once a gesture has ended. While fingers
// move, just the viewBox changes, so hundreds of stations need no re-render.
const mapScale = ref(1);
const narrow = computed(() => Math.min(viewport.value.width, viewport.value.height) < 500);
let settleTimer = null;
function settle(delay = 0) {
  clearTimeout(settleTimer);
  if (delay) settleTimer = setTimeout(settle, delay);
  else {
    mapScale.value = liveScale.value;
    if (activeMap.value.vast) reframe(0.4);
  }
}
// The map of the whole region has over 10,000 stops: only what lies in this
// frame around the visible part is drawn, and only close up as single symbols.
const frame = shallowRef([-Infinity, -Infinity, Infinity, Infinity]);
function visibleBox() {
  const w = viewport.value.width / liveScale.value / 2, h = viewport.value.height / liveScale.value / 2;
  return [view.value.x - w, view.value.y - h, view.value.x + w, view.value.y + h];
}
function reframe(margin) {
  const [x0, y0, x1, y1] = visibleBox(), dx = (x1 - x0) * margin, dy = (y1 - y0) * margin;
  frame.value = [x0 - dx, y0 - dy, x1 + dx, y1 + dy];
}
const meets = ([a, b, c, d]) => {
  const [x0, y0, x1, y1] = frame.value;
  return a < x1 && c > x0 && b < y1 && d > y0;
};
// Centre of the underground network, the most useful part to start with.
const focus = computed(() => {
  const rail = props.selection.routes.filter((route) => /^U\d/.test(route.name));
  const points = [...new Set(rail.flatMap((route) => route.stopIds))]
    .map((id) => activeMap.value.positions[id]).filter(Boolean);
  return points.length
    ? { x: points.reduce((sum, p) => sum + p.x, 0) / points.length }
    : null;
});
let untouched = true;
function home() {
  stopAnimation();
  untouched = true;
  hovered.value = null;
  view.value = homeView(base.value, viewport.value, focus.value);
  settle();
}
function showAll() {
  stopAnimation();
  untouched = false;
  hovered.value = null;
  view.value = { x: base.value[0] + base.value[2] / 2, y: base.value[1] + base.value[3] / 2, zoom: 1 };
  settle();
}
function measure({ width, height }) {
  if (!width || !height) return;
  viewport.value = { width, height };
  if (untouched) home();
  else {
    view.value = clampView(view.value, base.value, viewport.value, maxZoom.value);
    settle();
  }
}
let resizeObserver;
onMounted(() => {
  measure(svg.value.getBoundingClientRect());
  resizeObserver = new ResizeObserver(([entry]) => measure(entry.contentRect));
  resizeObserver.observe(svg.value);
});
onUnmounted(() => {
  resizeObserver?.disconnect();
  clearTimeout(settleTimer);
  stopAnimation();
});
watchEffect(() => {
  const { x, y } = view.value;
  const w = viewport.value.width / liveScale.value,
    h = viewport.value.height / liveScale.value;
  svg.value?.setAttribute("viewBox", `${x - w / 2} ${y - h / 2} ${w} ${h}`);
}, { flush: "post" });
watch(view, () => {
  if (!activeMap.value.vast) return;
  const now = visibleBox(), had = frame.value;
  if (now[0] < had[0] || now[1] < had[1] || now[2] > had[2] || now[3] > had[3]) reframe(0.4);
});
watch([base, () => props.network.id], home);
const railStops = computed(() => new Set(
  props.selection.routes.filter((route) => route.mode !== "tram").flatMap((route) => route.stopIds),
));
function markerRadius(id) {
  if (activeMap.value.positions[id].r) return activeMap.value.positions[id].r;
  if (activeMap.value.stopRadius) return activeMap.value.stopRadius;
  // The regional plan is dense: symbols keep the size of the printed plan.
  if (activeMap.value.regional) return railStops.value.has(id) ? 5.2 : 2.7;
  if (activeMap.value.stopSize) return Math.min(4.4, Math.max(activeMap.value.stopSize, 2.6 / mapScale.value));
  if (activeMap.value.dense) return 2.3;
  if (activeMap.value.symbolScale)
    return Math.min(19, Math.max(4.5, (narrow.value ? 3 : 4.5) / mapScale.value));
  const radius = activeMap.value.stationShapes?.[id] ? 17 : 8;
  // Keep painted symbols inside the clearances reserved by the layout.
  return Math.min(activeMap.value.stationShapes?.[id] ? 19 : 20, Math.max(radius, (narrow.value ? 3.5 : 5) / mapScale.value));
}
// A click counts for the nearest station within this distance; fingers get more room.
function hitRadius() {
  const units = activeMap.value.stopRadius ? 14 : activeMap.value.regional ? 12 : activeMap.value.dense ? 6 : activeMap.value.symbolScale ? 8 : 36;
  return Math.max(units, (finger ? 24 : 18) / liveScale.value);
}
function interchangeTransform(id) {
  const p = activeMap.value.positions[id];
  return `translate(${p.x} ${p.y}) scale(${activeMap.value.stopRadius || activeMap.value.symbolScale || activeMap.value.regional || activeMap.value.dense ? 1 : 1.18}) translate(${-p.x} ${-p.y})`;
}
let animation = null;
function stopAnimation() {
  cancelAnimationFrame(animation);
  animation = null;
}
function animateTo(target) {
  stopAnimation();
  untouched = false;
  const from = view.value,
    to = clampView(target, base.value, viewport.value, maxZoom.value);
  const duration = matchMedia("(prefers-reduced-motion: reduce)").matches ? 0 : 280;
  const start = performance.now();
  const step = (now) => {
    const t = duration ? Math.min(1, Math.max(0, now - start) / duration) : 1;
    const eased = 1 - (1 - t) ** 3;
    view.value = {
      x: from.x + (to.x - from.x) * eased,
      y: from.y + (to.y - from.y) * eased,
      zoom: from.zoom * (to.zoom / from.zoom) ** eased,
    };
    if (t < 1) animation = requestAnimationFrame(step);
    else settle();
  };
  animation = requestAnimationFrame(step);
}
/** Pixels from the centre of the map area. */
function fromCentre(event) {
  const rect = svg.value.getBoundingClientRect();
  return {
    x: event.clientX - rect.left - rect.width / 2,
    y: event.clientY - rect.top - rect.height / 2,
  };
}
function moved(start, from, to, factor) {
  return moveView(start, from, to, factor, base.value, viewport.value, maxZoom.value);
}
function zoomBy(factor, event) {
  stopAnimation();
  untouched = false;
  const point = event ? fromCentre(event) : { x: 0, y: 0 };
  view.value = moved(view.value, point, point, factor);
  settle(event ? 120 : 0);
}
// One finger or the mouse moves the map, two fingers move and zoom it.
const pointers = new Map();
let gesture = null,
  dragged = false,
  finger = false;
function grip() {
  const [a, b] = [...pointers.values()];
  return b
    ? { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2, spread: Math.max(20, Math.hypot(a.x - b.x, a.y - b.y)) }
    : { ...a, spread: null };
}
function beginGesture() {
  gesture = pointers.size ? { ...grip(), view: view.value } : null;
}
function down(event) {
  if (event.pointerType === "mouse" && event.button !== 0) return;
  if (event.isPrimary) {
    pointers.clear();
    dragged = false;
  }
  if (pointers.size === 2) return;
  stopAnimation();
  finger = event.pointerType !== "mouse";
  pointers.set(event.pointerId, fromCentre(event));
  if (pointers.size === 2) {
    dragged = true;
    hovered.value = null;
    for (const id of pointers.keys()) svg.value.setPointerCapture(id);
  }
  beginGesture();
}
function move(event) {
  if (!gesture || !pointers.has(event.pointerId)) return;
  pointers.set(event.pointerId, fromCentre(event));
  const now = grip();
  if (!dragged) {
    if (Math.hypot(now.x - gesture.x, now.y - gesture.y) <= (finger ? 10 : 6)) return;
    dragged = true;
    hovered.value = null;
    svg.value.setPointerCapture(event.pointerId);
  }
  untouched = false;
  view.value = moved(gesture.view, gesture, now, now.spread ? now.spread / gesture.spread : 1);
}
function up(event) {
  if (!pointers.delete(event.pointerId)) return;
  beginGesture();
  if (!gesture && dragged) settle();
}
function tap(event) {
  if (dragged) return;
  const at = fromCentre(event);
  // Too far away to tell stops apart: a click brings this place closer.
  if (activeMap.value.vast && liveScale.value < 0.5) {
    animateTo(moved(view.value, at, { x: at.x / 3, y: at.y / 3 }, Math.min(6, 0.9 / liveScale.value)));
    return;
  }
  const picked = pickStop(props.selection.stops, activeMap.value.positions, {
    x: view.value.x + at.x / liveScale.value,
    y: view.value.y + at.y / liveScale.value,
  }, {
    radius: hitRadius(),
    scale: liveScale.value,
    direct: event.target.closest?.(".map-stop")?.dataset.stopId,
    finger,
  });
  if (!picked) return;
  // Stations too close together for a finger: zoom in instead of guessing.
  if (picked.zoom && view.value.zoom < maxZoom.value * 0.99)
    animateTo(moved(view.value, at, { x: at.x / 3, y: at.y / 3 }, picked.zoom));
  else emit("choose", picked.id);
}
const expert = computed(
  () => props.game?.difficulty === "expert" && !props.game.done,
);
function trackColor(track) {
  if (expert.value) return "var(--line-color)";
  // Buses and trams follow the theme: one shade cannot be clear on black and on white.
  if (activeMap.value.vast && track.layer === 6) return "var(--regional-bus-line)";
  if (activeMap.value.dense && track.layer === 8) return "var(--bus-line)";
  if (activeMap.value.dense && track.layer === 10) return "var(--tram-line)";
  return track.color;
}
const tracks = computed(() => presentation.value.segments);
const sortedTracks = computed(() =>
  [...tracks.value].sort((a, b) => (a.layer ?? a.width) - (b.layer ?? b.width)),
);
const orderedTracks = computed(() =>
  activeMap.value.vast ? sortedTracks.value.filter((t) => !t.box || meets(t.box)) : sortedTracks.value,
);
// From far away, lines keep a minimum width on screen.
function trackWidth(track) {
  if (!activeMap.value.vast) return track.width;
  return Math.max(track.width, (track.layer <= 8 ? 0.7 : track.layer === 10 ? 0.9 : track.layer < 20 && mapScale.value > 0.25 ? 1.4 : 1.8) / mapScale.value);
}
/** All stops as plain dots, one path per square and size. */
const dotTiles = computed(() => {
  if (!activeMap.value.vast) return [];
  const tiles = new Map(), size = 600;
  for (const { id } of props.selection.stops) {
    if (activeMap.value.stationShapes[id]) continue;
    const p = activeMap.value.positions[id], r = p.r ?? 2.3;
    const x = Math.floor(p.x / size), y = Math.floor(p.y / size), key = `${x},${y},${r}`;
    if (!tiles.has(key)) tiles.set(key, { key, r, path: "", box: [x * size - 9, y * size - 9, (x + 1) * size + 9, (y + 1) * size + 9] });
    tiles.get(key).path += `M${p.x} ${p.y}h0`;
  }
  return [...tiles.values()];
});
const pills = computed(() => {
  if (!activeMap.value.vast) return [];
  const shapes = Object.values(activeMap.value.stationShapes);
  return [false, true].map((major) => ({ major, path: shapes.filter((s) => Boolean(s.major) === major).map((s) => s.path).join("") }));
});
const dots = computed(() => mapScale.value < 0.28 ? [] : dotTiles.value.filter((tile) => meets(tile.box)));
const drawnStops = computed(() => {
  if (!activeMap.value.vast) return props.selection.stops;
  const at = activeMap.value.positions;
  const near = props.selection.stops.filter(({ id }) => meets([at[id].x, at[id].y, at[id].x, at[id].y]));
  if (mapScale.value >= 0.5 && near.length <= 900) return near;
  const marked = new Set([...(props.game?.wrongIds ?? []), ...(expert.value ? [] : props.game?.solved ?? []), props.target]);
  return near.filter(({ id }) => marked.has(id) && (id !== props.target || hinted(id)));
});
const stationLabels = computed(() => {
  const map = activeMap.value;
  if (!map.regional || mapScale.value < 0.6) return [];
  const routesByStop = new Map();
  for (const route of props.selection.routes) {
    for (const id of route.stopIds) {
      const modes = routesByStop.get(id) ?? new Set();
      modes.add(route.mode);
      routesByStop.set(id, modes);
    }
  }
  const candidates = props.selection.stops
    .filter((stop) => visibleName(stop.id) && (mapScale.value >= 1 || !routesByStop.get(stop.id)?.has("tram")))
    .map((stop) => ({ stop, ...map.positions[stop.id], shape: map.stationShapes?.[stop.id] }))
    .sort((a, b) => Number(Boolean(b.shape)) - Number(Boolean(a.shape)) || a.stop.name.localeCompare(b.stop.name));
  const placed = [];
  const taken = [];
  for (const item of candidates) {
    const fontSize = 13 / mapScale.value;
    const width = (item.stop.name.length * 7.2 + 20) / mapScale.value;
    const height = 24 / mapScale.value;
    const gap = Math.max((item.shape?.width ?? 0) / 2, 9 / mapScale.value) + 9 / mapScale.value;
    const options = [
      { x: item.x + gap, y: item.y - height / 2, anchor: "start" },
      { x: item.x - gap - width, y: item.y - height / 2, anchor: "end" },
      { x: item.x - width / 2, y: item.y - height - 5 / mapScale.value, anchor: "middle" },
      { x: item.x - width / 2, y: item.y + 5 / mapScale.value, anchor: "middle" },
    ];
    const chosen = options.find((option) => {
      const box = { x: option.x, y: option.y, width, height };
      const overlap = taken.some((other) =>
        box.x < other.x + other.width + 5 && box.x + box.width + 5 > other.x &&
        box.y < other.y + other.height + 4 && box.y + box.height + 4 > other.y,
      );
      const coversStop = candidates.some((other) => other.stop.id !== item.stop.id &&
        other.x >= box.x - 5 && other.x <= box.x + box.width + 5 &&
        other.y >= box.y - 5 && other.y <= box.y + box.height + 5);
      return !overlap && !coversStop;
    });
    if (!chosen) continue;
    placed.push({ ...chosen, width, height, fontSize, name: item.stop.name, id: item.stop.id });
    taken.push({ x: chosen.x, y: chosen.y, width, height });
  }
  return placed;
});
function visibleName(id) {
  return (
    !props.game ||
    props.game.done ||
    props.game.difficulty === "learn" ||
    (!expert.value && props.game.solved.includes(id))
  );
}
function hinted(id) {
  return (
    id === props.target &&
    (props.game?.hintUsed ||
      props.game?.difficulty === "learn" ||
      props.game?.attempts >= 3)
  );
}
function shape(id) {
  return activeMap.value.stationShapes?.[id];
}
// Bring a revealed station into view when it lies outside the visible part.
watch(() => props.target && hinted(props.target) && props.target, (id) => {
  if (!id) return;
  const p = activeMap.value.positions[id];
  // The buttons cover the lower edge, so more room is needed there.
  const outside = (d, pixels, margin) => Math.abs(d) * liveScale.value > pixels / 2 - margin;
  const closer = activeMap.value.vast && liveScale.value < 0.6;
  if (closer || outside(p.x - view.value.x, viewport.value.width, 40) || outside(p.y - view.value.y, viewport.value.height, 85))
    animateTo({ ...p, zoom: closer ? 1.2 / fitScale(base.value, viewport.value) : view.value.zoom });
});
const hoverStop = computed(() =>
  props.selection.stops.find(
    (s) => s.id === hovered.value && visibleName(s.id),
  ),
);
// Laid out in screen pixels, so names stay readable at every zoom level.
const tooltip = computed(() => {
  if (!hoverStop.value) return null;
  const p = activeMap.value.positions[hoverStop.value.id];
  const scale = mapScale.value;
  const width = hoverStop.value.name.length * 8.4 + 20;
  const x = (p.x - view.value.x) * scale;
  const left = Math.max(8 - viewport.value.width / 2,
    Math.min(viewport.value.width / 2 - width - 8, x + 14));
  const above = Math.max(18, ((shape(hoverStop.value.id)?.height ?? 0) / 2) * scale + 10);
  return { x: p.x + (left - x) / scale, y: p.y - above / scale, width };
});
</script>

<template>
  <div class="map-canvas">
    <svg
      ref="svg"
      :class="{ 'combined-map': activeMap.symbolScale, 'regional-map': activeMap.regional, 'dense-map': activeMap.dense, 'vast-map': activeMap.vast, 'tram-plan': activeMap.stopSize, 'town-map': activeMap.stopRadius }"
      aria-label="Interaktiver Netzplan. Stationen mit Tab auswählen und mit Enter bestätigen."
      @pointerdown="down"
      @pointermove="move"
      @pointerup="up"
      @pointercancel="up"
      @lostpointercapture="up"
      @click="tap"
      @wheel.prevent="zoomBy($event.deltaY < 0 ? 1.1 : 0.9, $event)"
    >
      <g class="map-water" aria-hidden="true">
        <path
          v-for="area in activeMap.backgroundAreas"
          :key="area.id"
          :d="area.path"
          :fill-rule="area.fillRule ?? 'nonzero'"
          fill="var(--water-color)"
        />
        <path
          v-for="water in activeMap.backgroundPaths"
          :key="water.id"
          :d="water.path"
          :stroke-width="water.width"
          stroke-linejoin="round"
          stroke-linecap="round"
          :fill="water.area ? 'var(--water-color)' : 'none'"
          stroke="var(--water-color)"
        />
        <path v-for="bridge in activeMap.bridges" :key="bridge.id"
          :d="bridge.path" :stroke-width="bridge.width"
          stroke="var(--background-color)" fill="none" />
      </g>
      <g fill="none" stroke-linejoin="round" aria-hidden="true">
        <g
          v-for="track in orderedTracks"
          :key="track.id"
          :data-track-id="track.id"
        >
          <path v-if="track.layer === 30" :d="track.path"
            :stroke="track.sharedTram && !expert ? '#c00808' : 'var(--background-color)'"
            :stroke-width="track.width + 5" stroke-linecap="round"
            :stroke-dasharray="track.dash?.join(' ')" />
          <path
            v-if="activeMap.regional"
            :d="track.path"
            stroke="var(--regional-track-edge)"
            :stroke-width="track.width + (track.layer === 10 ? 1 : 2.4)"
            stroke-linecap="round"
            :stroke-dasharray="track.dash?.join(' ')"
          />
          <path
            v-if="track.sleepers"
            :d="track.path"
            :stroke-width="track.width + 2.5"
            stroke="var(--track-outline)"
          />
          <path
            :d="track.path"
            :fill="
              track.filled ? trackColor(track) : 'none'
            "
            :stroke="
              track.filled ? 'none' : trackColor(track)
            "
            :stroke-width="trackWidth(track)"
            :stroke-dasharray="track.dash?.join(' ')"
            stroke-linecap="round"
          />
          <path
            v-if="track.sleepers"
            :d="track.path"
            :stroke-width="track.width"
            stroke="var(--background-color)"
            stroke-dasharray="3 35"
            stroke-linecap="butt"
          />
        </g>
      </g>
      <g v-if="activeMap.vast" class="stop-dots" fill="none" stroke-linecap="round" aria-hidden="true">
        <template v-for="tile in dots" :key="tile.key">
          <path :d="tile.path" :stroke-width="tile.r * 2 + 0.8" class="dot-edge" />
          <path :d="tile.path" :stroke-width="tile.r * 2 - 0.8" class="dot-fill" />
        </template>
        <template v-if="mapScale >= 0.28">
          <path v-for="pill in pills" :key="String(pill.major)" :d="pill.path" class="station-dot" :class="{ interchange: true, major: pill.major }" />
        </template>
      </g>
      <g
        v-for="(stop, index) in drawnStops"
        :key="stop.id"
        class="map-stop"
        :class="{ 'rail-stop': activeMap.positions[stop.id].r > 4 }"
        :data-stop-id="stop.id"
        role="button"
        :tabindex="game && !game.done ? 0 : -1"
        :aria-label="visibleName(stop.id) ? stop.name : `Station ${index + 1}`"
        @keydown.enter.prevent="emit('choose', stop.id)"
        @keydown.space.prevent="emit('choose', stop.id)"
        @pointerenter="$event.pointerType !== 'touch' && (hovered = stop.id)"
        @pointerleave="hovered = null"
        @focus="hovered = stop.id"
        @blur="hovered = null"
      >
        <ellipse
          v-if="hinted(stop.id)"
          :cx="shape(stop.id)?.x ?? activeMap.positions[stop.id].x"
          :cy="shape(stop.id)?.y ?? activeMap.positions[stop.id].y"
          :rx="
            Math.max(
              markerRadius(stop.id) + 12,
              18 / mapScale,
              (shape(stop.id)?.width ?? 20) * 0.59 + 12,
            )
          "
          :ry="
            Math.max(
              markerRadius(stop.id) + 12,
              18 / mapScale,
              (shape(stop.id)?.height ?? 20) * 0.59 + 12,
            )
          "
          class="hint-ring"
        />
        <path
          v-if="shape(stop.id)?.interchange"
          :d="shape(stop.id).path"
          :transform="interchangeTransform(stop.id)"
          class="station-dot"
          :class="{
            interchange: shape(stop.id).interchange,
            major: shape(stop.id).major,
            solved: !expert && game?.solved.includes(stop.id),
            wrong: game?.wrongIds.includes(stop.id),
          }"
        />
        <circle
          v-else
          :cx="activeMap.positions[stop.id].x"
          :cy="activeMap.positions[stop.id].y"
          :r="markerRadius(stop.id)"
          class="station-dot"
          :class="{
            minor: activeMap.regional && !railStops.has(stop.id),
            solved: !expert && game?.solved.includes(stop.id),
            wrong: game?.wrongIds.includes(stop.id),
          }"
        />
      </g>
      <g class="regional-station-labels" aria-hidden="true" pointer-events="none">
        <g v-for="label in stationLabels" :key="label.id" :transform="`translate(${label.x} ${label.y})`">
          <text :x="label.anchor === 'end' ? label.width - 9 / mapScale : label.anchor === 'middle' ? label.width / 2 : 9 / mapScale"
            :text-anchor="label.anchor" :y="label.fontSize * 1.1" :style="{ fontSize: `${label.fontSize}px`, strokeWidth: `${4 / mapScale}px` }">{{ label.name }}</text>
        </g>
      </g>
      <g v-if="hoverStop && tooltip" class="station-tooltip" aria-hidden="true"
        :transform="`translate(${tooltip.x} ${tooltip.y}) scale(${1 / mapScale})`">
        <rect y="-26" :width="tooltip.width" height="26" rx="4" />
        <text x="10" y="-8">{{ hoverStop.name }}</text>
      </g>
    </svg>
    <div class="map-controls">
      <button aria-label="Vergrößern" @click="zoomBy(1.3)">+</button
      ><button aria-label="Verkleinern" @click="zoomBy(1 / 1.3)">−</button
      ><button aria-label="Ganze Karte anzeigen" @click="showAll">⤢</button>
    </div>
  </div>
</template>
