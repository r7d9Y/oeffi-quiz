<script setup>
import { computed, ref, watch, onMounted, onUnmounted } from "vue";
import { mapView } from "../domain/mapView.js";
const props = defineProps({
  regionId: String,
  network: Object,
  selection: Object,
  game: Object,
  target: String,
});
const emit = defineEmits(["choose"]);
const svg = ref(null),
  zoom = ref(1),
  offset = ref({ x: 0, y: 0 }),
  hovered = ref(null);
const presentation = computed(() => mapView(props.network, props.selection, props.regionId));
const activeMap = computed(() => presentation.value.map);
const base = computed(() => presentation.value.viewBox);
const viewport = ref({ width: 1200, height: 800 });
let resizeObserver;
onMounted(() => {
  resizeObserver = new ResizeObserver(([entry]) => {
    viewport.value = {
      width: entry.contentRect.width,
      height: entry.contentRect.height,
    };
  });
  resizeObserver.observe(svg.value);
});
onUnmounted(() => resizeObserver?.disconnect());
const mapScale = computed(() =>
  Math.max(
    0.01,
    Math.min(
      viewport.value.width / base.value[2],
      viewport.value.height / base.value[3],
    ) * zoom.value,
  ),
);
function markerRadius(id) {
  if (activeMap.value.symbolScale)
    return Math.min(19, Math.max(4.5, 4.5 / mapScale.value));
  const radius = activeMap.value.stationShapes?.[id] ? 17 : 8;
  // Keep painted symbols inside the clearances reserved by the layout.
  // Invisible hit areas remain at least 36 screen pixels across.
  return Math.min(activeMap.value.stationShapes?.[id] ? 19 : 20, Math.max(radius, 5 / mapScale.value));
}
const hitRadius = computed(() => Math.max(activeMap.value.symbolScale ? 8 : 36, 18 / mapScale.value));
function interchangeTransform(id) {
  const p = activeMap.value.positions[id];
  return `translate(${p.x} ${p.y}) scale(${activeMap.value.symbolScale ? 1 : 1.18}) translate(${-p.x} ${-p.y})`;
}
function chooseNearest(event) {
  if (dragged) return;
  const matrix = svg.value.getScreenCTM();
  if (!matrix) return;
  const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(
    matrix.inverse(),
  );
  let nearest = null,
    distance = Infinity;
  for (const stop of props.selection.stops) {
    const position = activeMap.value.positions[stop.id];
    const d = Math.hypot(point.x - position.x, point.y - position.y);
    if (d < distance) {
      distance = d;
      nearest = stop.id;
    }
  }
  if (nearest && distance <= hitRadius.value) emit("choose", nearest);
}

const viewBox = computed(() => {
  const [x, y, w, h] = base.value;
  return [
    x + w / 2 - w / zoom.value / 2 + offset.value.x,
    y + h / 2 - h / zoom.value / 2 + offset.value.y,
    w / zoom.value,
    h / zoom.value,
  ].join(" ");
});
function reset() {
  zoom.value = 1;
  offset.value = { x: 0, y: 0 };
  hovered.value = null;
}
watch(() => props.network.id, reset);
watch(base, reset);
watch(
  () => props.target,
  () => {
    hovered.value = null;
  },
);
function zoomBy(factor, event) {
  const previous = zoom.value;
  const next = Math.max(0.8, Math.min(activeMap.value.regional ? 30 : 12, previous * factor));
  const matrix = event && svg.value.getScreenCTM();
  if (matrix) {
    const point = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    const [x, y, w, h] = base.value;
    offset.value = {
      x: offset.value.x + (point.x - x - w / 2 - offset.value.x) * (1 - previous / next),
      y: offset.value.y + (point.y - y - h / 2 - offset.value.y) * (1 - previous / next),
    };
  }
  zoom.value = next;
}
let gesture = null,
  dragged = false;
function down(event) {
  if (!event.isPrimary || event.button !== 0) return;
  dragged = false;
  gesture = {
    id: event.pointerId,
    x: event.clientX,
    y: event.clientY,
    offset: { ...offset.value },
    scale: svg.value.getScreenCTM()?.a || 1,
  };
}
function move(event) {
  if (!gesture || gesture.id !== event.pointerId) return;
  const dx = event.clientX - gesture.x,
    dy = event.clientY - gesture.y;
  if (Math.hypot(dx, dy) > 6) {
    dragged = true;
    hovered.value = null;
    svg.value.setPointerCapture(event.pointerId);
  }
  if (dragged)
    offset.value = {
      x: gesture.offset.x - dx / gesture.scale,
      y: gesture.offset.y - dy / gesture.scale,
    };
}
function up() {
  gesture = null;
}
function choose(id) {
  if (!dragged) emit("choose", id);
}
const expert = computed(
  () => props.game?.difficulty === "expert" && !props.game.done,
);
const tracks = computed(() => presentation.value.segments);
const orderedTracks = computed(() =>
  [...tracks.value].sort((a, b) => (a.layer ?? a.width) - (b.layer ?? b.width)),
);
const stationLabels = computed(() => {
  const map = activeMap.value;
  if (!map.regional || zoom.value < 1.8) return [];
  const routesByStop = new Map();
  for (const route of props.selection.routes) {
    for (const id of route.stopIds) {
      const modes = routesByStop.get(id) ?? new Set();
      modes.add(route.mode);
      routesByStop.set(id, modes);
    }
  }
  const candidates = props.selection.stops
    .filter((stop) => visibleName(stop.id) && (zoom.value >= 3 || !routesByStop.get(stop.id)?.has("tram")))
    .map((stop) => ({ stop, ...map.positions[stop.id], shape: map.stationShapes?.[stop.id] }))
    .sort((a, b) => Number(Boolean(b.shape)) - Number(Boolean(a.shape)) || a.stop.name.localeCompare(b.stop.name));
  const placed = [];
  const taken = [];
  for (const item of candidates) {
    const fontSize = 13 / mapScale.value;
    const width = Math.max(58, Math.min(210, (item.stop.name.length * 7.2 + 20) / mapScale.value));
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
const routeLabels = computed(() => {
  const map = activeMap.value;
  if (!map.regional) return [];
  const [x, y, width, height] = base.value;
  const center = { x: x + width / 2, y: y + height / 2 };
  const byLine = new Map();
  for (const route of props.selection.routes) {
    // The city tram termini naturally bunch together on a statewide diagram;
    // reveal their line labels after zooming into the city instead of piling
    // every badge on the regional interchange.
    if (route.mode === "tram" && zoom.value < 2.2) continue;
    const shortName = route.name.split(" · ")[0].replace(/^R\s+(S\d+)$/i, "$1");
    const endpoints = [route.stopIds[0], route.stopIds.at(-1)].map((id) => ({
      id,
      ...map.positions[id],
    }));
    const endpoint = endpoints.sort(
      (a, b) =>
        Math.hypot(b.x - center.x, b.y - center.y) -
        Math.hypot(a.x - center.x, a.y - center.y),
    )[0];
    const distance = Math.hypot(endpoint.x - center.x, endpoint.y - center.y);
    if (!byLine.has(shortName) || byLine.get(shortName).distance < distance)
      byLine.set(shortName, { ...endpoint, shortName, color: route.color, distance });
  }
  const items = [...byLine.values()].sort((a, b) => b.distance - a.distance);
  const placed = [];
  for (const item of items) {
    const length = Math.hypot(item.x - center.x, item.y - center.y) || 1;
    const dx = (item.x - center.x) / length;
    const dy = (item.y - center.y) / length;
    const fontSize = 12 / mapScale.value;
    const labelWidth = Math.max(54, (item.shortName.length * 7 + 12) / mapScale.value);
    const labelHeight = 22 / mapScale.value;
    const nx = -dy;
    const ny = dx;
    const gap = (labelHeight / 2 + 6 / mapScale.value);
    const options = [];
    for (let ring = 0; ring <= 4; ring++) {
      const along = gap + ring * 22 / mapScale.value;
      for (const side of ring === 0 ? [0] : [0, -1, 1, -2, 2]) {
        options.push({
          x: item.x + dx * along + nx * side * 22 / mapScale.value,
          y: item.y + dy * along + ny * side * 22 / mapScale.value,
        });
      }
    }
    const pad = 22 / mapScale.value;
    const point = options.find((option) =>
      option.x - labelWidth / 2 >= x + pad && option.x + labelWidth / 2 <= x + width - pad &&
      option.y - labelHeight / 2 >= y + pad && option.y + labelHeight / 2 <= y + height - pad &&
      placed.every((other) =>
        Math.abs(option.x - other.x) >= (labelWidth + other.width) / 2 + 4 / mapScale.value ||
        Math.abs(option.y - other.y) >= (labelHeight + other.height) / 2 + 4 / mapScale.value,
      ),
    );
    if (!point) continue;
    placed.push({
      ...item,
      x: point.x,
      y: point.y,
      width: labelWidth,
      height: labelHeight,
      fontSize,
    });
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
const hoverStop = computed(() =>
  props.selection.stops.find(
    (s) => s.id === hovered.value && visibleName(s.id),
  ),
);
const tooltip = computed(() => {
  if (!hoverStop.value) return null;
  const p = activeMap.value.positions[hoverStop.value.id];
  const width = hoverStop.value.name.length * 12 + 24;
  return {
    x: Math.min(p.x + 25, base.value[0] + base.value[2] - width),
    y: p.y - Math.max(32, (shape(hoverStop.value.id)?.height ?? 20) / 2 + 24),
    width,
  };
});
</script>

<template>
  <div class="map-canvas">
    <svg
      ref="svg"
      :class="{ 'combined-map': activeMap.symbolScale }"
      :viewBox="viewBox"
      aria-label="Interaktiver Netzplan. Stationen mit Tab auswählen und mit Enter bestätigen."
      @pointerdown="down"
      @pointermove="move"
      @pointerup="up"
      @pointercancel="up"
      @lostpointercapture="up"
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
          fill="none"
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
            :stroke="activeMap.regional ? 'var(--regional-track-edge)' : 'none'"
            stroke-width="7"
            vector-effect="non-scaling-stroke"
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
              track.filled
                ? expert
                  ? 'var(--line-color)'
                  : track.color
                : 'none'
            "
            :stroke="
              track.filled ? 'none' : expert ? 'var(--line-color)' : track.color
            "
            :stroke-width="activeMap.regional ? 3.5 : track.width"
            :vector-effect="activeMap.regional ? 'non-scaling-stroke' : null"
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
      <g aria-hidden="true" class="station-hit-layer">
        <circle
          v-for="stop in selection.stops"
          :key="stop.id"
          :cx="activeMap.positions[stop.id].x"
          :cy="activeMap.positions[stop.id].y"
          :r="hitRadius"
          fill="transparent"
          @click="chooseNearest"
        />
      </g>
      <g
        v-for="(stop, index) in selection.stops"
        :key="stop.id"
        class="map-stop"
        role="button"
        :tabindex="game && !game.done ? 0 : -1"
        :aria-label="visibleName(stop.id) ? stop.name : `Station ${index + 1}`"
        @click="choose(stop.id)"
        @keydown.enter.prevent="emit('choose', stop.id)"
        @keydown.space.prevent="emit('choose', stop.id)"
        @pointerenter="hovered = stop.id"
        @pointerleave="hovered = null"
        @focus="hovered = stop.id"
        @blur="hovered = null"
      >
        <ellipse
          v-if="hinted(stop.id)"
          :cx="activeMap.positions[stop.id].x"
          :cy="activeMap.positions[stop.id].y"
          :rx="
            Math.max(
              markerRadius(stop.id) + 12,
              (shape(stop.id)?.width ?? 20) * 0.59 + 12,
            )
          "
          :ry="
            Math.max(
              markerRadius(stop.id) + 12,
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
            solved: !expert && game?.solved.includes(stop.id),
            wrong: game?.wrongIds.includes(stop.id),
          }"
        />
      </g>
      <g class="route-labels" aria-hidden="true" pointer-events="none">
        <g v-for="label in routeLabels" :key="label.shortName" :transform="`translate(${label.x} ${label.y})`">
          <rect :x="-label.width / 2" :y="-label.height / 2" :width="label.width" :height="label.height" rx="8" :fill="label.color" />
          <text text-anchor="middle" :y="label.fontSize * 0.34" :style="{ fontSize: `${label.fontSize}px` }">{{ label.shortName }}</text>
        </g>
      </g>
      <g class="regional-station-labels" aria-hidden="true" pointer-events="none">
        <g v-for="label in stationLabels" :key="label.id" :transform="`translate(${label.x} ${label.y})`">
          <rect :width="label.width" :height="label.height" rx="5" />
          <text :x="label.anchor === 'end' ? label.width - 9 / mapScale : label.anchor === 'middle' ? label.width / 2 : 9 / mapScale"
            :text-anchor="label.anchor" :y="label.fontSize * 1.1" :style="{ fontSize: `${label.fontSize}px` }">{{ label.name }}</text>
        </g>
      </g>
      <g v-if="hoverStop && tooltip" class="station-tooltip" aria-hidden="true">
        <rect
          :x="tooltip.x - 10"
          :y="tooltip.y - 23"
          :width="tooltip.width"
          height="36"
          rx="4"
        />
        <text :x="tooltip.x" :y="tooltip.y + 3">{{ hoverStop.name }}</text>
      </g>
    </svg>
    <div class="map-controls">
      <button aria-label="Vergrößern" @click="zoomBy(1.3)">+</button
      ><button aria-label="Verkleinern" @click="zoomBy(1 / 1.3)">−</button
      ><button aria-label="Kartenansicht zurücksetzen" @click="reset">⤢</button>
    </div>
  </div>
</template>
