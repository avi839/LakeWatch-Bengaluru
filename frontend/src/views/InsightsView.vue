<script setup lang="ts">
// Every headline insight as a sentence (computed by the pipeline) next to the figures that show
// it, followed by the full figure gallery on a creme ground with a lightbox.
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from "vue";
import { api, figureUrl, type Insight } from "@/lib/api";
import { pad3 } from "@/lib/format";
import { ScrollTrigger, gsap, lockScroll, reducedMotion, revealUp } from "@/lib/motion";
import RevealText from "@/components/RevealText.vue";
import ApiState from "@/components/ApiState.vue";
import AppFooter from "@/components/AppFooter.vue";

const insights = shallowRef<Insight[]>([]);
const files = shallowRef<string[]>([]);
const error = ref<unknown>(null);
const loading = ref(true);
const open = ref<string | null>(null);
const box = ref<HTMLElement>();

const pngs = computed(() => files.value.filter((f) => f.endsWith(".png") || f.endsWith(".gif")));
const htmls = computed(() => files.value.filter((f) => f.endsWith(".html")));
const has = (f: string) => files.value.includes(f);
const label = (f: string) => f.replace(/\.(png|gif|html)$/, "").replace(/^(P?\d+)_/, "$1 · ").replace(/_/g, " ");

function show(f: string) {
  open.value = f;
  lockScroll(true);
  requestAnimationFrame(() => { if (box.value && !reducedMotion()) gsap.fromTo(box.value, { clipPath: "inset(50% 0 50% 0)" }, { clipPath: "inset(0% 0 0% 0)", duration: 0.8, ease: "power4.inOut" }); });
}
function hide() {
  const done = () => { open.value = null; lockScroll(false); };
  if (box.value && !reducedMotion()) gsap.to(box.value, { clipPath: "inset(50% 0 50% 0)", duration: 0.6, ease: "power4.inOut", onComplete: done });
  else done();
}
function step(d: number) {
  if (!open.value) return;
  const i = pngs.value.indexOf(open.value);
  open.value = pngs.value[(i + d + pngs.value.length) % pngs.value.length];
}
const onKey = (e: KeyboardEvent) => { if (!open.value) return; if (e.key === "Escape") hide(); if (e.key === "ArrowRight") step(1); if (e.key === "ArrowLeft") step(-1); };

const cleanups: (() => void)[] = [];
onMounted(async () => {
  window.addEventListener("keydown", onKey);
  try {
    const [i, f] = await Promise.all([api.insights(), api.figures()]);
    insights.value = i; files.value = f.files;
  } catch (e) { error.value = e; }
  loading.value = false;
  requestAnimationFrame(() => {
    ScrollTrigger.refresh();
    document.querySelectorAll(".ins").forEach((el) => cleanups.push(revealUp(el.querySelectorAll(".rv"), el)));
    document.querySelectorAll(".gallery").forEach((el) => cleanups.push(revealUp(el.querySelectorAll(".fig"), el, { stagger: 0.05 })));
  });
});
onBeforeUnmount(() => { window.removeEventListener("keydown", onKey); cleanups.forEach((f) => f()); if (open.value) lockScroll(false); });
</script>

<template>
  <div class="page insights-page">
    <section class="intro">
      <div class="t-title blinker kicker">Insights</div>
      <RevealText tag="h1" class="t-display heading" :scroll="false">What thirty-four years of water say, in sentences.</RevealText>
      <RevealText tag="p" class="t-text lead" :scroll="false" :delay="0.2">Every number below is computed from the data by the pipeline. Causes are not tested here: the project maps where water is lost, not why.</RevealText>
    </section>

    <ApiState v-if="error || loading" :error="error" :loading="loading" />
    <template v-else>
      <ol class="list">
        <li v-for="(it, i) in insights" :key="it.id" class="ins">
          <div class="num t-label rv">{{ pad3(i + 1) }}</div>
          <div class="body">
            <h2 class="t-title blinker title rv">{{ it.title }}</h2>
            <p class="t-heading-s text rv">{{ it.text }}</p>
          </div>
          <div class="figs rv">
            <button v-for="f in it.figures.filter(has)" :key="f" class="thumb" data-cursor="View" @click="f.endsWith('.html') ? undefined : show(f)">
              <img v-if="!f.endsWith('.html')" :src="figureUrl(f)" :alt="label(f)" loading="lazy" />
              <span class="t-micro">{{ label(f) }}</span>
            </button>
          </div>
        </li>
      </ol>

      <section class="gallery-wrap" data-light>
        <div class="ghead">
          <RevealText tag="h2" class="t-heading">The figure gallery</RevealText>
          <p class="t-body">{{ pngs.length }} figures from <code>outputs/figures</code>. P1–P3 are the charts as printed on the poster.</p>
        </div>
        <div class="gallery">
          <button v-for="f in pngs" :key="f" class="fig" data-cursor="View" data-cursor-dark @click="show(f)">
            <span class="frame"><img :src="figureUrl(f)" :alt="label(f)" loading="lazy" /></span>
            <span class="t-micro cap blinker is-soft">{{ label(f) }}</span>
          </button>
          <a v-for="f in htmls" :key="f" class="fig is-html" :href="figureUrl(f)" target="_blank" rel="noopener">
            <span class="frame html t-label">Interactive · open ↗</span>
            <span class="t-micro cap">{{ label(f) }}</span>
          </a>
        </div>
      </section>
    </template>

    <AppFooter />

    <div v-if="open" class="lightbox" role="dialog" aria-modal="true" :aria-label="label(open)" @click.self="hide">
      <div ref="box" class="lb-inner">
        <div class="lb-bar t-label">
          <span class="blinker">{{ label(open) }}</span>
          <span class="lb-nav"><button @click="step(-1)">← Prev</button><button @click="step(1)">Next →</button><a :href="figureUrl(open)" target="_blank" rel="noopener">Full size ↗</a></span>
        </div>
        <img :src="figureUrl(open)" :alt="label(open)" />
      </div>
      <button class="lb-close" aria-label="Close" @click="hide"><svg viewBox="0 0 16 16"><path d="M8 0v16M0 8h16" stroke="currentColor" stroke-width="1.6" /></svg></button>
    </div>
  </div>
</template>

<style scoped>
.intro { padding: 18rem 1.6rem 8rem; }
.kicker { color: var(--color-yellow); margin-bottom: 3.2rem; }
.heading { max-width: 120rem; margin-bottom: 4rem; }
.lead { max-width: 52rem; margin-left: auto; margin-right: 20rem; color: color-mix(in srgb, var(--color-creme) 75%, transparent); }
.list { margin: 0 1.6rem 12rem; border-top: 1px solid var(--color-grey-2); }
.ins { display: grid; grid-template-columns: 12rem 1fr 38rem; gap: 3.2rem; padding: 4.8rem 0; border-bottom: 1px solid var(--color-grey-2); }
.num { color: var(--color-grey); }
.title { color: var(--color-yellow); margin-bottom: 2rem; }
.text { font-size: 3.2rem; line-height: 1.15; text-wrap: pretty; }
.figs { display: flex; flex-direction: column; gap: 1.2rem; }
.thumb { display: flex; align-items: center; gap: 1.2rem; text-align: left; color: var(--color-grey); transition: color 0.2s linear; }
.thumb:hover { color: var(--color-yellow); }
.thumb img { width: 12rem; height: 7rem; object-fit: cover; object-position: left top; background: #fff; border-radius: 0.2rem; }

.gallery-wrap { background: var(--color-creme); color: var(--color-black); padding: 14.5rem 1.6rem 11.5rem; }
.ghead { display: flex; justify-content: space-between; align-items: flex-end; gap: 4rem; margin-bottom: 7.5rem; }
.ghead .t-heading { width: 67rem; }
.ghead p { width: 38rem; }
.ghead code { font-family: var(--font-f-primary); font-size: 1.3rem; }
.gallery { display: grid; grid-template-columns: repeat(3, 1fr); gap: 3.2rem 1.6rem; }
.fig { display: flex; flex-direction: column; gap: 1.2rem; text-align: left; }
.frame { display: block; aspect-ratio: 4 / 3; background: #fff; border: 1px solid color-mix(in srgb, var(--color-black) 12%, transparent); border-radius: 0.4rem; overflow: hidden; clip-path: polygon(0 0, 100% 0, 100% calc(100% - 2.4rem), calc(100% - 2.4rem) 100%, 0 100%); transition: clip-path 0.35s var(--ease-out-cubic); }
.fig:hover .frame { clip-path: polygon(2.4rem 0, 100% 0, 100% 100%, 100% 100%, 0 100%, 0 2.4rem); }
.frame img { width: 100%; height: 100%; object-fit: contain; transition: transform 1s var(--ease-out-quart); }
.fig:hover .frame img { transform: scale(1.03); }
.frame.html { display: flex; align-items: center; justify-content: center; background: var(--color-black); color: var(--color-yellow); }
.cap { color: var(--color-black); }

.lightbox { position: fixed; inset: 0; z-index: 70; display: flex; align-items: center; justify-content: center; background: #000000b3; }
.lb-inner { width: min(140rem, 92vw); max-height: 88svh; display: flex; flex-direction: column; background: var(--color-black); border: 1px solid var(--color-grey-2); border-radius: 0.4rem; overflow: hidden; }
.lb-bar { display: flex; justify-content: space-between; align-items: center; padding: 1.6rem 2rem; border-bottom: 1px solid var(--color-grey-2); }
.lb-nav { display: flex; gap: 2.4rem; }
.lb-nav button:hover, .lb-nav a:hover { color: var(--color-yellow); }
.lb-inner img { flex: 1; min-height: 0; width: 100%; object-fit: contain; background: #fff; }
.lb-close { position: absolute; top: 1.6rem; right: 1.6rem; width: 4.2rem; height: 4.2rem; display: flex; align-items: center; justify-content: center; background: var(--color-yellow); color: var(--color-black); border-radius: 0.2rem; }
.lb-close svg { width: 1.2rem; height: 1.2rem; transform: rotate(45deg); }

@media (width <= 600px) {
  .intro { padding: 12rem 1.2rem 5rem; }
  .lead { margin: 0; }
  .list { margin: 0 1.2rem 8rem; }
  .ins { grid-template-columns: 1fr; gap: 1.6rem; padding: 3.2rem 0; }
  .text { font-size: 2.2rem; }
  .gallery-wrap { padding: 10rem 1.2rem 6rem; }
  .ghead { flex-direction: column; align-items: flex-start; }
  .ghead .t-heading, .ghead p { width: auto; }
  .gallery { grid-template-columns: 1fr; }
}
</style>
