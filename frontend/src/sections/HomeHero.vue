<script setup lang="ts">
// Pinned, scroll-scrubbed hero (400svh), choreographed like the INVERSA home hero:
//  - opens full-bleed on real Sentinel-2 imagery of the lakes (scale 1.2 -> 1 after the loader)
//  - the stepped pixel mask closes in (mask-size 135% -> 64%), a grey colour filter and a dark
//    overlay come up, then the grid, every lake's marker and the early-decade JRC water (red) appear
//  - the steepest decliner gets the red "Loss hotspot" sonar, the steepest gainer the yellow one
//  - the mask opens again (64% -> 135%) and the map pans on to the pixel-level change map:
//    water lost (red), gained (green) and kept (creme) between the first and last decade,
//    with HUD tags on the named lakes that changed most
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { LakeListItem, LakesGeoJSON, Summary } from "@/lib/api";
import { changeLayers, layer, parseWindow, type LayerContext } from "@/lib/waterLayers";
import { drawRasterInView, drawSatellite, project, viewFor, type View } from "@/lib/satellite";
import { PIXEL_FRAME } from "@/lib/shapes";
import { gsap, ScrollTrigger, SplitText, reducedMotion } from "@/lib/motion";
import { pct, shortName } from "@/lib/format";
import { ui } from "@/lib/ui";
import BaseButton from "@/components/BaseButton.vue";
import EffectPulse from "@/components/EffectPulse.vue";

const props = defineProps<{ summary: Summary | null; ctx: LayerContext | null; lakes: LakeListItem[]; geo: LakesGeoJSON | null }>();

const section = ref<HTMLElement>();
const wrapper = ref<HTMLElement>();
const maskEl = ref<HTMLElement>();
const mapEl = ref<HTMLElement>();
const topEl = ref<HTMLElement>();
const sat = ref<HTMLCanvasElement>();
const early = ref<HTMLCanvasElement>();
const change = ref<HTMLCanvasElement>();
const heading = ref<HTMLElement>();
const size = ref({ w: 1600, h: 900 });
const view = ref<View | null>(null);

const years = computed(() => props.ctx?.years ?? []);
const windowPair = computed(() => parseWindow(props.summary?.window_labels?.[0]));
const earlyWindow = computed<[number, number]>(() => {
  const m = props.summary?.window_labels?.[0]?.match(/(\d{4})-(\d{4})/);
  return m ? [Number(m[1]), Number(m[2])] : [years.value[0] ?? 1988, (years.value[0] ?? 1988) + 9];
});

// Frame on the densest cluster of lakes, so the closed mask is full of them.
const focus = computed<[number, number]>(() => {
  const L = props.lakes.filter((l) => Number.isFinite(l.lon) && Number.isFinite(l.lat));
  if (!L.length) return [77.6, 12.97];
  let best = L[0], bestN = -1;
  for (const a of L) {
    const n = L.filter((b) => Math.abs(b.lon - a.lon) < 0.06 && Math.abs(b.lat - a.lat) < 0.035).length;
    if (n > bestN) { bestN = n; best = a; }
  }
  const near = L.filter((b) => Math.abs(b.lon - best.lon) < 0.06 && Math.abs(b.lat - best.lat) < 0.035);
  return [near.reduce((s, l) => s + l.lon, 0) / near.length, near.reduce((s, l) => s + l.lat, 0) / near.length];
});
const ZOOM = computed(() => (size.value.w <= 600 ? 12.4 : 13.2) + Math.log2(size.value.w / 1600));

const hot = computed(() => {
  const big = props.lakes.filter((l) => l.tested && l.area_ha >= 10 && l.slope_pp_yr != null);
  return {
    dec: big.filter((l) => l.direction === "decline").sort((a, b) => a.slope_pp_yr! - b.slope_pp_yr!)[0],
    inc: big.filter((l) => l.direction === "increase").sort((a, b) => b.slope_pp_yr! - a.slope_pp_yr!)[0],
  };
});

// map container is 200svh tall, from -100svh to +100svh; the view centre sits at its middle
const at = (lon: number, lat: number) => {
  const v = view.value;
  if (!v) return [0, 0];
  const [x, y] = project(v, lon, lat);
  return [x, y];
};
const dots = computed(() => props.lakes.filter((l) => l.direction === "decline" || l.direction === "increase").map((l) => {
  const [x, y] = at(l.lon, l.lat);
  return { id: l.lake_id, x, y, kind: l.direction === "decline" ? "loss" : "gain" };
}));
const markers = computed(() => {
  const out: { key: string; x: number; y: number; label: string; kind: "loss" | "gain" }[] = [];
  for (const [key, l, kind, txt] of [["dec", hot.value.dec, "loss", "Loss hotspot"], ["inc", hot.value.inc, "gain", "Water gain"]] as const) {
    if (!l) continue;
    const [x, y] = at(l.lon, l.lat);
    out.push({ key, x, y, kind, label: `${txt} · ${shortName(l.name, 20)}` });
  }
  return out;
});
// Final stage: HUD tags on the named lakes (>= 10 ha, significant trend) that end up on screen.
// The map ends translated by +h, so the visible band is the top half of the 2h-tall map.
const tags = computed(() => {
  if (!view.value) return [];
  const { w, h } = size.value;
  return props.lakes
    .filter((l) => l.tested && l.area_ha >= 10 && (l.direction === "decline" || l.direction === "increase") && l.slope_pp_yr != null)
    .map((l) => { const [x, y] = at(l.lon, l.lat); return { l, x, y }; })
    // keep clear of the slide text on the right (39rem wide, 8.2rem from the edge) and the header
    // (text box + a 20rem label = 67rem of a 160rem-wide viewport)
    .filter(({ x, y }) => x > w * 0.06 && x < w * 0.58 && y > h * 0.14 && y < h * 0.8)
    .sort((a, b) => Math.abs(b.l.slope_pp_yr!) - Math.abs(a.l.slope_pp_yr!))
    .slice(0, 5)
    .map(({ l, x, y }) => ({ id: l.lake_id, x, y, kind: l.direction === "decline" ? "loss" : "gain", name: shortName(l.name, 22), from: pct(l.early_share), to: pct(l.late_share) }));
});

let drawToken = 0;
async function render() {
  const s = sat.value, e = early.value, ch = change.value;
  if (!s || !e || !ch) return;
  const { w, h } = size.value;
  const dpr = Math.min(window.devicePixelRatio || 1, 2);
  const H = h * 2;
  const v = viewFor(focus.value, ZOOM.value, w, H);
  view.value = v;
  const token = ++drawToken;
  for (const c of [s, e, ch]) { c.width = Math.round(w * dpr); c.height = Math.round(H * dpr); }
  await drawSatellite(s, v, dpr, () => token === drawToken);
  if (props.ctx) {
    const [ew, lw] = parseWindow(props.summary?.window_labels?.[0]);
    const layers = await changeLayers(years.value, ew, lw);
    if (token !== drawToken) return;
    if (layers) {
      const g = ch.getContext("2d")!;
      g.imageSmoothingEnabled = false;
      drawRasterInView(g, layers.all, props.ctx.info.bounds, v, dpr);
    }
  }
  // early-decade JRC water, averaged so the red intensity is "share of early years with water"
  if (!props.ctx) return;
  const [a, z] = earlyWindow.value;
  const imgs = (await Promise.all(years.value.filter((y) => y >= a && y <= z).map((y) => layer(y, "loss").catch(() => null)))).filter(Boolean) as HTMLCanvasElement[];
  if (token !== drawToken || !imgs.length) return;
  const b = props.ctx.info.bounds;
  const [x0, y0] = project(v, b.west, b.north), [x1, y1] = project(v, b.east, b.south);
  const g = e.getContext("2d")!;
  g.imageSmoothingEnabled = false;
  g.clearRect(0, 0, e.width, e.height);
  g.globalAlpha = Math.min(1, 1.6 / imgs.length);
  for (const img of imgs) g.drawImage(img, x0 * dpr, y0 * dpr, (x1 - x0) * dpr, (y1 - y0) * dpr);
}

let ctxGsap: gsap.Context | null = null;
let split: SplitText | null = null;

function build() {
  ctxGsap?.revert();
  const el = section.value!;
  const h = size.value.h;
  const mobile = size.value.w <= 600;
  ctxGsap = gsap.context(() => {
    if (reducedMotion()) return;
    // ambient life: the reticles on lakes with a significant trend blink out of step
    gsap.utils.toArray<SVGGElement>(".dots .ret").forEach((c) => {
      const d = Math.random() * 6 + 2;
      gsap.fromTo(c, { autoAlpha: 1 }, { autoAlpha: 0.15, duration: 0.6, repeat: -1, yoyo: true, ease: "steps(2)", delay: d, repeatDelay: d });
    });

    const fadeIns = [".raster", ".grid-dots", ".dots", ".early", ".marker.is-loss", ".marker.is-gain"];
    const tl = gsap.timeline({
      scrollTrigger: {
        trigger: el, start: "top top", end: "bottom bottom", scrub: true,
        onUpdate: (s) => { if (ui.cursor.label === "Scroll") ui.cursor.progress = s.progress > 0 && s.progress < 1 ? s.progress : -1; },
      },
    });
    tl.fromTo([mapEl.value, topEl.value], { y: 0 }, { y: h / 2, ease: "power1.inOut", duration: 5 }, 0);
    fadeIns.forEach((sel, i) => tl.fromTo(el.querySelectorAll(sel), { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.2 }, 5 + i * 0.2));
    tl.to(el.querySelectorAll(".marker"), { autoAlpha: 0, duration: 0.2 }, 7.4)
      .to(el.querySelectorAll(".dots, .grid-dots, .raster, .early"), { autoAlpha: 0, duration: 0.2 }, 7.6)
      .to([mapEl.value, topEl.value], { y: h, ease: "power3.inOut", duration: 3 }, 7)
      .fromTo(maskEl.value!, { "--ms": mobile ? "350%" : "135%" }, { "--ms": mobile ? "150%" : "64%", duration: 3, ease: "power2.inOut" }, 3)
      .to(maskEl.value!, { "--ms": mobile ? "300%" : "135%", duration: 3, ease: "power2.inOut" }, 7)
      .fromTo(el.querySelector(".filter"), { autoAlpha: 0 }, { autoAlpha: 1, duration: 3 }, 3)
      .to(el.querySelector(".filter"), { autoAlpha: 0, duration: 3 }, 7)
      .fromTo(el.querySelector(".overlay"), { autoAlpha: 0 }, { autoAlpha: 0.7, duration: 2 }, 4)
      .to(el.querySelector(".overlay"), { autoAlpha: 0, duration: 2 }, 7)
      .fromTo(el.querySelector(".change"), { autoAlpha: 0 }, { autoAlpha: 1, duration: 1.4 }, 8)
      .fromTo(el.querySelectorAll(".tag"), { autoAlpha: 0, x: -12 }, { autoAlpha: 1, x: 0, duration: 0.5, stagger: 0.18 }, 8.8)
      .fromTo(el.querySelector(".indicator .progress"), { scaleY: 0 }, { scaleY: 1, ease: "none", duration: 10 }, 0);

    gsap.fromTo(wrapper.value!, { yPercent: 0 }, { yPercent: 50, ease: "none", scrollTrigger: { trigger: el, start: "bottom bottom", end: "bottom top", scrub: true } });
    gsap.utils.toArray<HTMLElement>(".slide:not(:first-child) .content").forEach((c) => {
      gsap.from(c.children, { autoAlpha: 0, y: 30, duration: 1, ease: "power3.out", stagger: 0.1, scrollTrigger: { trigger: c, start: "top 85%", toggleActions: "play none none reverse" } });
    });
  }, el);
}

function intro() {
  if (reducedMotion() || !heading.value) return;
  split?.revert();
  split = SplitText.create(heading.value, { type: "lines", mask: "lines", linesClass: "line", autoSplit: true });
  gsap.fromTo(mapEl.value!.querySelector(".scale"), { scale: 1.2 }, { scale: 1, duration: 2, ease: "power3.inOut" });
  gsap.fromTo(split.lines, { yPercent: 200 }, { yPercent: 0, duration: 1.5, stagger: 0.1, ease: "power3.out", delay: 0.6 });
  gsap.fromTo(section.value!.querySelector(".slide:first-child .base-button"), { autoAlpha: 0, y: 20 }, { autoAlpha: 1, y: 0, duration: 1, delay: 1.1, ease: "power3.out" });
}

function measure() {
  const w = wrapper.value?.offsetWidth || window.innerWidth;
  const h = wrapper.value?.offsetHeight || window.innerHeight;
  size.value = { w, h };
}

let resizeT: number | undefined;
const onResize = () => { clearTimeout(resizeT); resizeT = window.setTimeout(async () => { measure(); await render(); build(); ScrollTrigger.refresh(); }, 200); };

onMounted(async () => {
  measure();
  await nextTick();
  render();
  build();
  if (heading.value) heading.value.style.visibility = "hidden";
  const go = () => document.fonts.ready.then(() => { if (heading.value) heading.value.style.visibility = ""; intro(); });
  if (ui.loaded) go(); else { const stop = watch(() => ui.loaded, (v) => { if (v) { stop(); go(); } }); }
  window.addEventListener("resize", onResize);
});
watch(() => [props.ctx, props.lakes.length, props.summary], async () => { await render(); await nextTick(); build(); ScrollTrigger.refresh(); });
onBeforeUnmount(() => { window.removeEventListener("resize", onResize); ctxGsap?.revert(); split?.revert(); });

</script>

<template>
  <section ref="section" class="home-hero" data-cursor="Scroll">
    <div class="slides">
      <div class="slide">
        <div class="content">
          <h2 ref="heading" class="heading">Lakes vanish slowly. Watch it in seconds.</h2>
          <BaseButton to="/atlas">Open the atlas</BaseButton>
        </div>
      </div>
      <div class="slide">
        <div class="content">
          <h3 class="title t-title blinker">Thirty-four years from orbit</h3>
          <p class="text t-text">Every year from {{ years[0] ?? "1988" }} to {{ years.at(-1) ?? "2021" }}, Landsat-based JRC maps label each 30 m pixel as land, seasonal water or permanent water. This is the city they cover.</p>
        </div>
      </div>
      <div class="slide">
        <div class="content">
          <h3 class="title t-title blinker">Where water is lost</h3>
          <p class="text t-text">Red is where the lakes held water in {{ earlyWindow[0] }}–{{ earlyWindow[1] }}. Red dots mark lakes with a significant decline, yellow dots lakes that gained.</p>
        </div>
      </div>
      <div class="slide">
        <div class="content">
          <h3 class="title t-title blinker">Measured pixel by pixel</h3>
          <p class="text t-text">Each 30 m square compared between {{ windowPair[0][0] }}–{{ windowPair[0][1] }} and {{ windowPair[1][0] }}–{{ windowPair[1][1] }}<template v-if="summary">. {{ summary.significant_decline }} of {{ summary.lakes_trend_tested }} tested lakes show a significant decline and {{ summary.significant_increase }} an increase</template>.</p>
          <ul class="legend t-micro">
            <li><i class="is-lost" />Water lost</li>
            <li><i class="is-gained" />Water gained</li>
            <li><i class="is-kept" />Water kept</li>
          </ul>
        </div>
      </div>
    </div>

    <div ref="wrapper" class="wrapper dots-bg">
      <div class="indicator corners"><div class="progress" /></div>
      <div class="credit t-micro">Imagery: Sentinel-2 cloudless 2023, EOX · Water: JRC GSW</div>
      <div ref="maskEl" class="mask" :style="{ maskImage: PIXEL_FRAME, WebkitMaskImage: PIXEL_FRAME }">
        <div class="raster" />
        <div class="overlay" />
        <div class="filter" />
        <div ref="mapEl" class="map"><div class="scale"><canvas ref="sat" class="sat" /></div></div>
        <div ref="topEl" class="map-top">
          <canvas ref="early" class="early" />
          <canvas ref="change" class="change" />
          <svg class="grid-dots" :viewBox="`0 0 ${size.w} ${size.h * 2}`" aria-hidden="true">
            <defs><pattern id="hero-grid" width="64" height="64" patternUnits="userSpaceOnUse"><path d="M0 0h2v2H0z" fill="currentColor" /></pattern></defs>
            <rect width="100%" height="100%" fill="url(#hero-grid)" />
          </svg>
          <svg class="dots" :viewBox="`0 0 ${size.w} ${size.h * 2}`" aria-hidden="true">
            <g v-for="d in dots" :key="d.id" class="ret" :class="`is-${d.kind}`" :transform="`translate(${d.x} ${d.y})`">
              <path d="M-7 -3V-7H-3M3 -7H7V-3M7 3V7H3M-3 7H-7V3" />
              <rect x="-1.5" y="-1.5" width="3" height="3" />
            </g>
          </svg>
          <div v-for="t in tags" :key="t.id" class="tag" :class="`is-${t.kind}`" :style="{ left: `${t.x}px`, top: `${t.y}px` }">
            <span class="tag-box" />
            <span class="tag-line" />
            <span class="tag-label t-micro"><span>{{ t.name }}</span><b>{{ t.from }} → {{ t.to }}</b></span>
          </div>
          <div v-for="m in markers" :key="m.key" class="marker" :class="`is-${m.kind}`" :style="{ left: `${m.x}px`, top: `${m.y}px` }">
            <div class="label t-micro">{{ m.label }}</div>
            <EffectPulse :rings="m.kind === 'loss' ? 2 : 1" class="pulse-fx" />
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.home-hero { height: 400svh; contain: paint; }
.slides { position: absolute; inset: 0; z-index: 4; pointer-events: none; }
.slide { position: relative; display: flex; align-items: center; justify-content: center; width: 100%; height: 100svh; }
.content { position: absolute; pointer-events: auto; }
.slide:first-child .content { left: 1.6rem; bottom: 1.6rem; width: 71rem; }
.slide:nth-child(2) .content, .slide:nth-child(4) .content { right: 8.2rem; width: 39rem; }
.slide:nth-child(3) .content { left: 8.2rem; width: 38rem; }
.heading { font-family: var(--font-f-secondary); font-weight: 400; letter-spacing: -0.03em; font-size: 8rem; line-height: 0.9; margin-bottom: 1.6rem; text-wrap: auto; text-shadow: 0 0 4rem #13140e66; }
.title { color: var(--color-yellow); margin-bottom: 2rem; }
.text { text-shadow: 0 0 0.6rem #13140e, 0 0 2rem #13140ecc, 0 0 4rem #13140e99; }

.wrapper { position: sticky; top: 0; height: 100svh; display: flex; justify-content: center; align-items: center; pointer-events: none; overflow: hidden; }
.indicator { position: absolute; right: 6rem; z-index: 5; width: 1px; height: 18.2rem; background: color-mix(in srgb, var(--color-creme) 50%, transparent); color: var(--color-creme); }
.indicator .progress { position: absolute; inset: 0; background: var(--color-yellow); transform-origin: top; transform: scaleY(0); }

.mask {
  position: absolute; inset: 0; height: 100svh;
  mask-repeat: no-repeat; -webkit-mask-repeat: no-repeat; mask-position: 50%; -webkit-mask-position: 50%;
  --ms: 135%; mask-size: var(--ms); -webkit-mask-size: var(--ms);
}
.map, .map-top { position: absolute; left: 0; right: 0; top: -100svh; height: 200svh; }
.map { z-index: 0; }
.scale { position: absolute; inset: 0; transform-origin: 50% 75%; }
.sat, .early, .change, .map-top svg { position: absolute; inset: 0; width: 100%; height: 100%; }
.filter { position: absolute; inset: 0; z-index: 1; background: #b0b3b4; mix-blend-mode: color; visibility: hidden; }
.overlay { position: absolute; inset: 0; z-index: 2; background: var(--color-black); visibility: hidden; }
.map-top { z-index: 3; }
.early { image-rendering: pixelated; visibility: hidden; mix-blend-mode: screen; }
.change { image-rendering: pixelated; visibility: hidden; filter: drop-shadow(0 0 6px #0009); }
.grid-dots { color: color-mix(in srgb, var(--color-creme) 30%, transparent); visibility: hidden; }
.dots { visibility: hidden; }
.dots path { fill: none; stroke-width: 1.4; }
.dots .is-loss path { stroke: var(--color-red); }
.dots .is-loss rect { fill: var(--color-red); }
.dots .is-gain path { stroke: var(--color-yellow); }
.dots .is-gain rect { fill: var(--color-yellow); }

/* final stage: HUD tags on the lakes that changed most */
.tag { position: absolute; width: 0; height: 0; visibility: hidden; }
.tag-box { position: absolute; left: -1.4rem; top: -1.4rem; width: 2.8rem; height: 2.8rem; border: 1px solid currentColor; }
.tag-box::after { content: ""; position: absolute; left: 50%; top: 50%; width: 0.4rem; height: 0.4rem; margin: -0.2rem; background: currentColor; animation: 1s step-start infinite blink; }
.tag-line { position: absolute; left: 1.4rem; top: 0; width: 4rem; height: 1px; background: currentColor; }
.tag-label { position: absolute; left: 5.4rem; top: -1.6rem; display: flex; flex-direction: column; gap: 0.2rem; padding: 0.6rem 1rem; white-space: nowrap; background: color-mix(in srgb, var(--color-black) 82%, transparent); border: 1px solid color-mix(in srgb, currentColor 40%, transparent); backdrop-filter: blur(4px); }
.tag-label span { color: var(--color-creme); }
.tag-label b { font-weight: 400; }
.tag.is-loss { color: var(--color-red); }
.tag.is-gain { color: var(--color-green); }
.legend { display: flex; gap: 1.6rem; margin-top: 1.6rem; }
.legend li { display: flex; align-items: center; gap: 0.6rem; }
.legend i { width: 0.8rem; height: 0.8rem; }
.legend .is-lost { background: var(--color-red); }
.legend .is-gained { background: var(--color-green); }
.legend .is-kept { background: var(--color-creme); }
.raster {
  position: absolute; inset: 0; z-index: 4; pointer-events: none; visibility: hidden;
  background-image: linear-gradient(to right, color-mix(in srgb, var(--color-creme) 5%, transparent) 1px, transparent 1px), linear-gradient(to bottom, color-mix(in srgb, var(--color-creme) 5%, transparent) 1px, transparent 1px);
  background-size: 2.07rem 2.07rem;
}
.marker { position: absolute; width: 5rem; height: 5rem; margin: -2.5rem 0 0 -2.5rem; display: flex; align-items: center; justify-content: center; visibility: hidden; }
.marker .label { position: absolute; left: 6rem; padding: 0.2rem 1rem; border-radius: 0.2rem; }
.marker.is-loss { color: var(--color-red); }
.marker.is-loss .label { background: var(--color-red); color: var(--color-creme); }
.marker.is-gain { color: var(--color-yellow); }
.marker.is-gain .label { background: var(--color-yellow); color: var(--color-black); }
.pulse-fx { width: 15rem; height: 15rem; }
.is-gain .pulse-fx { width: 5rem; height: 5rem; }
.credit { position: absolute; z-index: 5; right: 1.6rem; bottom: 1.6rem; color: color-mix(in srgb, var(--color-creme) 60%, transparent); text-shadow: 0 0 1rem #000; }

@media (width <= 600px) {
  .heading { font-size: 4.6rem; line-height: 1; letter-spacing: -0.0217em; margin-bottom: 1.2rem; }
  .slide:first-child .content { left: 1.2rem; right: 1.2rem; bottom: 1.2rem; width: auto; }
  .slide:nth-child(n + 2) .content { left: 1.2rem; right: 2.4rem; bottom: 5rem; width: auto; }
  .indicator { right: 1.2rem; height: 9rem; }
  .marker .label { font-size: 0.8rem; left: 1.6rem; }
  .pulse-fx { width: 6rem; height: 6rem; }
  .is-gain .pulse-fx { width: 3rem; height: 3rem; }
}
</style>
