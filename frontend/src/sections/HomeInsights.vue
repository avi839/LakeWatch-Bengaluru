<script setup lang="ts">
// Yellow carousel of headline insights (computed by the pipeline, /insights). Auto-advances on a
// timer shown by the progress bar and the cursor ring; click anywhere to skip to the next one.
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import type { Insight } from "@/lib/api";
import { pad3 } from "@/lib/format";
import { gsap, ScrollTrigger, SplitText, reducedMotion } from "@/lib/motion";
import { ui } from "@/lib/ui";

const props = defineProps<{ insights: Insight[] }>();
const PREFERRED = ["split", "persistent", "region", "adjusted", "concentration", "ledger_valley", "steps", "robustness", "flip"];
const items = computed(() => {
  const by = new Map(props.insights.map((i) => [i.id, i]));
  const pick = PREFERRED.map((id) => by.get(id)).filter((i): i is Insight => !!i && i.text.length <= 420);
  return pick.length ? pick : props.insights.slice(0, 6);
});

const root = ref<HTMLElement>();
const quote = ref<HTMLElement>();
const index = ref(0);
const fill = ref<HTMLElement>();
const DURATION = 9;
let timer: gsap.core.Tween | null = null;
let split: SplitText | null = null;
let inView = false;
let st: ScrollTrigger | null = null;
const timerState = { p: 0 };

const current = computed(() => items.value[index.value]);
const size = computed(() => {
  const n = current.value?.text.length ?? 0;
  return n > 300 ? "is-xs" : n > 200 ? "is-s" : n > 120 ? "is-m" : "";
});

function startTimer() {
  timer?.kill();
  timerState.p = 0;
  if (reducedMotion()) return;
  timer = gsap.to(timerState, { p: 1, duration: DURATION, ease: "none", paused: !inView,
    onUpdate: () => { if (fill.value) fill.value.style.transform = `scaleX(${timerState.p})`; if (ui.cursor.visible && ui.cursor.label === "Next") ui.cursor.progress = timerState.p; },
    onComplete: next });
}

async function animateIn() {
  await nextTick();
  split?.revert();
  if (!quote.value || reducedMotion()) return;
  split = SplitText.create(quote.value, { type: "lines", mask: "lines", linesClass: "line" });
  gsap.from(split.lines, { yPercent: 110, duration: 1.1, ease: "power4.out", stagger: 0.06 });
  gsap.fromTo(root.value!.querySelector(".quotee"), { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.6, delay: 0.4 });
}

function next() {
  if (!items.value.length) return;
  const go = () => { index.value = (index.value + 1) % items.value.length; animateIn(); startTimer(); };
  if (split && !reducedMotion()) gsap.to(split.lines, { yPercent: -110, duration: 0.6, ease: "power3.in", stagger: 0.03, onComplete: go });
  else go();
}

watch(() => items.value.length, (n) => { if (n) { index.value = 0; animateIn(); startTimer(); } });
onMounted(() => {
  st = ScrollTrigger.create({ trigger: root.value!, start: "top 60%", end: "bottom 40%",
    onToggle: (self) => { inView = self.isActive; inView ? timer?.play() : timer?.pause(); } });
  if (items.value.length) { document.fonts.ready.then(() => { animateIn(); startTimer(); }); }
});
onBeforeUnmount(() => { timer?.kill(); split?.revert(); st?.kill(); });
</script>

<template>
  <section v-if="items.length" ref="root" class="quotes" data-light data-cursor="Next" data-cursor-dark @click="next">
    <div class="pattern" />
    <div class="container">
      <div class="mark">“</div>
      <div class="indicator t-label">
        <div class="numbers"><span>{{ pad3(index + 1) }}</span><span>/</span><span>{{ pad3(items.length) }}</span></div>
        <div class="progress"><div ref="fill" class="fill" /></div>
      </div>
      <div class="blocks">
        <div class="block is-active">
          <blockquote :key="current.id" ref="quote" class="quote" :class="size">{{ current.text }}</blockquote>
          <div class="quotee t-label">{{ current.title }}<template v-if="current.figures[0]"> · Fig. {{ current.figures[0].replace(/\.(png|html)$/, "").replace(/_/g, " ") }}</template></div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.quotes { position: relative; height: 100svh; color: var(--color-black); background: var(--color-yellow); user-select: none; overflow: hidden; cursor: pointer; }
.pattern {
  position: absolute; inset: 0;
  background: repeating-linear-gradient(to bottom, transparent, transparent 0.4rem, var(--color-yellow) 0.4rem, var(--color-yellow) 15rem),
    repeating-linear-gradient(to right, var(--color-yellow-2), var(--color-yellow-2) 0.4rem, var(--color-yellow) 0.4rem, var(--color-yellow) 15rem);
  mask-image: linear-gradient(transparent, #000 50%, transparent);
}
.container { position: relative; z-index: 1; margin: 0 1.6rem; height: 100%; }
.mark { position: absolute; top: 11.6rem; font-family: var(--font-f-primary); font-size: 7.2rem; }
.indicator { position: absolute; top: 11.6rem; right: 0; display: flex; align-items: center; gap: 1.6rem; }
.numbers { display: flex; gap: 1.6rem; }
.progress { width: 29.2rem; height: 1px; background: color-mix(in srgb, var(--color-black) 30%, transparent); }
.fill { width: 100%; height: 100%; background: var(--color-black); transform-origin: 0; transform: scaleX(0); }
.blocks { height: 100%; }
.block { position: absolute; inset: 0; display: flex; flex-direction: column; justify-content: center; }
.quote { width: 132rem; font-family: var(--font-f-secondary); font-weight: 400; letter-spacing: -0.03em; font-size: 8rem; line-height: 0.9; text-wrap: balance; }
.quote.is-m { font-size: 6.4rem; line-height: 0.95; }
.quote.is-s { font-size: 5.2rem; line-height: 1; }
.quote.is-xs { font-size: 4.2rem; line-height: 1.05; letter-spacing: -0.02em; }
.quotee { position: absolute; right: 0; bottom: 4.6rem; text-align: right; }
@media screen and (aspect-ratio >= 16/9) { .mark { display: none; } }
@media (width <= 600px) {
  .container { margin: 0 1.2rem; }
  .mark { top: 4.8rem; font-size: 5rem; }
  .indicator { display: none; }
  .block { justify-content: flex-start; padding-top: 11rem; }
  .quote, .quote.is-m, .quote.is-s, .quote.is-xs { width: auto; font-size: 2.6rem; line-height: 1.11; letter-spacing: -0.0315em; }
  .quotee { right: 0; bottom: 3.6rem; }
}
</style>
