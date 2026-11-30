<script setup lang="ts">
// Yearly water cover of one lake: total water (creme area), permanent water (yellow line),
// the Theil-Sen trend (dashed, coloured by direction), the Pettitt step year and unusable years.
import { computed, ref } from "vue";
import type { Direction, TimeSeries } from "@/lib/api";
import { DIRECTION_COLOR, isNum, num } from "@/lib/format";

const props = defineProps<{ ts: TimeSeries; slope?: number | null; direction?: Direction; cpYear?: number | null; height?: number }>();

const W = 640;
const H = computed(() => props.height ?? 260);
const M = { l: 34, r: 10, t: 14, b: 26 };

const pts = computed(() => props.ts.years.map((y, i) => ({ y, w: props.ts.water_pct[i], p: props.ts.permanent_pct[i], ok: !!props.ts.usable[i] })));
const usable = computed(() => pts.value.filter((d) => d.ok && isNum(d.w)));
const x0 = computed(() => (usable.value[0]?.y ?? props.ts.years[0]) - 0.5);
const x1 = computed(() => (usable.value.at(-1)?.y ?? props.ts.years.at(-1)!) + 0.5);
const sx = (yr: number) => M.l + ((yr - x0.value) / (x1.value - x0.value)) * (W - M.l - M.r);
const sy = (v: number) => M.t + (1 - v / 100) * (H.value - M.t - M.b);

function path(key: "w" | "p") {
  let d = "", pen = false;
  for (const q of pts.value) {
    const v = q[key];
    if (!q.ok || !isNum(v) || q.y < x0.value) { pen = false; continue; }
    d += `${pen ? "L" : "M"}${sx(q.y).toFixed(1)} ${sy(v).toFixed(1)}`;
    pen = true;
  }
  return d;
}
const waterLine = computed(() => path("w"));
const permLine = computed(() => path("p"));
const waterArea = computed(() => {
  const u = usable.value;
  if (u.length < 2) return "";
  return `M${sx(u[0].y)} ${sy(0)}` + u.map((q) => `L${sx(q.y).toFixed(1)} ${sy(q.w as number).toFixed(1)}`).join("") + `L${sx(u.at(-1)!.y)} ${sy(0)}Z`;
});

// Theil-Sen line: slope from the API, intercept = median(y - slope * x) over usable years
const trend = computed(() => {
  const s = props.slope;
  const u = usable.value;
  if (!isNum(s) || u.length < 2) return null;
  const r = u.map((q) => (q.w as number) - s * q.y).sort((a, b) => a - b);
  const b = r.length % 2 ? r[(r.length - 1) / 2] : (r[r.length / 2 - 1] + r[r.length / 2]) / 2;
  const a = u[0].y, z = u.at(-1)!.y;
  const clamp = (v: number) => Math.max(0, Math.min(100, v));
  return { x1: sx(a), y1: sy(clamp(s * a + b)), x2: sx(z), y2: sy(clamp(s * z + b)) };
});

const gaps = computed(() => pts.value.filter((q) => !q.ok && q.y > x0.value && q.y < x1.value));
const ticks = computed(() => {
  const out: number[] = [];
  const a = Math.ceil(x0.value / 5) * 5;
  for (let y = a; y <= x1.value; y += 5) out.push(y);
  return out;
});

const hover = ref<{ y: number; w: number | null; p: number | null; ok: boolean } | null>(null);
function onMove(e: PointerEvent) {
  const svg = e.currentTarget as SVGSVGElement;
  const r = svg.getBoundingClientRect();
  const x = ((e.clientX - r.left) / r.width) * W;
  const yr = Math.round(x0.value + ((x - M.l) / (W - M.l - M.r)) * (x1.value - x0.value));
  const q = pts.value.find((d) => d.y === yr);
  hover.value = q ? { y: q.y, w: q.w, p: q.p, ok: q.ok } : null;
}
</script>

<template>
  <div class="ts">
    <svg :viewBox="`0 0 ${W} ${H}`" class="svg" @pointermove="onMove" @pointerleave="hover = null" role="img" aria-label="Yearly water cover chart">
      <g class="grid">
        <line v-for="v in [0, 25, 50, 75, 100]" :key="v" :x1="M.l" :x2="W - M.r" :y1="sy(v)" :y2="sy(v)" />
        <text v-for="v in [0, 50, 100]" :key="'t' + v" :x="M.l - 8" :y="sy(v) + 3" text-anchor="end">{{ v }}</text>
        <text v-for="t in ticks" :key="'x' + t" :x="sx(t)" :y="H - 6" text-anchor="middle">{{ t }}</text>
      </g>
      <rect v-for="g in gaps" :key="'g' + g.y" class="gap" :x="sx(g.y) - 4" :y="M.t" width="8" :height="H - M.t - M.b" />
      <path :d="waterArea" class="area" />
      <path :d="waterLine" class="water" />
      <path :d="permLine" class="perm" />
      <line v-if="trend" v-bind="trend" class="trend" :style="{ stroke: DIRECTION_COLOR[direction ?? 'none'] }" />
      <g v-if="isNum(cpYear)" class="cp">
        <line :x1="sx(cpYear)" :x2="sx(cpYear)" :y1="M.t" :y2="H - M.b" />
        <text :x="sx(cpYear) + 5" :y="M.t + 10">STEP {{ cpYear }}</text>
      </g>
      <g v-if="hover" class="hover">
        <line :x1="sx(hover.y)" :x2="sx(hover.y)" :y1="M.t" :y2="H - M.b" />
        <circle v-if="hover.ok && isNum(hover.w)" :cx="sx(hover.y)" :cy="sy(hover.w)" r="3.5" />
      </g>
    </svg>
    <div class="legend t-micro">
      <span class="k k-water">Water cover</span>
      <span class="k k-perm">Permanent</span>
      <span class="k k-trend" :style="{ color: DIRECTION_COLOR[direction ?? 'none'] }">Theil–Sen trend</span>
      <span v-if="gaps.length" class="k k-gap">Unusable year</span>
      <span class="readout">
        <template v-if="hover">{{ hover.y }} · <template v-if="hover.ok">{{ num(hover.w, 1) }}% · perm {{ num(hover.p, 1) }}%</template><template v-else>not usable</template></template>
        <template v-else>% of outline</template>
      </span>
    </div>
  </div>
</template>

<style scoped>
.ts { width: 100%; }
.svg { width: 100%; height: auto; touch-action: pan-y; }
.grid line { stroke: color-mix(in srgb, var(--color-creme) 8%, transparent); }
.grid text, .cp text { fill: var(--color-grey); font-family: var(--font-f-primary); font-size: 10px; }
.area { fill: color-mix(in srgb, var(--color-creme) 10%, transparent); }
.water { fill: none; stroke: var(--color-creme); stroke-width: 1.4; }
.perm { fill: none; stroke: var(--color-yellow); stroke-width: 1.2; }
.trend { stroke-width: 1.6; stroke-dasharray: 5 4; }
.gap { fill: color-mix(in srgb, var(--color-creme) 5%, transparent); }
.cp line { stroke: var(--color-red); stroke-dasharray: 2 3; }
.cp text { fill: var(--color-red); }
.hover line { stroke: color-mix(in srgb, var(--color-creme) 35%, transparent); }
.hover circle { fill: var(--color-yellow); }
.legend { display: flex; flex-wrap: wrap; gap: 1.6rem; margin-top: 1rem; color: var(--color-grey); }
.k { display: inline-flex; align-items: center; gap: 0.6rem; }
.k::before { content: ""; width: 1.2rem; height: 2px; background: currentColor; }
.k-water { color: var(--color-creme); }
.k-perm { color: var(--color-yellow); }
.k-gap::before { height: 0.8rem; width: 0.6rem; background: color-mix(in srgb, var(--color-creme) 15%, transparent); }
.readout { margin-left: auto; color: var(--color-creme); }
</style>
