<template>
  <svg
    width="100%"
    height="100%"
    viewBox="-760 0 3060 1875"
    version="1.1"
    xmlns="http://www.w3.org/2000/svg"
    xmlns:xlink="http://www.w3.org/1999/xlink"
    xml:space="preserve"
    xmlns:serif="http://www.serif.com/"
    style="
      fill-rule: evenodd;
      clip-rule: evenodd;
      stroke-linecap: round;
      stroke-linejoin: round;
      stroke-miterlimit: 1.5;
    "
    @touchstart="$emit('leaveStation')"
  >
    <g id="underground">
      <g id="waters">
        <path
          v-for="water in waters"
          :key="water.id"
          class="water"
          :d="water.d"
          :stroke-width="water.width"
          fill="none"
        />
      </g>

      <g id="sbahn-lines">
        <path
          v-for="line in sbahnLines"
          :key="line.id"
          :d="line.d"
          class="sbahn-line"
          :class="{ 'no-color': !showColors }"
          fill="none"
          :stroke="line.color"
          stroke-width="32"
        />
      </g>

      <g id="sbahn-continuations">
        <path
          v-for="line in sbahnContinuations"
          :key="line.id"
          :d="line.d"
          class="sbahn-continuation"
          :class="{ 'no-color': !showColors }"
          fill="none"
          :stroke="line.color"
          stroke-width="14"
          stroke-dasharray="2 14"
        />
      </g>

      <g id="lines">
        <path
          v-for="line in lines"
          :key="line.id"
          :d="line.d"
          class="line"
          :class="{ 'no-color': !showColors }"
          fill="none"
          :stroke="line.color"
          stroke-width="40"
        />
      </g>

      <g id="stations">
        <template v-for="station in stations" :key="station.id">
          <circle
            v-if="!station.ellipse"
            :cx="station.cx"
            :cy="station.cy"
            :class="[
              'station',
              {
                solved: station.solved && showSolved,
                hint: station.hint && !showInitialHint,
                correct: station.correct,
                wrong: station.wrong
              }
            ]"
            r="22"
            stroke-width="2"
            @mouseover="showSolved ? $emit('overStation', station, $event) : null"
            @mouseleave="$emit('leaveStation')"
            @click="handleClickStation(station, $event)"
            @touchend="handleClickStation(station, $event)"
          />

          <rect
            v-else
            :x="station.cx - 34"
            :y="station.cy - 18"
            width="68"
            height="36"
            rx="10"
            ry="10"
            :style="{ '--rot': station.ellipse + 'deg' }"
            :class="[
              'station',
              {
                solved: station.solved && showSolved,
                hint: station.hint && !showInitialHint,
                correct: station.correct,
                wrong: station.wrong
              }
            ]"
            stroke-width="2"
            @mouseover="showSolved ? $emit('overStation', station, $event) : null"
            @mouseleave="$emit('leaveStation')"
            @click="handleClickStation(station, $event)"
            @touchend="handleClickStation(station, $event)"
          />
        </template>

        <circle
          v-if="mainStore.question?.hint"
          class="hint-station"
          r="22"
          :cx="mainStore.question.cx"
          :cy="mainStore.question.cy"
        />
      </g>
    </g>
  </svg>
</template>

<script>
import waters from '../data/waters.json'
import lines from '../data/lines.json'
import sbahnLines from '../data/sbahn-lines.json'
import sbahnContinuations from '../data/sbahn-continuations.json'
import panzoom from 'panzoom'
import { useMainStore } from '@/stores/main'

export default {
  props: {
    stations: {
      required: true
    },
    showColors: {
      default: true
    },
    showSolved: {
      default: true
    },
    showInitialHint: {
      default: false
    }
  },

  data() {
    return {
      waters,
      lines,
      sbahnLines,
      sbahnContinuations
    }
  },

  computed: {
    mainStore: () => useMainStore()
  },

  mounted() {
    let element = document.getElementById('underground')
    panzoom(element, {
      minZoom: 0.2,
      maxZoom: 2,
      bounds: true,
      boundsPadding: 0.5,
      zoomDoubleClickSpeed: 1
    })
  },

  methods: {
    handleClickStation(station, event) {
      this.$emit('clickStation', station, event)
    }
  }
}
</script>

<style scoped lang="scss">
svg:focus {
  outline: none;
}

circle,
rect {
  transform-box: fill-box;
  transform-origin: center center;

  &.station {
    cursor: pointer;
    transition: all 0.25s ease;
    fill: var(--station-color);
    stroke: black;
    transform: rotate(var(--rot, 0deg));

    &.solved {
      fill: var(--success-color) !important;
    }

    &.hint {
      animation: 0.5s infinite alternate hint-animation-1;
    }

    &.correct {
      transform: rotate(var(--rot, 0deg)) scale(2);
      fill: var(--success-color) !important;
    }

    &.wrong {
      fill: #ff4545 !important;
    }

    &:hover {
      fill: #eee;
      transform: rotate(var(--rot, 0deg)) scale(2);
    }
  }

  &.hint-station {
    pointer-events: none;
    fill: none;
    stroke: var(--text-color);
    animation: 2s infinite ease hint-animation-2;
  }
}

path {
  &.line {
    &.no-color {
      stroke: var(--line-color);
    }
  }
  &.sbahn-line {
    &.no-color {
      stroke: var(--line-color);
    }
  }
  &.sbahn-continuation {
    opacity: 0.5;
    pointer-events: none;

    &.no-color {
      stroke: var(--line-color);
    }
  }
  &.water {
    stroke: var(--water-color);
  }
}
</style>
