<script setup lang="ts">
// Round follower cursor that appears over [data-cursor] elements with a mono label.
// When ui.cursor.progress is 0..1 a yellow ring draws around it (used as the carousel timer).
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { gsap } from "@/lib/motion";
import { bindCursor, ui } from "@/lib/ui";

const el = ref<HTMLElement>();
const touch = ref(false);
const R = 48;
const C = 2 * Math.PI * R;
const dash = computed(() => (ui.cursor.progress < 0 ? C : C * (1 - ui.cursor.progress)));
let unbind = () => {};
let xTo: gsap.QuickToFunc, yTo: gsap.QuickToFunc;

const move = (e: PointerEvent) => { if (e.pointerType === "mouse") { xTo(e.clientX); yTo(e.clientY); } };

onMounted(() => {
  touch.value = !window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  if (touch.value) return;
  xTo = gsap.quickTo(el.value!, "x", { duration: 0.5, ease: "power3.out" });
  yTo = gsap.quickTo(el.value!, "y", { duration: 0.5, ease: "power3.out" });
  window.addEventListener("pointermove", move, { passive: true });
  unbind = bindCursor(document);
});
onBeforeUnmount(() => { window.removeEventListener("pointermove", move); unbind(); });
</script>

<template>
  <div ref="el" class="cursor" :class="{ 'is-visible': ui.cursor.visible, 'is-dark': ui.cursor.dark, 'is-touch': touch }" aria-hidden="true">
    <div class="inner"><div class="label">{{ ui.cursor.label }}</div></div>
    <div class="outer">
      <svg viewBox="0 0 100 100" class="ring"><circle cx="50" cy="50" :r="R" class="progress" :stroke-dasharray="C" :stroke-dashoffset="dash" /></svg>
    </div>
  </div>
</template>

<style scoped>
.cursor {
  position: fixed; left: 0; top: 0; z-index: 99; pointer-events: none; display: flex; justify-content: center; align-items: center;
  width: 9rem; height: 9rem; margin: -4.5rem 0 0 -4.5rem; color: var(--color-creme); opacity: 0; transition: opacity 0.2s linear;
}
.cursor.is-touch { display: none; }
.cursor.is-visible { opacity: 1; }
.cursor.is-dark { color: var(--color-black); }
.outer { position: absolute; inset: 0; border-radius: 100%; border: 1px solid color-mix(in srgb, currentColor 20%, transparent); transform: scale(0.6); transition: transform 0.4s var(--ease-out-quart); }
.is-visible .outer { transform: scale(1); }
.ring { width: 100%; height: 100%; transform: rotate(-90deg); }
.progress { fill: none; stroke: var(--color-yellow); stroke-width: 3; }
.is-dark .progress { stroke: var(--color-black); }
.inner { position: absolute; display: flex; justify-content: center; align-items: center; width: 0.4rem; height: 0.4rem; }
.label { position: absolute; white-space: nowrap; text-transform: uppercase; font-size: 1.4rem; font-weight: 300; }
</style>
