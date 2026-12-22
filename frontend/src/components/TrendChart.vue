<template>
  <div class="trend-chart">
    <svg :viewBox="`0 0 ${W} ${H}`" preserveAspectRatio="none" class="tc-svg">
      <defs>
        <linearGradient id="tcFill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#fe5196" stop-opacity="0.35" />
          <stop offset="100%" stop-color="#fe5196" stop-opacity="0.02" />
        </linearGradient>
      </defs>
      <line
        v-for="(g, i) in gridYs"
        :key="'g' + i"
        :x1="PAD"
        :x2="W - PAD_R"
        :y1="g"
        :y2="g"
        class="tc-grid"
      />
      <polygon :points="areaPoints" fill="url(#tcFill)" />
      <polyline :points="linePoints" fill="none" class="tc-line" />
      <circle
        v-for="(pt, i) in points"
        :key="'p' + i"
        :cx="pt.x"
        :cy="pt.y"
        r="3"
        class="tc-dot"
      />
    </svg>
    <div class="tc-labels">
      <span class="tc-label">{{ firstLabel }}</span>
      <span class="tc-label">{{ lastLabel }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  data: { type: Array, required: true } // [{ label, value }]
})

const W = 340
const H = 140
const PAD = 10
const PAD_R = 10

const values = computed(() => props.data.map((d) => Number(d.value) || 0))
const max = computed(() => Math.max(1, ...values.value))

const points = computed(() =>
  props.data.map((d, i) => {
    const x = props.data.length === 1 ? W / 2 : PAD + (i * (W - PAD - PAD_R)) / (props.data.length - 1)
    const y = H - 8 - ((Number(d.value) || 0) / max.value) * (H - 24)
    return { x: x.toFixed(1), y: y.toFixed(1) }
  })
)
const linePoints = computed(() => points.value.map((p) => `${p.x},${p.y}`).join(' '))
const areaPoints = computed(
  () => `${PAD},${H - 8} ${points.value.map((p) => `${p.x},${p.y}`).join(' ')} ${points.value.length ? points.value[points.value.length - 1].x : PAD},${H - 8}`
)
const gridYs = computed(() => [H - 8, (H - 8 + 16) / 2, 16])
const firstLabel = computed(() => (props.data[0] ? props.data[0].label : ''))
const lastLabel = computed(() =>
  props.data.length ? props.data[props.data.length - 1].label : ''
)
</script>

<style scoped>
.trend-chart { width: 100%; }
.tc-svg { width: 100%; height: 130px; display: block; }
.tc-grid { stroke: var(--line); stroke-width: 1; }
.tc-line { stroke: #fe5196; stroke-width: 2.5; stroke-linejoin: round; }
.tc-dot { fill: #fe5196; }
.tc-labels { display: flex; justify-content: space-between; margin-top: 2px; }
.tc-label { font-size: 11px; color: var(--sub); }
</style>
