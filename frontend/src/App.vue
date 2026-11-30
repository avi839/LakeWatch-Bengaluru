<script setup lang="ts">
// App shell: intro loader, cursor, header, menu, and the page curtain transition.
// Leaving a page: a dotted black curtain wipes up over it. Entering: the curtain lifts off the top.
import { nextTick, onMounted, ref } from "vue";
import { RouterView, useRoute } from "vue-router";
import { gsap, EASE, ScrollTrigger, initSmoothScroll, reducedMotion, scrollTop } from "@/lib/motion";
import { ui } from "@/lib/ui";
import AppLoader from "@/components/AppLoader.vue";
import AppCursor from "@/components/AppCursor.vue";
import AppHeader from "@/components/AppHeader.vue";
import AppMenu from "@/components/AppMenu.vue";

const route = useRoute();
const curtain = ref<HTMLElement>();
let lightTriggers: ScrollTrigger[] = [];

function watchLightSections() {
  lightTriggers.forEach((t) => t.kill());
  const active = new Set<Element>();
  lightTriggers = [...document.querySelectorAll("main [data-light]")].map((el) =>
    ScrollTrigger.create({
      trigger: el, start: "top 3%", end: "bottom 3%",
      onToggle: (self) => { self.isActive ? active.add(el) : active.delete(el); ui.headerLight = active.size > 0; },
    }),
  );
  ui.headerLight = false;
}

function onLeave(_el: Element, done: () => void) {
  ui.transitioning = true;
  if (reducedMotion()) return done();
  gsap.fromTo(curtain.value!, { clipPath: "inset(100% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: 0.8, ease: EASE.inOutQuart, onComplete: done });
}

async function onEnter(_el: Element, done: () => void) {
  scrollTop(true);
  await nextTick();
  ScrollTrigger.refresh();
  watchLightSections();
  if (reducedMotion()) { ui.transitioning = false; return done(); }
  gsap.fromTo(curtain.value!, { clipPath: "inset(0% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 100% 0%)", duration: 0.9, delay: 0.15, ease: EASE.inOutQuart, onComplete: () => { ui.transitioning = false; done(); } });
}

onMounted(() => {
  initSmoothScroll();
  // first page: no curtain, the loader does the reveal
  requestAnimationFrame(() => { ScrollTrigger.refresh(); watchLightSections(); });
  // pages render light sections after their data arrives and then call ScrollTrigger.refresh()
  ScrollTrigger.addEventListener("refresh", () => {
    if (document.querySelectorAll("main [data-light]").length !== lightTriggers.length) setTimeout(watchLightSections, 0);
  });
  window.addEventListener("load", () => ScrollTrigger.refresh());
});
</script>

<template>
  <AppLoader />
  <AppCursor />
  <AppHeader />
  <AppMenu />
  <main class="main">
    <RouterView v-slot="{ Component }">
      <Transition :css="false" mode="out-in" @leave="onLeave" @enter="onEnter">
        <component :is="Component" :key="route.path" />
      </Transition>
    </RouterView>
  </main>
  <div ref="curtain" class="curtain dots-bg" aria-hidden="true"><div class="t-label tag" /></div>
</template>

<style scoped>
.curtain { position: fixed; inset: 0; z-index: 80; pointer-events: none; background-color: var(--color-black); clip-path: inset(100% 0 0 0); display: flex; align-items: center; justify-content: center; }
.tag { padding: 0.4rem 1rem; border: 1px solid var(--color-creme); animation: 1s step-start infinite flash; }
.tag::after { content: "Loading..."; }
</style>
