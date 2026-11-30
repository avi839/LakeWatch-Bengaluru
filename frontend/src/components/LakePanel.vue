<script setup lang="ts">
// Slide-in detail panel for one lake: every trend field with its interval, the yearly chart,
// and plain-language cautions (small lakes, steps near sensor events, climate adjustment source).
import { computed, nextTick, ref, watch } from "vue";
import { api, type LakeDetail } from "@/lib/api";
import { DIRECTION_COLOR, DIRECTION_LABEL, isNum, num, pct, pval, signed } from "@/lib/format";
import { gsap, EASE, reducedMotion } from "@/lib/motion";
import TimeSeriesChart from "./TimeSeriesChart.vue";
import ApiState from "./ApiState.vue";

const props = defineProps<{ lakeId: number | null }>();
const emit = defineEmits<{ close: [] }>();

const SENSOR_EVENTS: Record<number, string> = { 2003: "Landsat 7 scan-line failure", 2011: "Landsat 5 imaging ends", 2013: "Landsat 8 launch", 2021: "Landsat 9" };

const lake = ref<LakeDetail | null>(null);
const error = ref<unknown>(null);
const loading = ref(false);
const panel = ref<HTMLElement>();
const body = ref<HTMLElement>();

watch(() => props.lakeId, async (id, prev) => {
  if (id == null) return;
  loading.value = true; error.value = null;
  try {
    lake.value = await api.lake(id);
  } catch (e) { error.value = e; lake.value = null; }
  loading.value = false;
  await nextTick();
  if (reducedMotion() || !body.value) return;
  if (prev == null) gsap.fromTo(panel.value!, { xPercent: 100 }, { xPercent: 0, duration: 0.9, ease: EASE.inOutQuart });
  gsap.fromTo(body.value.querySelectorAll(".rv"), { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: 0.8, ease: EASE.outQuart, stagger: 0.04, delay: prev == null ? 0.35 : 0 });
}, { immediate: true });

function close() {
  if (reducedMotion() || !panel.value) return emit("close");
  gsap.to(panel.value, { xPercent: 100, duration: 0.7, ease: EASE.inOutQuart, onComplete: () => emit("close") });
}
defineExpose({ close });

const sensorNote = computed(() => {
  const y = lake.value?.cp_year;
  if (!isNum(y) || !isNum(lake.value?.cp_p) || (lake.value!.cp_p as number) >= 0.05) return null;
  const hit = Object.entries(SENSOR_EVENTS).find(([ey]) => Math.abs(Number(ey) - y) <= 1);
  return hit ? `The step in ${y} is within a year of the ${hit[1]} (${hit[0]}). It may be a sensor artefact; check it against imagery.` : null;
});
const small = computed(() => isNum(lake.value?.area_ha) && (lake.value!.area_ha as number) < 10);
const ci = (lo?: number | null, hi?: number | null) => (isNum(lo) && isNum(hi) ? `[${signed(lo, 2)}, ${signed(hi, 2)}]` : "");
</script>

<template>
  <aside v-if="lakeId != null" ref="panel" class="panel" aria-label="Lake detail" data-lenis-prevent>
    <button class="close" aria-label="Close lake detail" @click="close">
      <svg class="cross" viewBox="0 0 16 16"><path d="M8 0v16M0 8h16" stroke="currentColor" stroke-width="1.6" /></svg>
    </button>
    <div ref="body" class="container">
      <ApiState v-if="error || (loading && !lake)" :error="error" :loading="loading" />
      <template v-else-if="lake">
        <div class="head rv">
          <div class="t-micro id">Lake {{ String(lake.lake_id).padStart(3, "0") }} · {{ num(lake.area_ha, 1) }} ha</div>
          <h2 class="t-heading-s name">{{ lake.name }}</h2>
          <div class="tags t-micro">
            <span class="tag" :style="{ background: DIRECTION_COLOR[lake.direction], color: lake.direction === 'not tested' ? 'var(--color-creme)' : 'var(--color-black)' }">{{ DIRECTION_LABEL[lake.direction] }}</span>
            <span v-if="lake.persistent_loss" class="tag is-outline">Persistent loss</span>
            <span v-if="lake.direction_fdr !== lake.direction" class="tag is-outline">FDR: {{ DIRECTION_LABEL[lake.direction_fdr] }}</span>
          </div>
          <p class="t-body meta">{{ [lake.valley, lake.custodian, lake.ward].filter(Boolean).join(" · ") || "No valley, custodian or ward recorded" }}</p>
        </div>

        <div v-if="lake.timeseries" class="chart rv">
          <TimeSeriesChart :ts="lake.timeseries" :slope="lake.slope_pp_yr" :direction="lake.direction" :cp-year="lake.cp_p != null && lake.cp_p < 0.05 ? lake.cp_year : null" />
        </div>

        <dl class="stats rv">
          <div class="stat is-wide">
            <dt class="t-micro">Trend (Theil–Sen)</dt>
            <dd><span class="big" :style="{ color: DIRECTION_COLOR[lake.direction] }">{{ signed(lake.slope_pp_yr, 2) }}</span> <span class="unit">pts / yr</span></dd>
            <dd class="sub t-micro">95% {{ ci(lake.slope_lo, lake.slope_hi) || "—" }}<template v-if="isNum(lake.boot_lo)"> · bootstrap {{ ci(lake.boot_lo, lake.boot_hi) }}</template></dd>
          </div>
          <div class="stat"><dt class="t-micro">Mann–Kendall p</dt><dd>{{ pval(lake.p_mk) }}</dd><dd class="sub t-micro">FDR q {{ pval(lake.q_mk) }} · autocorr. {{ pval(lake.p_mmk) }}</dd></div>
          <div class="stat"><dt class="t-micro">Usable years</dt><dd>{{ num(lake.usable_years) }}</dd><dd class="sub t-micro">{{ lake.first_year ?? "—" }}–{{ lake.last_year ?? "—" }}</dd></div>
          <div class="stat"><dt class="t-micro">Early → late cover</dt><dd>{{ pct(lake.early_share) }} → {{ pct(lake.late_share) }}</dd><dd class="sub t-micro">{{ signed(lake.change_pp, 1) }} pts · {{ signed(lake.change_ha, 1) }} ha (window 1)</dd></div>
          <div class="stat"><dt class="t-micro">Step change (Pettitt)</dt><dd>{{ isNum(lake.cp_p) && lake.cp_p < 0.05 ? lake.cp_year : "None" }}</dd><dd class="sub t-micro">p {{ pval(lake.cp_p) }}<template v-if="isNum(lake.step_before)"> · {{ num(lake.step_before, 0) }}% → {{ num(lake.step_after, 0) }}%</template></dd></div>
          <div class="stat is-wide">
            <dt class="t-micro">Climate-adjusted trend</dt>
            <dd>{{ signed(lake.adj_slope, 2) }} <span class="unit">pts / yr</span> <span class="sub t-micro">{{ ci(lake.adj_lo, lake.adj_hi) }} · p {{ pval(lake.adj_p) }}</span></dd>
            <dd class="sub t-micro">Source: {{ lake.rain_adjust_source || "—" }}<template v-if="isNum(lake.rain_r2)"> · R² {{ num(lake.rain_r2, 2) }}</template></dd>
          </div>
        </dl>

        <ul class="notes rv">
          <li v-if="small" class="note t-body">Under 10 ha: at 30 m pixels this lake is only a few dozen pixels, so its yearly values are noisy.</li>
          <li v-if="sensorNote" class="note t-body">{{ sensorNote }}</li>
          <li class="note t-body">A trend shows where water changed. It does not show why.</li>
        </ul>
      </template>
    </div>
  </aside>
</template>

<style scoped>
.panel { position: fixed; inset: 0 0 0 auto; z-index: 45; width: 80rem; display: flex; color: var(--color-creme); background: var(--color-black); border-left: 1px solid var(--color-grey-2); }
.close { position: absolute; left: -6.2rem; top: 7rem; width: 4.2rem; height: 4.2rem; display: flex; align-items: center; justify-content: center; background: var(--color-yellow); border-radius: 0.2rem; color: var(--color-black); }
.cross { width: 1.2rem; height: 1.2rem; transform: rotate(45deg); }
.container { width: 100%; overflow-y: auto; padding: 8rem 6rem 6rem; overscroll-behavior: contain; scrollbar-width: thin; scrollbar-color: var(--color-grey-2) transparent; }
.head { margin-bottom: 3.2rem; }
.id { color: var(--color-grey); margin-bottom: 1.6rem; }
.name { margin-bottom: 1.6rem; }
.tags { display: flex; flex-wrap: wrap; gap: 0.8rem; margin-bottom: 1.6rem; }
.tag { padding: 0.3rem 0.8rem; border-radius: 0.2rem; }
.tag.is-outline { box-shadow: inset 0 0 0 1px var(--color-grey); }
.meta { color: color-mix(in srgb, var(--color-creme) 65%, transparent); }
.chart { padding: 2.4rem 0; border-top: 1px solid var(--color-grey-2); border-bottom: 1px solid var(--color-grey-2); margin-bottom: 3.2rem; }
.stats { display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid var(--color-grey-2); border-left: 1px solid var(--color-grey-2); }
.stat { padding: 2rem; border-right: 1px solid var(--color-grey-2); border-bottom: 1px solid var(--color-grey-2); display: flex; flex-direction: column; gap: 0.8rem; }
.stat.is-wide { grid-column: span 2; }
.stat dt { color: var(--color-grey); }
.stat dd { margin: 0; font-family: var(--font-f-secondary); font-size: 2.4rem; letter-spacing: -0.02em; }
.stat dd.sub, .stat .sub { font-family: var(--font-f-primary); font-size: 1.1rem; letter-spacing: 0; color: var(--color-grey); white-space: normal; }
.big { font-size: 4.8rem; line-height: 1; }
.unit { font-family: var(--font-f-primary); font-size: 1.2rem; text-transform: uppercase; color: var(--color-grey); letter-spacing: 0; }
.notes { margin-top: 3.2rem; display: flex; flex-direction: column; gap: 1.2rem; }
.note { padding-left: 2rem; position: relative; color: color-mix(in srgb, var(--color-creme) 70%, transparent); }
.note::before { content: ""; position: absolute; left: 0; top: 0.9rem; width: 0.4rem; height: 0.4rem; background: var(--color-yellow); }
@media (width <= 600px) {
  .panel { width: 100vw; }
  .close { left: auto; right: 1.2rem; top: auto; bottom: 2.4rem; z-index: 9; }
  .container { padding: 6rem 1.2rem 9rem; }
  .stats { grid-template-columns: 1fr; }
  .stat.is-wide { grid-column: auto; }
}
</style>
