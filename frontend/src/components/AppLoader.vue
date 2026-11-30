<script setup lang="ts">
// Intro loader. A centred HUD frame on a dotted field counts up while the yearly water maps
// preload (they flicker through inside the frame), then a black filter wipes up and the four
// mask bars slide outwards, opening the frame onto the page.
import { onMounted, ref } from "vue";
import { gsap, EASE, reducedMotion } from "@/lib/motion";
import { layer, layerContext, preload } from "@/lib/waterLayers";
import { api } from "@/lib/api";
import { ui } from "@/lib/ui";

const root = ref<HTMLElement>();
const canvas = ref<HTMLCanvasElement>();
const phase = ref(0);
const yearLabel = ref("----");
const span = ref("1984–2021");
const done = ref(false);

function draw(img: HTMLCanvasElement) {
  const c = canvas.value;
  if (!c) return;
  const ctx = c.getContext("2d")!;
  const s = Math.min(c.width / img.width, c.height / img.height);
  const w = img.width * s, h = img.height * s;
  ctx.clearRect(0, 0, c.width, c.height);
  ctx.drawImage(img, (c.width - w) / 2, (c.height - h) / 2, w, h);
}

async function boot(onProgress: (p: number) => void) {
  try {
    const [ctx] = await Promise.all([layerContext(), api.summary().catch(() => null)]);
    span.value = `${ctx.years[0]}–${ctx.years[ctx.years.length - 1]}`;
    const years = ctx.years;
    // show each year as it arrives
    years.forEach((y) => layer(y, "water").then((img) => { yearLabel.value = String(y); draw(img); }).catch(() => {}));
    await preload(years, "water", onProgress);
  } catch {
    onProgress(1); // API offline: pages show their own error state
  }
}

function finish() {
  const el = root.value!;
  const tl = gsap.timeline({ onComplete: () => { done.value = true; } });
  tl.to(el.querySelectorAll(".stats, .loading, .progress, .readout"), { autoAlpha: 0, duration: 0.3, ease: "none" })
    .add(() => { ui.loaded = true; }, "<")
    .to(el.querySelector(".filter"), { scaleY: 0, duration: 0.9, ease: EASE.inOutQuart }, "<0.1")
    .to(el.querySelector(".canvas-wrap"), { autoAlpha: 0, duration: 0.4 }, "<")
    .to(el, { "--ix": "0vw", "--iy": "0svh", duration: 1.2, ease: EASE.inOutQuart }, "-=0.35")
    .to(el.querySelector(".container"), { autoAlpha: 0, duration: 0.4 }, "<");
}

onMounted(async () => {
  if (reducedMotion()) { ui.loaded = true; done.value = true; return; }
  document.documentElement.style.overflow = "hidden";
  let shown = 0;
  let target = 0;
  const fill = root.value!.querySelector<HTMLElement>(".progress-fill")!;
  const tick = () => {
    shown += (target - shown) * 0.08;
    phase.value = Math.round(shown * 100);
    fill.style.transform = `scaleX(${shown})`;
  };
  gsap.ticker.add(tick);
  const minTime = new Promise((r) => setTimeout(r, 1600));
  const maxTime = new Promise((r) => setTimeout(r, 9000));
  await Promise.race([Promise.all([boot((p) => (target = p)), minTime]), maxTime]);
  target = 1;
  await new Promise((r) => setTimeout(r, 450));
  gsap.ticker.remove(tick);
  phase.value = 100;
  fill.style.transform = "scaleX(1)";
  document.documentElement.style.overflow = "";
  finish();
});
</script>

<template>
  <div v-if="!done" ref="root" class="loader" aria-hidden="true">
    <div class="background dots-bg" />
    <div class="mask">
      <div class="filter" />
    </div>
    <div class="container">
      <div class="canvas-wrap"><canvas ref="canvas" width="900" height="560" /></div>
      <div class="loading t-label" />
      <div class="readout t-label">Year <span>{{ yearLabel }}</span></div>
      <div class="stats t-label">
        <div class="stat"><div class="label">Phase</div><div class="value">{{ phase }}%</div></div>
        <div class="stat"><div class="label">Record</div><div class="value">{{ span }}</div></div>
      </div>
      <div class="progress"><div class="progress-fill" /></div>
    </div>
  </div>
</template>

<style scoped>
.loader { --ix: 35vw; --iy: 15svh; position: fixed; inset: 0; z-index: 99; display: flex; justify-content: center; align-items: center; pointer-events: none; }
.background { position: absolute; inset: 0; z-index: 1; background-color: var(--color-black); clip-path: polygon(0 0, 100% 0, 100% 100%, 0 100%, 0 0, var(--ix) var(--iy), var(--ix) calc(100% - var(--iy)), calc(100% - var(--ix)) calc(100% - var(--iy)), calc(100% - var(--ix)) var(--iy), var(--ix) var(--iy)); clip-rule: evenodd; }
.mask { position: absolute; inset: 0; z-index: 2; }
.filter { position: absolute; z-index: -1; inset: calc(var(--iy) - 2px) calc(var(--ix) - 2px); background: var(--color-black); transform-origin: top; }
.container { position: absolute; z-index: 3; top: 15svh; bottom: 15svh; width: 90rem; border-bottom: 1px solid var(--color-grey-2); text-transform: uppercase; font-weight: 300; }
.canvas-wrap { position: absolute; inset: 6rem 4rem 6rem; display: flex; align-items: center; justify-content: center; }
.canvas-wrap canvas { width: 100%; height: 100%; object-fit: contain; animation: flicker 1.2s steps(1) 1; }
.loading { position: absolute; left: 0; bottom: 1rem; z-index: 3; padding: 0.4rem 1rem; border: 1px solid; animation: 1s step-start infinite flash; }
.loading::after { content: "Loading..."; }
.readout { position: absolute; top: 1rem; left: 0; display: flex; gap: 1.6rem; }
.readout span { color: var(--color-yellow); }
.stats { position: absolute; top: 1rem; right: 0; display: flex; flex-direction: column; gap: 0.2rem; }
.stat { display: flex; }
.stat .label { width: 10rem; color: var(--color-grey); }
.progress { position: absolute; left: 0; right: 0; bottom: -1px; height: 1px; }
.progress-fill { height: 100%; background: var(--color-yellow); transform-origin: left; transform: scaleX(0); }
@media (width <= 600px) {
  .loader { --ix: 6vw; --iy: 30svh; }
  .container { width: 88vw; top: 30svh; bottom: 30svh; font-size: 1.2rem; }
  .loading { bottom: -4rem; }
}
</style>
