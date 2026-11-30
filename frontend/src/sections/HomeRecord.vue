<script setup lang="ts">
// Pinned three-step slider (300svh): 001 winners and losers, 002 persistent loss, 003 step changes.
// The background is the study area on real Sentinel-2 imagery (greyed) with the pixel-level change
// map on top; each step pans the map and switches the change layers and the HUD reticles.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { ChangePoint, LakeListItem, LakesGeoJSON, Summary } from "@/lib/api";
import { changeLayers, parseWindow, type LayerContext } from "@/lib/waterLayers";
import { drawRasterInView, drawSatellite, fitZoom, project, viewFor, type View } from "@/lib/satellite";
import { DIRECTION_COLOR, num, shortName, signed } from "@/lib/format";
import { gsap, ScrollTrigger, getLenis, reducedMotion } from "@/lib/motion";
import RevealText from "@/components/RevealText.vue";

const props = defineProps<{ summary: Summary | null; ctx: LayerContext | null; lakes: LakeListItem[]; geo: LakesGeoJSON | null; changepoints: ChangePoint[] }>();

const SENSOR_EVENTS: Record<number, string> = { 2003: "L7 SLC failure", 2011: "L5 ends", 2013: "L8 launch", 2021: "L9" };
const slider = ref<HTMLElement>();
const active = ref(0);
const progress = ref(0);

const steps = [
  { title: "001 · Winners and losers", text: "Every lake with enough usable years gets a trend test. Most show no clear trend; the decliners outnumber the gainers." },
  { title: "002 · Persistent loss", text: "These lakes lost more than 20 points of water cover in every early-versus-late window we compared, however the years are sliced." },
  { title: "003 · Step changes", text: "Some lakes change in one step rather than gradually. Steps that bunch at a Landsat sensor change deserve a second look against imagery." },
];

const S = computed(() => props.summary);
const split = computed(() => {
  const s = S.value;
  if (!s) return null;
  const tot = Math.max(1, s.lakes_trend_tested);
  return [
    { k: "Decline", n: s.significant_decline, c: DIRECTION_COLOR.decline },
    { k: "No clear trend", n: s.no_clear_trend, c: DIRECTION_COLOR.none },
    { k: "Increase", n: s.significant_increase, c: DIRECTION_COLOR.increase },
  ].map((d) => ({ ...d, w: (d.n / tot) * 100 }));
});
const persistent = computed(() => props.lakes.filter((l) => l.persistent_loss).sort((a, b) => (a.change_ha ?? 0) - (b.change_ha ?? 0)));
const windows = computed(() => {
  const s = S.value;
  if (!s) return [];
  const m = Math.max(1, ...s.window_net_change_ha.map(Math.abs));
  return s.window_labels.map((l, i) => ({ l, v: s.window_net_change_ha[i], w: (Math.abs(s.window_net_change_ha[i]) / m) * 100 }));
});
const sigSteps = computed(() => props.changepoints.filter((c) => c.cp_year != null && c.cp_p != null && c.cp_p < 0.05));
const hist = computed(() => {
  const ys = sigSteps.value.map((c) => c.cp_year as number);
  const a = 1988, z = 2021;
  const counts = new Map<number, number>();
  ys.forEach((y) => counts.set(y, (counts.get(y) ?? 0) + 1));
  const max = Math.max(1, ...counts.values());
  return { a, z, max, bars: [...counts.entries()].map(([y, n]) => ({ y, n })) };
});

// ---- background map ----
const bgSat = ref<HTMLCanvasElement>();
const bgLost = ref<HTMLCanvasElement>();
const bgGained = ref<HTMLCanvasElement>();
const bgKept = ref<HTMLCanvasElement>();
const box = ref({ w: 1100, h: 800 });
const view = ref<View | null>(null);

const lakeBounds = computed(() => {
  const L = props.lakes.filter((l) => Number.isFinite(l.lon) && Number.isFinite(l.lat));
  if (!L.length) return { west: 77.45, south: 12.83, east: 77.78, north: 13.12 };
  return { west: Math.min(...L.map((l) => l.lon)), east: Math.max(...L.map((l) => l.lon)), south: Math.min(...L.map((l) => l.lat)), north: Math.max(...L.map((l) => l.lat)) };
});

let drawToken = 0;
async function drawBackground() {
  const s = bgSat.value, cs = [bgLost.value, bgGained.value, bgKept.value];
  if (!s || cs.some((c) => !c) || !props.lakes.length) return;
  const { w, h } = box.value;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const b = lakeBounds.value;
  const v = viewFor([(b.west + b.east) / 2, (b.south + b.north) / 2], fitZoom(b, w, h, 0.05), w, h);
  view.value = v;
  const token = ++drawToken;
  for (const c of [s, ...cs] as HTMLCanvasElement[]) { c.width = Math.round(w * dpr); c.height = Math.round(h * dpr); }
  await drawSatellite(s, v, dpr, () => token === drawToken);
  if (!props.ctx || token !== drawToken) return;
  const [ew, lw] = parseWindow(props.summary?.window_labels?.[0]);
  const layers = await changeLayers(props.ctx.years, ew, lw);
  if (!layers || token !== drawToken) return;
  ([[bgLost.value, layers.lost], [bgGained.value, layers.gained], [bgKept.value, layers.kept]] as const).forEach(([c, img]) => {
    const g = c!.getContext("2d")!;
    g.imageSmoothingEnabled = true; // the city view shrinks 30 m pixels below one screen pixel
    drawRasterInView(g, img, props.ctx!.info.bounds, v, dpr);
  });
}

type Mark = { id: number; x: number; y: number; kind: "loss" | "gain" | "step"; label?: string; sub?: string };
const at = (lon: number, lat: number) => (view.value ? project(view.value, lon, lat) : [0, 0]);
const big = (l: LakeListItem) => l.area_ha >= 10;
const marks = computed<Mark[][]>(() => {
  if (!view.value) return [[], [], []];
  const tested = props.lakes.filter((l) => l.tested && l.slope_pp_yr != null);
  const dec = tested.filter((l) => l.direction === "decline").sort((a, b) => a.slope_pp_yr! - b.slope_pp_yr!);
  const inc = tested.filter((l) => l.direction === "increase").sort((a, b) => b.slope_pp_yr! - a.slope_pp_yr!);
  const named = new Set([...dec.filter(big).slice(0, 3), ...inc.filter(big).slice(0, 3)].map((l) => l.lake_id));
  const m0 = [...dec, ...inc].map((l) => {
    const [x, y] = at(l.lon, l.lat);
    return { id: l.lake_id, x, y, kind: l.direction === "decline" ? "loss" : "gain", label: named.has(l.lake_id) ? shortName(l.name, 22) : undefined, sub: named.has(l.lake_id) ? `${signed(l.slope_pp_yr, 1)} pts/yr` : undefined } as Mark;
  });
  const m1 = persistent.value.map((l) => {
    const [x, y] = at(l.lon, l.lat);
    return { id: l.lake_id, x, y, kind: "loss", label: big(l) ? shortName(l.name, 22) : undefined, sub: big(l) ? `${signed(l.change_ha, 0)} ha` : undefined } as Mark;
  });
  const byId = new Map(props.lakes.map((l) => [l.lake_id, l]));
  const stepsBig = new Set([...sigSteps.value].sort((a, b) => b.area_ha - a.area_ha).slice(0, 4).map((c) => c.lake_id));
  const m2 = sigSteps.value.flatMap((c) => {
    const l = byId.get(c.lake_id);
    if (!l) return [];
    const [x, y] = at(l.lon, l.lat);
    return [{ id: c.lake_id, x, y, kind: "step", label: stepsBig.has(c.lake_id) ? shortName(c.name, 22) : undefined, sub: stepsBig.has(c.lake_id) ? `step in ${c.cp_year}` : undefined } as Mark];
  });
  return [m0, m1, m2];
});

function measure() {
  const w = window.innerWidth, h = window.innerHeight;
  box.value = w <= 600 ? { w: w * 1.1, h: h * 0.62 } : { w: w * 0.62, h: h * 0.9 };
}
let resizeT: number | undefined;
const onResize = () => { clearTimeout(resizeT); resizeT = window.setTimeout(() => { measure(); drawBackground(); }, 200); };

function go(i: number) {
  const st = trigger;
  if (!st) return;
  const y = st.start + ((i + 0.5) / steps.length) * (st.end - st.start);
  const l = getLenis();
  l ? l.scrollTo(y, { duration: 1.2 }) : window.scrollTo({ top: y, behavior: "smooth" });
}

let trigger: ScrollTrigger | null = null;
watch(() => [props.ctx, props.lakes.length, props.summary], async () => { await nextTick(); drawBackground(); });
onMounted(() => {
  measure();
  drawBackground();
  window.addEventListener("resize", onResize);
  trigger = ScrollTrigger.create({
    trigger: slider.value!, start: "top top", end: "bottom bottom",
    onUpdate: (self) => {
      const f = self.progress * steps.length;
      const i = Math.min(steps.length - 1, Math.floor(f));
      progress.value = Math.min(1, f - i);
      if (i !== active.value) {
        active.value = i;
        if (!reducedMotion()) {
          const slide = slider.value!.querySelectorAll(".slide")[i];
          gsap.fromTo(slide.querySelectorAll(".rv"), { autoAlpha: 0, y: 24 }, { autoAlpha: 1, y: 0, duration: 0.8, ease: "power4.out", stagger: 0.06 });
        }
      }
    },
  });
});
onBeforeUnmount(() => { trigger?.kill(); window.removeEventListener("resize", onResize); });
</script>

<template>
  <section class="harvester">
    <div class="head">
      <RevealText tag="h2" class="heading t-display">Reading the record lake by lake</RevealText>
      <RevealText tag="p" class="text t-text">Thirty-four years of water cover, tested one lake at a time.</RevealText>
    </div>
    <div ref="slider" class="slider">
      <div class="container">
        <ul class="nav">
          <li v-for="(s, i) in steps" :key="i" class="item" :class="{ 'is-active': active === i }">
            <button class="button" :aria-label="s.title" data-cursor="Go" @click="go(i)">
              <div class="indicator"><div class="progress" :style="{ transform: `scaleY(${active === i ? progress : active > i ? 1 : 0})` }" /></div>
            </button>
          </li>
        </ul>
        <div class="background" aria-hidden="true">
          <div class="map" :class="`is-step-${active}`" :style="{ width: `${box.w}px`, height: `${box.h}px` }">
            <canvas ref="bgSat" class="bg bg-sat" />
            <canvas ref="bgKept" class="bg bg-kept" />
            <canvas ref="bgGained" class="bg bg-gained" />
            <canvas ref="bgLost" class="bg bg-lost" />
            <div class="scan" />
            <span class="map-corner is-tl" /><span class="map-corner is-tr" /><span class="map-corner is-bl" /><span class="map-corner is-br" />
            <div class="map-hud t-micro">
              <span>{{ ["Trend per lake", "Persistent loss", "Step changes"][active] }}</span>
              <span class="map-hud-sub">Sentinel-2 2023 · JRC change {{ parseWindow(summary?.window_labels?.[0]).map((w) => w.join("–")).join(" → ") }}</span>
            </div>
            <div v-for="(set, si) in marks" :key="si" class="marks" :class="{ 'is-on': active === si }">
              <div v-for="m in set" :key="m.id" class="mk" :class="[`is-${m.kind}`, { 'has-label': m.label }]" :style="{ left: `${m.x}px`, top: `${m.y}px` }">
                <span class="mk-box" />
                <template v-if="m.label">
                  <span class="mk-line" />
                  <span class="mk-label t-micro"><span>{{ m.label }}</span><b>{{ m.sub }}</b></span>
                </template>
              </div>
            </div>
          </div>
        </div>
        <div class="slides">
          <!-- 001 -->
          <div class="slide" :class="{ 'is-active': active === 0 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[0].title }}</h3>
              <p class="text t-text rv">{{ steps[0].text }}</p>
            </div>
            <div class="component">
              <div class="window w-a rv">
                <div class="w-title t-micro">Trend split</div>
                <div class="w-body">
                  <div class="bignum"><span>{{ S?.significant_decline ?? "—" }}</span><small class="t-micro">decline</small></div>
                  <div class="bar"><span v-for="d in split ?? []" :key="d.k" :style="{ width: d.w + '%', background: d.c }" :title="`${d.k}: ${d.n}`" /></div>
                  <ul class="keys t-micro"><li v-for="d in split ?? []" :key="d.k"><i :style="{ background: d.c }" />{{ d.k }} {{ d.n }}</li></ul>
                </div>
                <div class="w-sub t-micro">Mann–Kendall p &lt; 0.05 · {{ S?.lakes_trend_tested ?? "—" }} lakes tested</div>
              </div>
              <div class="window w-b rv">
                <div class="w-title t-micro">By chance</div>
                <div class="w-body">
                  <div class="bignum is-s"><span>≈{{ S ? num(S.expected_false_positives_at_alpha, 1) : "—" }}</span></div>
                  <p class="t-micro note">significant results expected from chance alone. After FDR control: {{ S?.significant_decline_fdr ?? "—" }} decline, {{ S?.significant_increase_fdr ?? "—" }} increase.</p>
                </div>
              </div>
            </div>
          </div>
          <!-- 002 -->
          <div class="slide" :class="{ 'is-active': active === 1 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[1].title }}</h3>
              <p class="text t-text rv">{{ steps[1].text }}</p>
            </div>
            <div class="component">
              <div class="window w-a rv">
                <div class="w-title t-micro">Persistent loss · {{ persistent.length }}</div>
                <ol class="w-body list">
                  <li v-for="l in persistent.slice(0, 6)" :key="l.lake_id" class="t-micro"><span>{{ shortName(l.name, 24) }}</span><span class="neg">{{ signed(l.change_ha, 0) }} ha</span></li>
                  <li v-if="!persistent.length" class="t-micro">None</li>
                </ol>
              </div>
              <div class="window w-b rv">
                <div class="w-title t-micro">Net change, 3 windows</div>
                <div class="w-body">
                  <div v-for="w in windows" :key="w.l" class="wrow">
                    <div class="t-micro lab">{{ w.l }}</div>
                    <div class="track"><span :style="{ width: w.w + '%', background: w.v < 0 ? 'var(--color-red)' : 'var(--color-green)' }" /></div>
                    <div class="t-micro val">{{ signed(w.v, 0) }} ha</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <!-- 003 -->
          <div class="slide" :class="{ 'is-active': active === 2 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[2].title }}</h3>
              <p class="text t-text rv">{{ steps[2].text }}</p>
            </div>
            <div class="component">
              <div class="window w-a rv">
                <div class="w-title t-micro">Change points · {{ sigSteps.length }}</div>
                <svg class="w-body hist" viewBox="0 0 340 160" aria-label="Number of significant step changes by year">
                  <line v-for="y in Object.keys(SENSOR_EVENTS)" :key="y" :x1="((+y - hist.a) / (hist.z - hist.a)) * 320 + 10" :x2="((+y - hist.a) / (hist.z - hist.a)) * 320 + 10" y1="10" y2="140" class="ev" />
                  <rect v-for="b in hist.bars" :key="b.y" :x="((b.y - hist.a) / (hist.z - hist.a)) * 320 + 6" :y="140 - (b.n / hist.max) * 120" width="8" :height="(b.n / hist.max) * 120" class="hb" />
                  <text x="10" y="156" class="ax">{{ hist.a }}</text><text x="330" y="156" class="ax" text-anchor="end">{{ hist.z }}</text>
                </svg>
                <div class="w-sub t-micro"><i class="evkey" />Landsat sensor events</div>
              </div>
              <div class="window w-b rv">
                <div class="w-title t-micro">Caution</div>
                <div class="w-body"><p class="t-micro note">A step is a statistical break, not a cause. Lakes under about 10 ha are only a few dozen pixels at 30 m and are noisy.</p></div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.harvester { background: var(--color-black-5); }
.head { width: 64.4rem; margin: 0 auto; padding: 15rem 0 10svh; }
.heading { margin-bottom: 5.5rem; }
.head .text { width: 31.4rem; margin-left: auto; }
.slider { position: relative; height: 300svh; }
.container { position: sticky; top: 0; height: 100svh; display: flex; justify-content: center; align-items: center; overflow: hidden; }
.background { position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; }
.map { position: relative; flex: none; overflow: hidden; transition: transform 1.4s var(--ease-in-out-quart); }
.map.is-step-0, .map.is-step-2 { transform: translateX(-14vw); }
.map.is-step-1 { transform: translateX(14vw); }
.bg { position: absolute; inset: 0; width: 100%; height: 100%; transition: opacity 0.9s var(--ease-in-out-cubic); }
.bg-sat { filter: grayscale(1) brightness(0.42) contrast(1.15); mask-image: radial-gradient(ellipse 72% 70% at 50% 50%, #000 55%, transparent 100%); -webkit-mask-image: radial-gradient(ellipse 72% 70% at 50% 50%, #000 55%, transparent 100%); }
.bg-kept { opacity: 0.35; }
.bg-gained, .bg-lost { opacity: 0; filter: drop-shadow(0 0 3px currentColor); }
.bg-lost { color: var(--color-red); }
.bg-gained { color: var(--color-green); }
.is-step-0 .bg-lost, .is-step-0 .bg-gained { opacity: 1; }
.is-step-1 .bg-lost { opacity: 1; }
.is-step-1 .bg-kept, .is-step-2 .bg-kept { opacity: 0.55; }
.scan { position: absolute; left: 0; right: 0; top: 0; height: 18%; background: linear-gradient(to bottom, transparent, color-mix(in srgb, var(--color-yellow) 3%, transparent) 85%, color-mix(in srgb, var(--color-yellow) 14%, transparent)); border-bottom: 1px solid color-mix(in srgb, var(--color-yellow) 30%, transparent); animation: scan 7s linear infinite; pointer-events: none; }
@keyframes scan { from { transform: translateY(-100%); } to { transform: translateY(560%); } }
.map-corner { position: absolute; width: 1.6rem; height: 1.6rem; border: 0 solid color-mix(in srgb, var(--color-creme) 50%, transparent); }
.map-corner.is-tl { left: 0; top: 0; border-width: 1px 0 0 1px; }
.map-corner.is-tr { right: 0; top: 0; border-width: 1px 1px 0 0; }
.map-corner.is-bl { left: 0; bottom: 0; border-width: 0 0 1px 1px; }
.map-corner.is-br { right: 0; bottom: 0; border-width: 0 1px 1px 0; }
.map-hud { position: absolute; left: 2.4rem; top: 2rem; display: flex; flex-direction: column; gap: 0.4rem; color: var(--color-yellow); }
.map-hud-sub { color: color-mix(in srgb, var(--color-creme) 55%, transparent); }
.marks { position: absolute; inset: 0; opacity: 0; transition: opacity 0.6s linear; }
.marks.is-on { opacity: 1; }
.mk { position: absolute; width: 0; height: 0; color: var(--color-red); }
.mk.is-gain { color: var(--color-green); }
.mk.is-step { color: var(--color-yellow); }
.mk-box { position: absolute; left: -0.5rem; top: -0.5rem; width: 1rem; height: 1rem; border: 1px solid currentColor; }
.mk.has-label .mk-box { left: -1.1rem; top: -1.1rem; width: 2.2rem; height: 2.2rem; }
.mk.has-label .mk-box::after { content: ""; position: absolute; left: 50%; top: 50%; width: 0.4rem; height: 0.4rem; margin: -0.2rem; background: currentColor; animation: 1s step-start infinite blink; }
.marks.is-on .mk-box { animation: mk-in 0.6s steps(3) both; }
@keyframes mk-in { from { transform: scale(2.4); opacity: 0; } to { transform: scale(1); opacity: 1; } }
.mk-line { position: absolute; left: 1.1rem; top: 0; width: 2.6rem; height: 1px; background: currentColor; }
.mk-label { position: absolute; left: 3.7rem; top: -1.5rem; display: flex; flex-direction: column; gap: 0.2rem; padding: 0.5rem 0.9rem; white-space: nowrap; background: color-mix(in srgb, var(--color-black) 80%, transparent); border: 1px solid color-mix(in srgb, currentColor 40%, transparent); }
.mk-label span { color: var(--color-creme); }
.mk-label b { font-weight: 400; }
.nav { position: absolute; right: 9rem; z-index: 3; }
.button { display: flex; align-items: center; height: 4rem; padding: 0 1rem; }
.indicator { width: 0.3rem; height: 0.3rem; background: color-mix(in srgb, var(--color-creme) 50%, transparent); transition: height 1s ease-in-out; }
.is-active .indicator { height: 4rem; }
.indicator .progress { height: 100%; background: var(--color-yellow); transform-origin: top; transform: scaleY(0); }
.slides { position: relative; width: 100%; height: 100svh; z-index: 2; }
.slide { position: absolute; inset: 0; opacity: 0; pointer-events: none; transition: opacity 0.6s linear; }
.slide.is-active { opacity: 1; pointer-events: auto; }
.content { position: absolute; bottom: 15svh; width: 38rem; }
.slide:nth-child(odd) .content { left: 14.8rem; }
.slide:nth-child(even) .content { right: 21.4rem; }
.title { color: var(--color-yellow); margin-bottom: 2.4rem; }

.component { position: absolute; inset: 0; pointer-events: none; }
.window { position: absolute; pointer-events: auto; }
.w-a { width: 40rem; min-height: 26rem; top: 16svh; }
.w-b { width: 32rem; min-height: 18rem; top: 46svh; }
.slide:nth-child(odd) .w-a { right: 22rem; }
.slide:nth-child(odd) .w-b { right: 52rem; }
.slide:nth-child(even) .w-a { left: 14.8rem; }
.slide:nth-child(even) .w-b { left: 46rem; top: 52svh; }
.w-body { padding: 6rem 2.4rem 6rem; }
.bignum { display: flex; align-items: baseline; gap: 1.2rem; font-family: var(--font-f-secondary); font-size: 8rem; line-height: 0.9; letter-spacing: -0.03em; color: var(--color-red); margin-bottom: 2rem; }
.bignum.is-s { font-size: 6.4rem; color: var(--color-creme); }
.bignum small { color: var(--color-grey); letter-spacing: 0; }
.content .text { text-shadow: 0 0 1.2rem var(--color-black-5), 0 0 2.4rem var(--color-black-5); }
.bar { display: flex; height: 1.2rem; gap: 2px; margin-bottom: 1.6rem; }
.bar span { display: block; height: 100%; }
.keys { display: flex; flex-wrap: wrap; gap: 1.2rem; color: var(--color-grey); }
.keys i { display: inline-block; width: 0.6rem; height: 0.6rem; margin-right: 0.6rem; }
.note { white-space: normal; line-height: 1.6; color: color-mix(in srgb, var(--color-creme) 70%, transparent); }
.list { display: flex; flex-direction: column; gap: 1rem; }
.list li { display: flex; justify-content: space-between; gap: 1.6rem; padding-bottom: 0.8rem; border-bottom: 1px solid var(--color-grey-2); }
.neg { color: var(--color-red); }
.wrow { display: grid; grid-template-columns: 1fr; gap: 0.6rem; margin-bottom: 1.4rem; }
.wrow .lab { color: var(--color-grey); }
.track { height: 0.6rem; background: var(--color-grey-2); }
.track span { display: block; height: 100%; }
.hist { width: 100%; height: auto; padding-top: 5rem; }
.hb { fill: var(--color-yellow); }
.ev { stroke: var(--color-red); stroke-dasharray: 2 3; }
.ax { fill: var(--color-grey); font-family: var(--font-f-primary); font-size: 10px; }
.evkey { display: inline-block; width: 1.2rem; height: 0; border-top: 1px dashed var(--color-red); }

@media (width <= 600px) {
  .head { width: auto; margin: 0 1.2rem; padding: 10rem 0 5rem; }
  .heading { margin-bottom: 2rem; }
  .head .text { width: auto; }
  .nav { right: 1.2rem; }
  .map.is-step-0, .map.is-step-1, .map.is-step-2 { transform: translateY(-4svh); }
  .mk-label, .mk-line { display: none; }
  .button { height: 3rem; }
  .is-active .indicator { height: 3rem; }
  .content, .slide:nth-child(odd) .content, .slide:nth-child(even) .content { inset: auto 2.4rem 1.2rem 1.2rem; width: auto; }
  .w-a, .slide:nth-child(odd) .w-a, .slide:nth-child(even) .w-a { left: 1.2rem; right: 4rem; width: auto; top: 8svh; min-height: 0; }
  .w-b { display: none; }
  .w-body { padding: 4.4rem 1.2rem 4.4rem; }
  .bignum { font-size: 5rem; }
}
</style>
