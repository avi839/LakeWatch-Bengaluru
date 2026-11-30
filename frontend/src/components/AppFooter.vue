<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";
import { gsap, reducedMotion } from "@/lib/motion";
import { API_DOCS_URL } from "@/lib/api";

const mark = ref<SVGSVGElement>();
let tw: gsap.core.Tween | null = null;

onMounted(() => {
  if (reducedMotion() || !mark.value) return;
  // the giant wordmark rises out of its box as the footer scrolls in
  tw = gsap.from(mark.value.querySelector("text"), {
    y: 210, duration: 1.4, ease: "power4.out",
    scrollTrigger: { trigger: mark.value, start: "top 95%", once: true },
  });
});
onBeforeUnmount(() => { tw?.scrollTrigger?.kill(); tw?.kill(); });
</script>

<template>
  <footer class="footer">
    <div class="row">
      <div class="column corners is-tight">
        <h3 class="title t-title blinker">Explore</h3>
        <ul class="links">
          <li><RouterLink to="/atlas" class="link u-link">Lake atlas</RouterLink></li>
          <li><RouterLink to="/ledger" class="link u-link">Loss ledger</RouterLink></li>
          <li><RouterLink to="/insights" class="link u-link">Insights &amp; figures</RouterLink></li>
        </ul>
      </div>
      <div class="column corners is-tight">
        <h3 class="title t-title blinker">Data</h3>
        <ul class="links">
          <li><a class="link u-link" href="https://global-surface-water.appspot.com/" target="_blank" rel="noopener noreferrer">JRC Global Surface Water</a></li>
          <li><a class="link u-link" href="https://data.opencity.in/" target="_blank" rel="noopener noreferrer">Lake outlines · ATREE-CSEI / OpenCity</a></li>
          <li><a class="link u-link" :href="API_DOCS_URL" target="_blank" rel="noopener">API reference</a></li>
        </ul>
      </div>
      <div class="column corners is-tight">
        <h3 class="title t-title blinker">Read first</h3>
        <ul class="links">
          <li><RouterLink to="/method" class="link u-link">Method &amp; limits</RouterLink></li>
          <li class="note t-body">This project maps where water is lost. It does not test why.</li>
        </ul>
      </div>
    </div>
    <div class="row">
      <svg ref="mark" class="wordmark" viewBox="0 0 1535 210" role="img" aria-label="LakeWatch">
        <text x="0" y="180" textLength="1535" lengthAdjust="spacingAndGlyphs">LAKEWATCH</text>
      </svg>
    </div>
    <div class="row t-label legal">
      <RouterLink to="/" class="sublink u-link">©2026 LakeWatch Bengaluru</RouterLink>
      <span class="sublink">Pekel et al. (2016), Nature 540:418–422</span>
      <span class="sublink">Design language after INVERSA</span>
    </div>
  </footer>
</template>

<style scoped>
.footer { margin: 6.5rem 1.6rem 0; padding-bottom: 1.6rem; border-top: 1px solid var(--color-grey-2); }
.row { display: flex; }
.row:first-child, .row:nth-child(2) { border: 1px solid var(--color-grey-2); border-top: none; }
.row:nth-child(2) { padding: 6.6rem 1.6rem; overflow: hidden; }
.column { flex: 1; padding: 6.6rem; color: var(--color-creme); }
.column:not(:first-child) { border-left: 1px solid var(--color-grey-2); }
.title { margin-bottom: 9.5rem; }
.links { display: flex; flex-direction: column; gap: 0.4rem; }
.link { font-family: var(--font-f-secondary); font-size: 1.6rem; line-height: 1.62; }
.note { margin-top: 2rem; color: var(--color-grey); max-width: 28rem; }
.wordmark { width: 100%; height: auto; color: var(--color-yellow); overflow: hidden; }
.wordmark text { fill: currentColor; font-family: var(--font-f-secondary); font-size: 236px; letter-spacing: -0.04em; }
.legal { justify-content: space-between; margin: 1.6rem 0; color: var(--color-grey); }
.sublink { font-family: var(--font-f-secondary); font-size: 1.4rem; text-transform: none; }
@media (width <= 600px) {
  .footer { margin: 5rem 1.2rem 1.2rem; }
  .row:first-child { flex-direction: column; }
  .column { padding: 3.6rem 3rem; }
  .column:not(:first-child) { border-left: none; border-top: 1px solid var(--color-grey-2); }
  .title { margin-bottom: 3.6rem; }
  .row:nth-child(2) { padding: 3.6rem 1.2rem; }
  .legal { flex-wrap: wrap; gap: 1.2rem; }
}
</style>
