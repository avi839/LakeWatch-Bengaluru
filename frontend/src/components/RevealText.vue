<script setup lang="ts">
// Heading / paragraph whose lines rise out of a mask. With scroll=true it plays when scrolled
// into view; with scroll=false it plays once the intro loader has opened.
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import { revealLines } from "@/lib/motion";
import { ui } from "@/lib/ui";

const props = withDefaults(defineProps<{ tag?: string; delay?: number; scroll?: boolean; stagger?: number }>(), { tag: "h2", delay: 0, scroll: true, stagger: 0.08 });
const el = ref<HTMLElement>();
let undo = () => {};
let alive = true;

function run() {
  document.fonts.ready.then(() => {
    if (!alive || !el.value) return;
    undo = revealLines(el.value, { delay: props.delay, scroll: props.scroll, stagger: props.stagger });
    el.value.style.visibility = "";
  });
}

onMounted(() => {
  if (props.scroll || ui.loaded) return run();
  if (el.value) el.value.style.visibility = "hidden";
  const stop = watch(() => ui.loaded, (v) => { if (v) { stop(); run(); } });
});
onBeforeUnmount(() => { alive = false; undo(); });
</script>

<template>
  <component :is="tag" ref="el"><slot /></component>
</template>
