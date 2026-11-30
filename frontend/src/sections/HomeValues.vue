<script setup lang="ts">
// Creme section: "satellites, statistics and scale". Each block pairs a short explanation with a
// live graphic in a chamfered black card: the latest water map, every tested lake's trend with
// its 95% interval, and one persistent-loss lake as raw 30 m pixels, stepped year by year on scroll.
import { computed, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { LakeListItem, LakesGeoJSON, Summary } from "@/lib/api";
import { layer, type LayerContext } from "@/lib/waterLayers";
import { drawRasterInView, drawSatellite, project, unproject, viewFor, type View } from "@/lib/satellite";
import { CARD_FRAMES } from "@/lib/shapes";
import { DIRECTION_COLOR, num, pct } from "@/lib/format";
import { gsap, revealUp, ScrollTrigger } from "@/lib/motion";
import BaseButton from "@/components/BaseButton.vue";
import RevealText from "@/components/RevealText.vue";

const props = defineProps<{ summary: Summary | null; ctx: LayerContext | null; lakes: LakeListItem[]; geo: LakesGeoJSON | null }>();

const root = ref<HTMLElement>();
const mapCanvas = ref<HTMLCanvasElement>();
const lastYear = computed(() => props.ctx?.years.at(-1) ?? null);

// Card 1: real Sentinel-2 imagery around the largest lake, with that year's JRC water in yellow on top.
const cardLake = computed(() => [...props.lakes].sort((a, b) => b.area_ha - a.area_ha)[0]);
async function drawMap() {
  const c = mapCanvas.value, y = lastYear.value, L = cardLake.value;
  if (!c || !L) return;
  const W = 776, H = 830, dpr = c.width / W;
  const z = 14.2 - Math.log2(Math.max(1, Math.sqrt(L.area_ha / 60)));
  const v = viewFor([L.lon, L.lat], z, W, H);
  await drawSatellite(c, v, dpr);
  if (y == null || !props.ctx) return;
  const img = await layer(y, "yellow").catch(() => null);
  if (!img) return;
  const b = props.ctx.info.bounds;
  const [x0, y0] = project(v, b.west, b.north), [x1, y1] = project(v, b.east, b.south);
  const g = c.getContext("2d")!;
  g.imageSmoothingEnabled = false;
  g.globalAlpha = 0.6;
  g.drawImage(img, x0 * dpr, y0 * dpr, (x1 - x0) * dpr, (y1 - y0) * dpr);
  g.globalAlpha = 1;
}

// ranked trends: one horizontal tick per tested lake, sorted by slope
const ranked = computed(() => props.lakes.filter((l) => l.tested && l.slope_pp_yr != null).sort((a, b) => a.slope_pp_yr! - b.slope_pp_yr!));
const rankScale = computed(() => {
  const m = Math.max(1, ...ranked.value.flatMap((l) => [Math.abs(l.slope_lo ?? 0), Math.abs(l.slope_hi ?? 0)]));
  return (v: number) => 388 + (v / m) * 300;
});

// Card 3: one lake at the scale the pipeline works at. Every square is one 30 m JRC pixel; scrolling
// past the card steps through the years, so each frame is one year of pixel rows for this lake.
const scaleCanvas = ref<HTMLCanvasElement>();
const scaleAsset = ref<HTMLElement>();
const scaleLake = computed(() => [...props.lakes].filter((l) => l.persistent_loss).sort((a, b) => b.area_ha - a.area_ha)[0] ?? cardLake.value);
const years = computed(() => props.ctx?.years.filter((y) => y >= 1988) ?? []);
const scaleIdx = ref(0);
const scaleYear = computed(() => years.value[scaleIdx.value] ?? null);
const scaleWater = ref<number | null>(null);
const SW = 776, SH = 830;
let scaleBase: HTMLCanvasElement | null = null;
let scaleView: View | null = null;
let scaleDpr = 2;

async function prepScale() {
  const c = scaleCanvas.value, L = scaleLake.value;
  if (!c || !L) return;
  scaleDpr = c.width / SW;
  scaleView = viewFor([L.lon, L.lat], 15.6 - Math.log2(Math.max(1, Math.sqrt(L.area_ha / 64))), SW, SH);
  const base = document.createElement("canvas");
  base.width = c.width; base.height = c.height;
  await drawSatellite(base, scaleView, scaleDpr);
  scaleBase = base;
  drawScale();
}

let drawing = 0;
async function drawScale() {
  const c = scaleCanvas.value, v = scaleView, y = scaleYear.value;
  if (!c || !v || !scaleBase || !props.ctx) return;
  const token = ++drawing;
  const img = y != null ? await layer(y, "yellow").catch(() => null) : null;
  if (token !== drawing) return;
  const g = c.getContext("2d", { willReadFrequently: true })!;
  const d = scaleDpr, b = props.ctx.info.bounds;
  g.globalAlpha = 1;
  g.drawImage(scaleBase, 0, 0);
  g.fillStyle = "rgba(19,20,14,0.35)";
  g.fillRect(0, 0, c.width, c.height);
  if (img) {
    g.imageSmoothingEnabled = false;
    g.globalAlpha = 0.72;
    drawRasterInView(g, img, b, v, d);
    g.globalAlpha = 1;
    // count this year's water pixels in view (sampled from the source crop)
    const [lw, ln] = unproject(v, 0, 0), [le, ls] = unproject(v, SW, SH);
    const W = img.width, H = img.height;
    const c0 = Math.max(0, Math.floor(((lw - b.west) / (b.east - b.west)) * W)), c1 = Math.min(W, Math.ceil(((le - b.west) / (b.east - b.west)) * W));
    const r0 = Math.max(0, Math.floor(((b.north - ln) / (b.north - b.south)) * H)), r1 = Math.min(H, Math.ceil(((b.north - ls) / (b.north - b.south)) * H));
    if (c1 > c0 && r1 > r0) {
      const px = img.getContext("2d", { willReadFrequently: true })!.getImageData(c0, r0, c1 - c0, r1 - r0).data;
      let n = 0;
      for (let i = 3; i < px.length; i += 4) if (px[i]) n++;
      scaleWater.value = n;
    }
  }
  // the 30 m pixel grid itself
  const W = img?.width ?? props.ctx.info.shape[1], H = img?.height ?? props.ctx.info.shape[0];
  const dx = (b.east - b.west) / W, dy = (b.north - b.south) / H;
  const [lw, ln] = unproject(v, 0, 0), [le, ls] = unproject(v, SW, SH);
  g.strokeStyle = "rgba(244,243,232,0.09)";
  g.lineWidth = 1;
  g.beginPath();
  for (let i = Math.ceil((lw - b.west) / dx); b.west + i * dx <= le; i++) { const [x] = project(v, b.west + i * dx, ln); g.moveTo(Math.round(x * d) + 0.5, 0); g.lineTo(Math.round(x * d) + 0.5, c.height); }
  for (let j = Math.ceil((b.north - ln) / dy); b.north - j * dy >= ls; j++) { const [, yy] = project(v, lw, b.north - j * dy); g.moveTo(0, Math.round(yy * d) + 0.5); g.lineTo(c.width, Math.round(yy * d) + 0.5); }
  g.stroke();
}

const cleanups: (() => void)[] = [];
onMounted(() => {
  drawMap();
  prepScale();
  if (scaleAsset.value) {
    const st = ScrollTrigger.create({
      trigger: scaleAsset.value, start: "top 75%", end: "bottom 25%",
      onUpdate: (s) => {
        const n = years.value.length;
        const i = Math.min(n - 1, Math.max(0, Math.round(s.progress * (n - 1))));
        if (i !== scaleIdx.value) { scaleIdx.value = i; drawScale(); }
      },
    });
    cleanups.push(() => st.kill());
  }
  const el = root.value!;
  el.querySelectorAll(".block").forEach((b) => {
    cleanups.push(revealUp(b.querySelectorAll(".rv"), b));
    const asset = b.querySelector(".asset");
    if (asset) {
      const tw = gsap.fromTo(asset, { clipPath: "inset(12% 12% 12% 12%)", scale: 1.06 }, { clipPath: "inset(0% 0% 0% 0%)", scale: 1, ease: "power4.out", duration: 1.6, scrollTrigger: { trigger: asset, start: "top 85%", once: true } });
      cleanups.push(() => { tw.scrollTrigger?.kill(); tw.kill(); });
    }
  });
});
watch(() => [lastYear.value, cardLake.value], drawMap);
watch(() => [scaleLake.value, props.ctx], prepScale);
onBeforeUnmount(() => cleanups.forEach((f) => f()));
</script>

<template>
  <section ref="root" class="values" data-light>
    <div class="container">
      <RevealText tag="h2" class="heading t-heading">LakeWatch is where satellites, statistics and scale meet.</RevealText>
      <div class="blocks">
        <div class="block">
          <div class="content">
            <h3 class="title t-title blinker rv">Satellites</h3>
            <p class="text t-body rv">Yearly maps from the JRC Global Surface Water record (Pekel et al., 2016) label every 30 m pixel as land, seasonal or permanent water. The card shows {{ lastYear ?? "the latest year" }}. Years without usable observations are left out, not filled in.</p>
            <div class="rv"><BaseButton to="/atlas" variant="dark">Open the atlas</BaseButton></div>
          </div>
          <div class="asset" :style="{ maskImage: CARD_FRAMES[0], WebkitMaskImage: CARD_FRAMES[0] }">
            <canvas ref="mapCanvas" width="1552" height="1660" class="art" />
            <div class="asset-hud t-micro"><span class="blinker is-soft">{{ cardLake?.name ?? "Lake" }} · water {{ lastYear ?? "----" }}</span></div>
          </div>
        </div>

        <div class="block">
          <div class="content">
            <h3 class="title t-title blinker rv">Statistics</h3>
            <p class="text t-body rv">Each lake gets a Theil–Sen slope with a 95% interval, a Mann–Kendall test with false-discovery control, a block bootstrap and a Pettitt step test. Eight sensitivity re-runs check that the answer survives other analysis choices.</p>
            <div class="rv"><BaseButton to="/insights" variant="dark">See the insights</BaseButton></div>
          </div>
          <div class="asset" :style="{ maskImage: CARD_FRAMES[1], WebkitMaskImage: CARD_FRAMES[1] }">
            <svg class="art" viewBox="0 0 776 830" preserveAspectRatio="none" aria-label="Trend of every tested lake with its 95% interval">
              <line x1="388" x2="388" y1="110" y2="760" class="zero" />
              <g v-for="(l, i) in ranked" :key="l.lake_id" :transform="`translate(0 ${110 + (i + 0.5) * (650 / Math.max(1, ranked.length))})`">
                <line :x1="rankScale(l.slope_lo ?? l.slope_pp_yr!)" :x2="rankScale(l.slope_hi ?? l.slope_pp_yr!)" y1="0" y2="0" :stroke="DIRECTION_COLOR[l.direction]" stroke-opacity="0.45" :stroke-width="Math.max(1, Math.min(6, 400 / Math.max(1, ranked.length)))" />
                <rect :x="rankScale(l.slope_pp_yr!) - 3" y="-3" width="6" height="6" :fill="DIRECTION_COLOR[l.direction]" />
              </g>
              <text x="72" y="790" class="axis">Losing water</text>
              <text x="560" y="790" class="axis" text-anchor="end">Gaining water</text>
            </svg>
            <div class="asset-hud t-micro"><span class="blinker is-soft">Trend · {{ ranked.length }} tested lakes</span></div>
          </div>
        </div>

        <div class="block">
          <div class="content">
            <h3 class="title t-title blinker rv">Scale</h3>
            <p class="text t-body rv">PySpark turns {{ summary ? num(summary.pixel_year_rows) : "millions of" }} pixel-year records into one time series per lake, cross-checked against a NumPy version. The results are summed into loss ledgers by valley, custodian and ward.</p>
            <div class="rv"><BaseButton to="/ledger" variant="dark">Open the ledger</BaseButton></div>
          </div>
          <div ref="scaleAsset" class="asset" :style="{ maskImage: CARD_FRAMES[2], WebkitMaskImage: CARD_FRAMES[2] }">
            <canvas ref="scaleCanvas" width="1552" height="1660" class="art is-pixel" :aria-label="`${scaleLake?.name ?? 'Lake'}: yearly 30 m water pixels`" />
            <div class="asset-hud t-micro">
              <span class="blinker is-soft">{{ scaleLake?.name ?? "Lake" }} · {{ scaleYear ?? "----" }}</span>
              <span class="hud-sub">{{ scaleWater ?? "—" }} water pixels in view · 1 square = 30 m</span>
            </div>
            <div class="scale-foot t-micro">
              <div class="ticks"><i v-for="(y, i) in years" :key="y" :class="{ 'is-on': i <= scaleIdx, 'is-now': i === scaleIdx }" /></div>
              <div class="foot-row"><span>{{ years[0] ?? "" }}</span><span v-if="scaleLake">Water share {{ pct(scaleLake.early_share) }} → {{ pct(scaleLake.late_share) }}</span><span>{{ years.at(-1) ?? "" }}</span></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.values { color: var(--color-black); background: var(--color-creme); padding-bottom: 11.5rem; }
.container { margin: 0 1.6rem; }
.heading { width: 67rem; padding: 14.5rem 0 7.5rem; }
.blocks { overflow: hidden; }
.block { display: flex; align-items: center; }
.block:not(:first-child) { margin: 11.5rem 0 0; }
.block:nth-child(odd) .content { margin: 0 auto 0 13.2rem; }
.block:nth-child(even) { flex-direction: row-reverse; }
.block:nth-child(even) .content { margin: 0 20rem 0 auto; }
.content { width: 38rem; }
.title { margin-bottom: 2rem; }
.text { margin-bottom: 2.3rem; }
.asset { position: relative; width: 77.6rem; height: 83rem; flex: none; background: var(--color-black); color: var(--color-creme); mask-size: contain; -webkit-mask-size: contain; mask-repeat: no-repeat; -webkit-mask-repeat: no-repeat; mask-position: 50%; -webkit-mask-position: 50%; }
.art { position: absolute; inset: 0; width: 100%; height: 100%; }
.art.is-pixel { image-rendering: pixelated; }
.asset::before { content: ""; position: absolute; inset: 0; background-image: linear-gradient(to right, color-mix(in srgb, var(--color-creme) 5%, transparent) 1px, transparent 1px), linear-gradient(to bottom, color-mix(in srgb, var(--color-creme) 5%, transparent) 1px, transparent 1px); background-size: 2.07rem 2.07rem; z-index: 1; pointer-events: none; }
.asset-hud { position: absolute; left: 12rem; top: 3rem; z-index: 2; color: var(--color-yellow); }
.block:nth-child(2) .asset-hud { left: 3rem; top: 9rem; }
.block:nth-child(3) .asset-hud { left: 3rem; display: flex; flex-direction: column; gap: 0.6rem; }
.hud-sub { color: color-mix(in srgb, var(--color-creme) 70%, transparent); text-shadow: 0 0 0.8rem #000; }
.scale-foot { position: absolute; z-index: 2; left: 44rem; right: 3rem; bottom: 2.6rem; color: color-mix(in srgb, var(--color-creme) 70%, transparent); }
.ticks { display: flex; gap: 2px; height: 1.6rem; align-items: flex-end; margin-bottom: 0.8rem; }
.ticks i { flex: 1; height: 40%; background: color-mix(in srgb, var(--color-creme) 25%, transparent); transition: height 0.3s var(--ease-out-quart), background-color 0.3s linear; }
.ticks i.is-on { background: color-mix(in srgb, var(--color-yellow) 55%, transparent); }
.ticks i.is-now { height: 100%; background: var(--color-yellow); }
.foot-row { display: flex; justify-content: space-between; gap: 1rem; }
.zero { stroke: color-mix(in srgb, var(--color-creme) 30%, transparent); stroke-dasharray: 3 4; }
.axis { fill: var(--color-grey); font-family: var(--font-f-primary); font-size: 14px; text-transform: uppercase; }
@media (width <= 600px) {
  .container { margin: 0 1.2rem; }
  .heading { width: auto; padding: 14.5rem 0 4rem; }
  .block, .block:nth-child(even) { flex-direction: column; }
  .block:not(:first-child) { margin: 6.5rem 0 0; }
  .content, .block:nth-child(odd) .content, .block:nth-child(even) .content { order: 2; width: auto; margin: 0; }
  .asset { width: 35.1rem; height: 37.5rem; margin-bottom: 4rem; }
  .asset-hud { left: 4rem; top: 1.6rem; }
  .scale-foot { left: 1.6rem; right: 1.6rem; bottom: 1.2rem; }
  .foot-row span:nth-child(2) { display: none; }
}
</style>
