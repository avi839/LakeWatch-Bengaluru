<script setup lang="ts">
// Right-hand navigation panel. The page dims behind it; links rise in line by line and a
// yellow square flashes beside the hovered link.
import { nextTick, ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";
import { gsap, EASE, lockScroll, reducedMotion } from "@/lib/motion";
import { ui } from "@/lib/ui";
import { API_DOCS_URL } from "@/lib/api";

const route = useRoute();
const panel = ref<HTMLElement>();
const open = ref(false);
const links = [
  { to: "/", label: "Home" },
  { to: "/atlas", label: "Atlas" },
  { to: "/ledger", label: "Ledger" },
  { to: "/insights", label: "Insights" },
  { to: "/method", label: "Method" },
];

watch(() => ui.menuOpen, async (v) => {
  lockScroll(v);
  document.querySelector("main.main")?.classList.toggle("overlay-visible", v);
  if (v) {
    open.value = true;
    await nextTick();
    if (reducedMotion()) return;
    const el = panel.value!;
    gsap.timeline()
      .fromTo(el, { xPercent: 100 }, { xPercent: 0, duration: 1, ease: EASE.inOutQuart })
      .fromTo(el.querySelectorAll(".link"), { yPercent: 110 }, { yPercent: 0, duration: 1, stagger: 0.06, ease: EASE.outQuart }, "-=0.55")
      .fromTo(el.querySelectorAll(".fade"), { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.6, stagger: 0.05 }, "-=0.8");
  } else if (open.value) {
    if (reducedMotion()) { open.value = false; return; }
    gsap.to(panel.value!, { xPercent: 100, duration: 0.8, ease: EASE.inOutQuart, onComplete: () => { open.value = false; } });
  }
});

watch(() => route.fullPath, () => { ui.menuOpen = false; });
const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") ui.menuOpen = false; };
watch(open, (v) => (v ? window.addEventListener("keydown", onKey) : window.removeEventListener("keydown", onKey)));
</script>

<template>
  <div v-if="open" class="menu-root">
    <div class="scrim" @click="ui.menuOpen = false" />
    <nav id="site-menu" ref="panel" class="menu" aria-label="Main">
      <ul class="main-links">
        <li v-for="l in links" :key="l.to" class="item">
          <RouterLink :to="l.to" class="link" :class="{ 'is-active': route.path === l.to }">{{ l.label }}</RouterLink>
        </li>
      </ul>
      <ul class="social">
        <li class="fade"><a class="sublink u-link" :href="API_DOCS_URL" target="_blank" rel="noopener">API reference</a></li>
        <li class="fade"><a class="sublink u-link" href="https://global-surface-water.appspot.com/" target="_blank" rel="noopener noreferrer">JRC Global Surface Water</a></li>
      </ul>
      <div class="copyright fade"><span>©2026 LakeWatch Bengaluru</span><span>Landsat · JRC GSW v1.4</span></div>
    </nav>
  </div>
</template>

<style scoped>
.menu-root { position: fixed; inset: 0; z-index: 55; }
.scrim { position: absolute; inset: 0; }
.menu {
  position: absolute; inset: 0 0 0 auto; width: 80rem; padding: 0 20rem; display: flex; flex-direction: column; justify-content: center; align-items: flex-start;
  background: var(--color-black); border-left: 1px solid var(--color-grey-2); user-select: none;
}
.main-links { width: 100%; }
.item { overflow: hidden; margin: -1rem 0; padding: 1rem 0; }
.link {
  position: relative; display: flex; align-items: center; will-change: transform;
  font-family: var(--font-f-secondary); font-weight: 400; letter-spacing: -0.03em; font-size: 8rem; line-height: 9rem; transition: color 0.25s linear;
}
.link::before { content: ""; position: absolute; left: -3rem; width: 0.6rem; height: 0.6rem; background: var(--color-yellow); opacity: 0; }
.link.is-active { pointer-events: none; color: var(--color-yellow); }
@media (hover: hover) {
  .link:hover { color: var(--color-yellow); }
  .link:hover::before { animation: 1s step-start infinite flash; }
}
.social { margin: 5svh 0; display: flex; flex-direction: column; gap: 0.8rem; }
.sublink { font-family: var(--font-f-secondary); font-size: 1.6rem; line-height: 1.62; }
.copyright { position: absolute; inset: auto 1.6rem 1.6rem; display: flex; justify-content: space-between; color: var(--color-grey); font-family: var(--font-f-primary); text-transform: uppercase; font-size: 1.4rem; font-weight: 300; }
@media (width <= 600px) {
  .menu { width: 100vw; padding: 0 1.2rem; }
  .link { font-size: 5.6rem; line-height: 5rem; }
  .link::before { left: auto; right: 0; }
  .link.is-active::before { animation: 1s step-start infinite flash; }
  .social { margin: 8svh 0; }
  .copyright { inset: auto 1.2rem 1.2rem; font-size: 1.1rem; }
}
</style>
