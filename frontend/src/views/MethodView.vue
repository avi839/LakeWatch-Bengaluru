<script setup lang="ts">
// Method and limits, written from docs/METHODS.md, plus the live-monitor status.
import { onBeforeUnmount, onMounted, ref } from "vue";
import { api, type Monitoring, type Summary } from "@/lib/api";
import { num } from "@/lib/format";
import { revealUp } from "@/lib/motion";
import RevealText from "@/components/RevealText.vue";
import AppFooter from "@/components/AppFooter.vue";

const summary = ref<Summary | null>(null);
const monitor = ref<Monitoring | null>(null);

const steps = [
  { t: "Class maps", d: "JRC Global Surface Water yearly classification: 0 no data, 1 not water, 2 seasonal water, 3 permanent water. Pixels are about 30 m (0.00025°)." },
  { t: "Water cover", d: "For each lake and year: seasonal plus permanent water pixels inside the outline, divided by all pixels inside the outline." },
  { t: "Usable years", d: "A lake-year counts only if the city-wide map is classified (which drops 1984–87), the outline has enough pixels, and at most 20% of its water-capable pixels lack an observation." },
  { t: "Trend", d: "Theil–Sen slope in percentage points per year with its 95% interval; Mann–Kendall test (direction uses p < 0.05); Benjamini–Hochberg false-discovery control; a Hamed–Rao autocorrelation check; a moving-block bootstrap interval." },
  { t: "Windows", d: "Mean water cover in early versus late decades, in three window pairs. Persistent loss means more than 20 points lost in every pair." },
  { t: "Step changes", d: "Pettitt test; the change-point year is the first year of the new regime." },
  { t: "Climate adjustment", d: "The linear effect of a rainfall index is removed and the remainder re-tested. Without data/external/rainfall.csv the index is the mean water cover of all other lakes, a regional proxy, and the site says so." },
  { t: "Scale", d: "PySpark scans the pixel-year table and aggregates it per lake and year; a NumPy aggregator gives identical tables in the tests." },
];
const limits = [
  "Trends are associations. Nothing here proves why a lake changed; causes on the poster come from published studies.",
  "Lakes under about 10 ha are only a few dozen 30 m pixels, so their yearly values are noisy. Headline charts use lakes of 10 ha or more.",
  "Water follows rainfall. Single dry or wet years swing the whole city.",
  "Step changes can come from sensor or processing changes (Landsat 7 scan-line failure 2003, Landsat 5 end 2011, Landsat 8 2013).",
  "JRC v1.4 may overestimate seasonal water in 2016–2021. Compare with the permanent-water-only sensitivity run, or re-run on v1.5.",
];

const cleanups: (() => void)[] = [];
onMounted(async () => {
  [summary.value, monitor.value] = await Promise.all([api.summary().catch(() => null), api.monitoring().catch(() => null)]);
  requestAnimationFrame(() => document.querySelectorAll(".mblock").forEach((el) => cleanups.push(revealUp(el.querySelectorAll(".rv"), el))));
});
onBeforeUnmount(() => cleanups.forEach((f) => f()));
</script>

<template>
  <div class="page method-page">
    <section class="intro">
      <div class="t-title blinker kicker">Method</div>
      <RevealText tag="h1" class="t-display heading" :scroll="false">How the record is read, and where it stops.</RevealText>
    </section>

    <section class="mblock">
      <div class="grid">
        <div v-for="(s, i) in steps" :key="s.t" class="cell corners is-tight rv">
          <div class="t-micro n">{{ String(i + 1).padStart(3, "0") }}</div>
          <h2 class="t-title blinker">{{ s.t }}</h2>
          <p class="t-body">{{ s.d }}</p>
        </div>
      </div>
      <p v-if="summary" class="t-micro scale rv">This run: {{ num(summary.pixel_year_rows) }} pixel-year rows · {{ summary.lake_outlines }} outlines · {{ summary.lakes_with_usable_data }} with usable data · {{ summary.lakes_trend_tested }} tested · {{ summary.study_years[0] }}–{{ summary.study_years[1] }} · climate index: {{ summary.rain_adjust_source }}</p>
    </section>

    <section class="mblock limits" data-light>
      <RevealText tag="h2" class="t-heading">Limits</RevealText>
      <ol>
        <li v-for="(l, i) in limits" :key="i" class="rv"><span class="t-label">{{ String(i + 1).padStart(2, "0") }}</span><p class="t-text">{{ l }}</p></li>
      </ol>
    </section>

    <section class="mblock monitor">
      <h2 class="t-title blinker rv">Live satellite monitor</h2>
      <p v-if="!monitor" class="t-body rv">Monitor status unavailable.</p>
      <p v-else-if="!monitor.available" class="t-body rv">{{ monitor.message }}</p>
      <p v-else class="t-body rv">{{ monitor.items?.length ?? 0 }} lakes have a recent Sentinel-2 observation. See <code>/monitoring/latest</code> in the API.</p>
    </section>

    <section class="mblock credits">
      <h2 class="t-title blinker rv">Data and credits</h2>
      <ul class="t-body rv">
        <li>Pekel J-F, Cottam A, Gorelick N, Belward AS (2016). High-resolution mapping of global surface water and its long-term changes. Nature 540:418–422.</li>
        <li>Lake outlines: ATREE-CSEI via OpenCity (CC BY). Councillor names and phone numbers are dropped by the loader.</li>
        <li>No third-party basemap is loaded by default. If you add one (VITE_BASEMAP_STYLE), check its licence and attribution terms.</li>
      </ul>
    </section>

    <AppFooter />
  </div>
</template>

<style scoped>
.intro { padding: 18rem 1.6rem 8rem; }
.kicker { color: var(--color-yellow); margin-bottom: 3.2rem; }
.heading { max-width: 110rem; }
.mblock { margin: 0 1.6rem 12rem; }
.grid { display: grid; grid-template-columns: repeat(4, 1fr); border-top: 1px solid var(--color-grey-2); border-left: 1px solid var(--color-grey-2); }
.cell { padding: 3.2rem; min-height: 34rem; border-right: 1px solid var(--color-grey-2); border-bottom: 1px solid var(--color-grey-2); display: flex; flex-direction: column; gap: 2rem; }
.cell .n { color: var(--color-grey); }
.cell .t-title { color: var(--color-yellow); font-size: 1.6rem; }
.cell p { color: color-mix(in srgb, var(--color-creme) 75%, transparent); }
.scale { margin-top: 2.4rem; color: var(--color-grey); white-space: normal; line-height: 1.6; }
.limits { margin: 0 0 12rem; padding: 14.5rem 1.6rem 11.5rem; background: var(--color-creme); color: var(--color-black); }
.limits .t-heading { margin-bottom: 7.5rem; }
.limits ol { border-top: 1px solid color-mix(in srgb, var(--color-black) 20%, transparent); }
.limits li { display: grid; grid-template-columns: 13.2rem 1fr; padding: 3.2rem 0; border-bottom: 1px solid color-mix(in srgb, var(--color-black) 20%, transparent); }
.limits li p { max-width: 90rem; font-size: 2.8rem; line-height: 1.2; letter-spacing: -0.01em; }
.monitor, .credits { max-width: 90rem; }
.monitor .t-title, .credits .t-title { margin-bottom: 2.4rem; }
.monitor code { font-family: var(--font-f-primary); color: var(--color-yellow); }
.credits ul { display: flex; flex-direction: column; gap: 1.2rem; color: color-mix(in srgb, var(--color-creme) 75%, transparent); }
@media (width <= 600px) {
  .intro { padding: 12rem 1.2rem 5rem; }
  .mblock { margin: 0 1.2rem 8rem; }
  .grid { grid-template-columns: 1fr; }
  .cell { min-height: 0; }
  .limits { padding: 10rem 1.2rem 6rem; }
  .limits li { grid-template-columns: 4rem 1fr; }
  .limits li p { font-size: 1.8rem; }
}
</style>
