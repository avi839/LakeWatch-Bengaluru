<script setup lang="ts">
// "Why lakes shrink": pinned four-step slider (400svh) in the style of the reference site's
// harvester section. A line-art isometric lake sits in the middle; each step lights up one
// documented driver (yellow), frames it with corner brackets, and opens two HUD windows with
// the published numbers and cases. Every claim carries a numbered source listed below the slider.
// LakeWatch does not test these causes; the copy says so and no single lake is blamed.
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import type { Summary } from "@/lib/api";
import type { LayerContext } from "@/lib/waterLayers";
import { buildScene, VIEW } from "@/lib/iso";
import { signed } from "@/lib/format";
import { gsap, ScrollTrigger, getLenis, reducedMotion } from "@/lib/motion";
import RevealText from "@/components/RevealText.vue";

const props = defineProps<{ ctx: LayerContext | null; summary: Summary | null }>();

const S = buildScene();
const root = ref<HTMLElement>();
const slider = ref<HTMLElement>();
const art = ref<SVGSVGElement>();
const active = ref(0);
const progress = ref(0);

const SOURCES = [
  { n: 1, text: "Ramachandra TV, Asulabha KS, Sincy V, Bhat S, Aithal BH (2015). Wetlands: Treasure of Bangalore. ENVIS Technical Report 101, EWRG, CES, IISc.", url: "https://wgbis.ces.iisc.ac.in/energy/water/paper/ETR101/1_IISc_TVR_Executive%20summary.pdf" },
  { n: 2, text: "Ramachandra TV, Sellers J, Bharath HA, Setturu B (2019). Micro level analyses of environmentally disastrous urbanization in Bangalore. Environ Monit Assess 191.", url: "https://link.springer.com/article/10.1007/s10661-019-7693-8" },
  { n: 3, text: "The Hindu (30 May 2019). Majestic @ 50: When our bus station was a lake.", url: "https://www.thehindu.com/news/cities/bangalore/majestic-50-when-our-bus-station-was-a-lake/article27346867.ece" },
  { n: 4, text: "The Indian Express. Know your city: the lake that preceded Bengaluru's Sree Kanteerava Stadium.", url: "https://indianexpress.com/article/cities/bangalore/know-your-city-the-lake-that-preceded-bengalurus-sree-kanteerava-stadium-10449005/" },
  { n: 5, text: "The Times of India (8 May 2015). BDA drained lakes with impunity (on the Lakshman Rau committee report, 1986).", url: "https://timesofindia.indiatimes.com/city/bengaluru/BDA-drained-lakes-with-impunity/articleshow/47194224.cms" },
  { n: 6, text: "The Hindu (4 Sep 2022). Bengaluru civic body starts to clear encroachments on storm-water drains.", url: "https://www.thehindu.com/news/cities/bangalore/bengaluru-civic-body-starts-to-clear-encroachments-on-stormwater-drains/article65845476.ece" },
  { n: 7, text: "The Times of India (25 Jan 2018). Bellandur Lake: NGT asks govt for action plan by Monday.", url: "https://timesofindia.indiatimes.com/city/bengaluru/bellandur-lake-ngt-asks-govt-for-action-plan-by-monday/articleshow/62641183.cms" },
];

const steps = [
  { key: "built", tag: "Built on the lake bed", title: "001 · Built over", text: "Lake beds, floodplains and the drains between lakes have been taken for buildings and roads. Some of the city's best-known landmarks stand on former tanks." },
  { key: "channel", tag: "Feeder channel cut", title: "002 · Cut off", text: "The tanks were built as a chain, each overflowing into the next through channels (rajakaluves). Built-over catchments and blocked channels cut the inflow." },
  { key: "sewage", tag: "Untreated outfall", title: "003 · Sewage-fed", text: "Untreated sewage and effluents flow into most lakes. Weeds and silt build up, and floating weeds can hide open water from satellites." },
  { key: "weather", tag: "Rain-fed basin", title: "004 · Rain swings", text: "A natural driver. The tanks were built to catch the monsoon and were seasonal, so water cover rises and falls with each year's rain." },
] as const;

// Step 004 window: water extent of the study area per year, from the LakeWatch record itself.
const rainBars = computed(() => {
  const rows = [...(props.ctx?.city.values() ?? [])].filter((r) => r.year >= 1988 && r.tot_km2 > 0).sort((a, b) => a.year - b.year);
  if (!rows.length) return null;
  const max = Math.max(...rows.map((r) => r.tot_km2));
  const lo = rows.reduce((a, b) => (b.tot_km2 < a.tot_km2 ? b : a));
  const hi = rows.reduce((a, b) => (b.tot_km2 > a.tot_km2 ? b : a));
  const bw = 320 / rows.length;
  return { lo, hi, bars: rows.map((r, i) => ({ y: r.year, x: 10 + i * bw, w: Math.max(2, bw - 2), h: (r.tot_km2 / max) * 110, isLo: r === lo, isHi: r === hi })) };
});
const netWindows = computed(() => props.summary?.window_net_change_ha?.map((v) => `${signed(v, 0)}`).join(", ") ?? "+108, +10, −116");

// ---- corner bracket that travels to the active part ----
const parts = ref<Record<string, SVGGElement | null>>({});
const bracket = reactive({ x: 0, y: 0, w: 0, h: 0 });
const bracketPath = computed(() => {
  const { x, y, w, h } = bracket, k = 18;
  return `M${x} ${y + k}V${y}H${x + k}M${x + w - k} ${y}H${x + w}V${y + k}M${x + w} ${y + h - k}V${y + h}H${x + w - k}M${x + k} ${y + h}H${x}V${y + h - k}`;
});
const tagPos = computed(() => {
  const p = [S.built.tagAt, S.channel.tagAt, S.sewage.tagAt, S.weather.tagAt][active.value];
  return { x: p[0], y: p[1] };
});
function moveBracket(i: number, instant = false) {
  const g = parts.value[steps[i].key];
  if (!g) return;
  const b = g.getBBox(), pad = 16;
  const to = { x: b.x - pad, y: b.y - pad, w: b.width + pad * 2, h: b.height + pad * 2 };
  if (instant || reducedMotion()) Object.assign(bracket, to);
  else gsap.to(bracket, { ...to, duration: 0.9, ease: "power3.inOut" });
}

function onStep(i: number) {
  moveBracket(i);
  if (reducedMotion()) return;
  const slide = slider.value!.querySelectorAll(".slide")[i];
  gsap.fromTo(slide.querySelectorAll(".rv"), { autoAlpha: 0, y: 24 }, { autoAlpha: 1, y: 0, duration: 0.8, ease: "power4.out", stagger: 0.06 });
  const el = root.value!;
  if (i === 0) gsap.fromTo(el.querySelectorAll(".built .bx"), { y: 26, autoAlpha: 0 }, { y: 0, autoAlpha: 1, duration: 0.9, ease: "power4.out", stagger: 0.07 });
  if (i === 1) gsap.fromTo(el.querySelector(".cut-x"), { scale: 2.2, autoAlpha: 0, transformOrigin: "50% 50%" }, { scale: 1, autoAlpha: 1, duration: 0.5, ease: "steps(3)" });
  if (i === 2) gsap.fromTo(el.querySelectorAll(".froth circle"), { scale: 0, transformOrigin: "50% 50%" }, { scale: 1, duration: 0.7, ease: "back.out(2)", stagger: 0.05 });
  if (i === 3 && rainBars.value) gsap.fromTo(el.querySelectorAll(".rain-bars rect"), { scaleY: 0, transformOrigin: "50% 100%" }, { scaleY: 1, duration: 0.6, ease: "power3.out", stagger: 0.015 });
}

function go(i: number) {
  const st = trigger;
  if (!st) return;
  const y = st.start + ((i + 0.5) / steps.length) * (st.end - st.start);
  const l = getLenis();
  l ? l.scrollTo(y, { duration: 1.2 }) : window.scrollTo({ top: y, behavior: "smooth" });
}

let trigger: ScrollTrigger | null = null;
let ctxGsap: gsap.Context | null = null;
onMounted(async () => {
  await nextTick();
  moveBracket(0, true);
  trigger = ScrollTrigger.create({
    trigger: slider.value!, start: "top top", end: "bottom bottom",
    onUpdate: (self) => {
      const f = self.progress * steps.length;
      const i = Math.min(steps.length - 1, Math.floor(f));
      progress.value = Math.min(1, f - i);
      if (i !== active.value) { active.value = i; onStep(i); }
    },
  });
  ctxGsap = gsap.context(() => {
    if (reducedMotion()) return;
    // the drawing traces itself in when the slider arrives
    gsap.fromTo(art.value!.querySelectorAll(".draw"), { strokeDashoffset: 1 }, {
      strokeDashoffset: 0, duration: 1.8, ease: "power2.inOut", stagger: { each: 0.012, from: "start" },
      scrollTrigger: { trigger: slider.value!, start: "top 45%", once: true },
    });
    gsap.fromTo(art.value!.querySelectorAll(".fade"), { autoAlpha: 0 }, { autoAlpha: 1, duration: 1, delay: 0.8, scrollTrigger: { trigger: slider.value!, start: "top 45%", once: true } });
  }, root.value);
});
onBeforeUnmount(() => { trigger?.kill(); ctxGsap?.revert(); });
</script>

<template>
  <section ref="root" class="causes">
    <div class="head">
      <RevealText tag="h2" class="heading t-display">Why lakes shrink</RevealText>
      <RevealText tag="p" class="text t-text">LakeWatch measures where water is lost. The drivers below come from published studies and reporting; we did not test them, and no single lake's change is put down to them.</RevealText>
    </div>

    <div ref="slider" class="slider">
      <div class="container">
        <ul class="nav">
          <li v-for="(s, i) in steps" :key="s.key" class="item" :class="{ 'is-active': active === i }">
            <button class="button" :aria-label="s.title" data-cursor="Go" @click="go(i)">
              <div class="indicator"><div class="progress" :style="{ transform: `scaleY(${active === i ? progress : active > i ? 1 : 0})` }" /></div>
            </button>
          </li>
        </ul>

        <!-- the line-art scene -->
        <div class="figure" aria-hidden="true">
          <svg ref="art" class="art" :viewBox="`0 0 ${VIEW.w} ${VIEW.h}`" :class="`is-${steps[active].key}`">
            <g class="plate">
              <path class="draw" pathLength="1" :d="S.plate.top" />
              <path class="draw" pathLength="1" :d="S.plate.sides" />
              <path class="grid fade" :d="S.plate.grid" />
            </g>
            <g class="lake">
              <path class="old fade" :d="S.lake.old" />
              <path class="contours draw" pathLength="1" :d="S.lake.contours" />
            </g>
            <g class="trees">
              <g v-for="(t, i) in S.trees" :key="i">
                <path class="draw" pathLength="1" :d="t.trunk" />
                <circle class="draw" pathLength="1" :cx="t.crown[0]" :cy="t.crown[1]" r="11" />
              </g>
            </g>

            <!-- 004 rain: gauge in the water, cloud and falling rain -->
            <g :ref="(el) => (parts.weather = el as SVGGElement)" class="part weather" :class="{ 'is-on': active === 3 }">
              <path class="draw" pathLength="1" :d="S.weather.gauge.pole" />
              <path class="ticks fade" :d="S.weather.gauge.ticks" />
              <g class="level" :style="{ '--lv': `${S.weather.gauge.levelLow[1] - S.weather.gauge.levelHigh[1]}px` }">
                <path :d="`M${S.weather.gauge.levelLow[0] - 14} ${S.weather.gauge.levelLow[1]}h28`" />
              </g>
              <g :transform="`translate(${S.weather.cloudAt[0]} ${S.weather.cloudAt[1]})`">
                <path class="draw cloud" pathLength="1" d="M10 70H190A26 26 0 0 0 182 22A34 34 0 0 0 120 6A40 40 0 0 0 50 18A34 34 0 0 0 10 70Z" />
              </g>
              <g class="rain">
                <path v-for="(r, i) in S.weather.rain" :key="i" :d="`M${r.x} ${r.y}l-6 ${r.len}`" :style="{ animationDelay: `${-r.delay}s` }" />
              </g>
            </g>

            <!-- 003 sewage: outfall block, pipe, froth -->
            <g :ref="(el) => (parts.sewage = el as SVGGElement)" class="part sewage" :class="{ 'is-on': active === 2 }">
              <g class="bx"><path v-for="(d, i) in S.sewage.box.faces" :key="i" class="face draw" pathLength="1" :d="d" /><path class="floors" :d="S.sewage.box.lines" /></g>
              <path class="draw" pathLength="1" :d="S.sewage.pipeA" />
              <path class="draw" pathLength="1" :d="S.sewage.pipeB" />
              <ellipse class="draw" pathLength="1" :cx="S.sewage.mouth[0]" :cy="S.sewage.mouth[1]" rx="6" ry="4" />
              <g class="froth">
                <circle v-for="(b, i) in S.sewage.froth" :key="i" :cx="b.x" :cy="b.y" :r="b.r" :style="{ animationDelay: `${-i * 0.37}s` }" />
              </g>
            </g>

            <!-- 002 cut off: upstream pond, channel, road across it -->
            <g :ref="(el) => (parts.channel = el as SVGGElement)" class="part channel" :class="{ 'is-on': active === 1 }">
              <path class="draw" pathLength="1" :d="S.channel.pond" />
              <path class="draw" pathLength="1" :d="S.channel.upL" />
              <path class="draw" pathLength="1" :d="S.channel.upR" />
              <path class="flow" :d="S.channel.upFlow" />
              <path class="dry fade" :d="S.channel.downL" />
              <path class="dry fade" :d="S.channel.downR" />
              <path class="face draw" pathLength="1" :d="S.channel.road.side" />
              <path class="face draw" pathLength="1" :d="S.channel.road.top" />
              <path class="lanes fade" :d="S.channel.road.lanes" />
              <path class="cut-x" :d="`M${S.channel.cutAt[0] - 7} ${S.channel.cutAt[1] - 7}l14 14m0 -14l-14 14`" />
            </g>

            <!-- the water surface sits above the bed but below the buildings -->
            <path class="water draw" pathLength="1" :d="S.lake.water" />

            <!-- 001 built over: boxes on the old bed -->
            <g :ref="(el) => (parts.built = el as SVGGElement)" class="part built" :class="{ 'is-on': active === 0 }">
              <g v-for="(b, i) in S.built.boxes" :key="i" class="bx">
                <path v-for="(d, j) in b.faces" :key="j" class="face draw" pathLength="1" :d="d" />
                <path class="floors" :d="b.lines" />
              </g>
            </g>

            <!-- HUD: bracket and tag on the active part -->
            <path class="bracket" :d="bracketPath" />
            <g class="tag" :transform="`translate(${tagPos.x} ${tagPos.y})`">
              <path d="M0 0l22 -22h18" />
              <rect x="40" y="-34" :width="steps[active].tag.length * 8.6 + 20" height="24" />
              <text x="50" y="-17">{{ steps[active].tag.toUpperCase() }}</text>
            </g>
          </svg>
        </div>

        <div class="slides">
          <!-- 001 -->
          <div class="slide" :class="{ 'is-active': active === 0 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[0].title }}</h3>
              <p class="text t-text rv">{{ steps[0].text }}</p>
            </div>
            <div class="window w-a rv">
              <div class="w-title t-micro">Survey · 105 lakes</div>
              <div class="w-body">
                <div class="bignum"><span>98%</span><small class="t-micro">encroached <sup>1</sup></small></div>
                <p class="t-micro note">Illegal buildings on lake beds, floodplains and storm-water drains. Across the city, built-up area grew 1,028% from 1973 to 2017 while water bodies fell 79% <sup>2</sup>.</p>
              </div>
            </div>
            <div class="window w-b rv">
              <div class="w-title t-micro">On former lake beds</div>
              <ol class="w-body list">
                <li class="t-micro"><span>Dharmambudhi tank</span><span class="arrow">→ Kempegowda Bus Station, 1964 <sup>3</sup></span></li>
                <li class="t-micro"><span>Sampangi tank</span><span class="arrow">→ Sree Kanteerava Stadium, 1946 <sup>4</sup></span></li>
                <li class="t-micro"><span>1986 report</span><span class="arrow">46 disused, 81 live tanks studied <sup>5</sup></span></li>
              </ol>
            </div>
          </div>
          <!-- 002 -->
          <div class="slide" :class="{ 'is-active': active === 1 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[1].title }}</h3>
              <p class="text t-text rv">{{ steps[1].text }}</p>
            </div>
            <div class="window w-a rv">
              <div class="w-title t-micro">Survey · 105 lakes</div>
              <div class="w-body">
                <div class="bignum"><span>82%</span><small class="t-micro">lost catchment <sup>1</sup></small></div>
                <p class="t-micro note">Built-over catchments and lost links between lakes cut the natural inflow.</p>
              </div>
            </div>
            <div class="window w-b rv">
              <div class="w-title t-micro">Channels, then and now</div>
              <ol class="w-body list timeline">
                <li class="t-micro"><b>1890s</b><span>New railway lines cut the channels linking Sampangi and Dharmambudhi lakes; a tunnel to restore them failed <sup>3</sup>.</span></li>
                <li class="t-micro"><b>2022</b><span>After the September floods, the city began demolishing structures built on storm-water drains, including in Mahadevapura <sup>6</sup>.</span></li>
              </ol>
            </div>
          </div>
          <!-- 003 -->
          <div class="slide" :class="{ 'is-active': active === 2 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[2].title }}</h3>
              <p class="text t-text rv">{{ steps[2].text }}</p>
            </div>
            <div class="window w-a rv">
              <div class="w-title t-micro">Survey · 105 lakes</div>
              <div class="w-body">
                <div class="bignum"><span>~90%</span><small class="t-micro">sewage-fed <sup>1</sup></small></div>
                <p class="t-micro note">A polluted wetland's services are worth about Rs 20 per hectare per day, against Rs 10,435 for a healthy one <sup>1</sup>.</p>
              </div>
            </div>
            <div class="window w-b rv">
              <div class="w-title t-micro">Bellandur · Jan 2018</div>
              <div class="w-body"><p class="t-micro note">A fire on weeds and garbage on the lake burned for about 30 hours. The National Green Tribunal asked the state for an action plan <sup>7</sup>.</p></div>
            </div>
          </div>
          <!-- 004 -->
          <div class="slide" :class="{ 'is-active': active === 3 }">
            <div class="content">
              <h3 class="title t-title rv">{{ steps[3].title }}</h3>
              <p class="text t-text rv">{{ steps[3].text }} <sup>4</sup></p>
            </div>
            <div class="window w-a rv">
              <div class="w-title t-micro">Water per year · LakeWatch</div>
              <svg v-if="rainBars" class="w-body rain-bars" viewBox="0 0 340 170" aria-label="Water extent of the study area per year">
                <rect v-for="b in rainBars.bars" :key="b.y" :x="b.x" :y="140 - b.h" :width="b.w" :height="b.h" :class="{ 'is-lo': b.isLo, 'is-hi': b.isHi }" />
                <text x="10" y="158" class="ax">{{ rainBars.bars[0].y }}</text>
                <text x="330" y="158" class="ax" text-anchor="end">{{ rainBars.bars.at(-1)!.y }}</text>
              </svg>
              <div v-if="rainBars" class="w-sub t-micro">Low {{ rainBars.lo.year }}: {{ rainBars.lo.tot_km2.toFixed(1) }} km² · high {{ rainBars.hi.year }}: {{ rainBars.hi.tot_km2.toFixed(1) }} km²</div>
            </div>
            <div class="window w-b rv">
              <div class="w-title t-micro">Why decades, not years</div>
              <div class="w-body"><p class="t-micro note">Net change inside the lake outlines flips sign with the decades compared ({{ netWindows }} ha), so LakeWatch tests each lake's trend over all 34 years.</p></div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="sources">
      <h3 class="t-micro s-title">Sources</h3>
      <ol class="s-list">
        <li v-for="s in SOURCES" :key="s.n" class="t-micro"><span class="s-n">{{ s.n }}</span><a :href="s.url" target="_blank" rel="noopener" class="u-link">{{ s.text }}</a></li>
      </ol>
    </div>
  </section>
</template>

<style scoped>
.causes { background: var(--color-black); }
.head { width: 64.4rem; margin: 0 auto; padding: 15rem 0 10svh; }
.heading { margin-bottom: 5.5rem; }
.head .text { width: 38rem; margin-left: auto; }
.slider { position: relative; height: 400svh; }
.container { position: sticky; top: 0; height: 100svh; display: flex; justify-content: center; align-items: center; overflow: hidden; }

/* nav (same as the record slider) */
.nav { position: absolute; right: 9rem; z-index: 3; }
.button { display: flex; align-items: center; height: 4rem; padding: 0 1rem; }
.indicator { width: 0.3rem; height: 0.3rem; background: color-mix(in srgb, var(--color-creme) 50%, transparent); transition: height 1s ease-in-out; }
.is-active .indicator { height: 4rem; }
.indicator .progress { height: 100%; background: var(--color-yellow); transform-origin: top; transform: scaleY(0); }

/* the drawing */
.figure { position: absolute; inset: 0; display: flex; justify-content: center; align-items: center; }
.art { height: 84svh; max-width: 92vw; aspect-ratio: 1200 / 880; overflow: visible; }
.art path, .art circle, .art ellipse { fill: none; stroke: color-mix(in srgb, var(--color-creme) 55%, transparent); stroke-width: 1.2; stroke-linejoin: round; stroke-linecap: round; transition: stroke 0.6s var(--ease-in-out-cubic), opacity 0.6s linear; }
.art .draw { stroke-dasharray: 1; }
.art .face { fill: var(--color-black); }
.art .grid { stroke: color-mix(in srgb, var(--color-creme) 7%, transparent); }
.art .old { stroke: color-mix(in srgb, var(--color-creme) 40%, transparent); stroke-dasharray: 3 6; }
.art .contours { stroke: color-mix(in srgb, var(--color-creme) 18%, transparent); }
.art .water { fill: color-mix(in srgb, var(--color-creme) 5%, var(--color-black)); stroke: var(--color-creme); }
.art .floors, .art .ticks, .art .lanes { stroke: color-mix(in srgb, var(--color-creme) 28%, transparent); }
.art .lanes { stroke-dasharray: 8 8; }
.art .dry { stroke-dasharray: 1 5; }
.art .flow { stroke: transparent; stroke-dasharray: 5 9; stroke-width: 1.6; }
.art .cut-x { stroke: transparent; stroke-width: 2; }
.art .froth circle { stroke: color-mix(in srgb, var(--color-creme) 45%, transparent); animation: bob 2.6s ease-in-out infinite; transform-box: fill-box; transform-origin: 50% 50%; }
.art .rain path { stroke: transparent; animation: fall 0.9s linear infinite; }
.art .level path { stroke: transparent; stroke-width: 2; }
.art .trees path, .art .trees circle { stroke: color-mix(in srgb, var(--color-creme) 30%, transparent); }

/* the lit part */
.art .part.is-on path, .art .part.is-on circle, .art .part.is-on ellipse { stroke: var(--color-yellow); }
.art .part.is-on .floors, .art .part.is-on .ticks, .art .part.is-on .lanes, .art .part.is-on .dry { stroke: color-mix(in srgb, var(--color-yellow) 55%, transparent); }
.art .part.is-on .face { fill: color-mix(in srgb, var(--color-yellow) 6%, var(--color-black)); }
.art .channel.is-on .flow { stroke: var(--color-yellow); animation: flow 1.2s linear infinite; }
.art .channel.is-on .cut-x { stroke: var(--color-red); }
.art .weather.is-on .rain path { stroke: color-mix(in srgb, var(--color-yellow) 70%, transparent); }
.art .weather .level { animation: level 4s var(--ease-in-out-quad, ease-in-out) infinite alternate; }
.art .weather.is-on .level path { stroke: var(--color-yellow); }
.art .sewage.is-on .froth circle { stroke: var(--color-yellow); }
.art:not(.is-built) .built path.face, .art:not(.is-channel) .channel path.face, .art:not(.is-sewage) .sewage path.face { fill: var(--color-black); }

.bracket { stroke: var(--color-yellow) !important; stroke-width: 1.4 !important; }
.tag path { stroke: var(--color-yellow) !important; }
.tag rect { fill: var(--color-yellow); stroke: none; }
.tag text { fill: var(--color-black); font-family: var(--font-f-primary); font-size: 13px; letter-spacing: 0.02em; }

@keyframes flow { to { stroke-dashoffset: -28; } }
@keyframes fall { from { transform: translateY(-30px); opacity: 0; } 30% { opacity: 1; } to { transform: translateY(60px); opacity: 0; } }
@keyframes bob { 0%, 100% { transform: translateY(0) scale(1); } 50% { transform: translateY(-3px) scale(1.12); } }
@keyframes level { from { transform: translateY(0); } to { transform: translateY(calc(var(--lv) * -1)); } }

/* slides */
.slides { position: relative; width: 100%; height: 100svh; z-index: 2; pointer-events: none; }
.slide { position: absolute; inset: 0; opacity: 0; transition: opacity 0.6s linear; }
.slide.is-active { opacity: 1; }
.slide.is-active .window, .slide.is-active .content { pointer-events: auto; }
.content { position: absolute; left: 14.8rem; bottom: 12svh; width: 36rem; }
.title { color: var(--color-yellow); margin-bottom: 2.4rem; }
.content .text { text-shadow: 0 0 1.2rem var(--color-black), 0 0 2.4rem var(--color-black); }
.window { position: absolute; }
.w-a { right: 14rem; top: 20svh; width: 38rem; min-height: 24rem; }
.w-b { left: 14.8rem; top: 14svh; width: 34rem; min-height: 16rem; }
.w-body { padding: 6rem 2.4rem 5.6rem; }
.bignum { display: flex; align-items: baseline; gap: 1.2rem; font-family: var(--font-f-secondary); font-size: 8rem; line-height: 0.9; letter-spacing: -0.03em; color: var(--color-yellow); margin-bottom: 2rem; }
.bignum small { color: var(--color-grey); letter-spacing: 0; }
.note { white-space: normal; line-height: 1.6; color: color-mix(in srgb, var(--color-creme) 75%, transparent); }
sup { font-size: 0.75em; color: var(--color-yellow); vertical-align: super; line-height: 0; }
.list { display: flex; flex-direction: column; gap: 1rem; }
.list li { display: flex; flex-direction: column; gap: 0.4rem; padding-bottom: 0.8rem; border-bottom: 1px solid var(--color-grey-2); white-space: normal; }
.list .arrow { color: color-mix(in srgb, var(--color-creme) 65%, transparent); }
.timeline li { flex-direction: row; gap: 1.4rem; line-height: 1.6; }
.timeline b { flex: none; width: 5rem; font-weight: 400; color: var(--color-yellow); }
.timeline span { color: color-mix(in srgb, var(--color-creme) 75%, transparent); }
.rain-bars { width: 100%; height: auto; padding-top: 5rem; padding-bottom: 4.4rem; }
.rain-bars rect { fill: color-mix(in srgb, var(--color-creme) 35%, transparent); }
.rain-bars rect.is-lo { fill: var(--color-red); }
.rain-bars rect.is-hi { fill: var(--color-yellow); }
.ax { fill: var(--color-grey); font-family: var(--font-f-primary); font-size: 10px; }

/* sources */
.sources { width: 100rem; margin: 0 auto; padding: 8rem 0 12rem; border-top: 1px solid var(--color-grey-2); }
.s-title { color: var(--color-yellow); margin-bottom: 2.4rem; }
.s-list { display: grid; grid-template-columns: 1fr 1fr; gap: 1.2rem 4rem; }
.s-list li { display: flex; gap: 1.2rem; white-space: normal; line-height: 1.6; color: color-mix(in srgb, var(--color-creme) 65%, transparent); text-transform: none; }
.s-n { flex: none; width: 2rem; color: var(--color-yellow); }

@media (width <= 600px) {
  .head { width: auto; margin: 0 1.2rem; padding: 10rem 0 5rem; }
  .heading { margin-bottom: 2rem; }
  .head .text { width: auto; }
  .nav { right: 1.2rem; }
  .button { height: 3rem; }
  .is-active .indicator { height: 3rem; }
  .figure { align-items: flex-start; padding-top: 10svh; }
  .art { height: auto; width: 100vw; max-width: none; }
  .content { inset: auto 2.4rem 1.6rem 1.2rem; width: auto; }
  .w-a { left: 1.2rem; right: 4rem; width: auto; top: auto; bottom: 30svh; min-height: 0; }
  .w-b { display: none; }
  .w-body { padding: 4.4rem 1.2rem 4rem; }
  .bignum { font-size: 5rem; }
  .sources { width: auto; margin: 0 1.2rem; padding: 5rem 0 8rem; }
  .s-list { grid-template-columns: 1fr; }
}
</style>
