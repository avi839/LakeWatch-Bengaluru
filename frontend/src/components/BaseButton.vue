<script setup lang="ts">
// Chamfered button: the bottom-right corner is clipped, and on hover the cut moves to the top-left.
import { computed } from "vue";
import { RouterLink } from "vue-router";

const props = defineProps<{ to?: string; href?: string; variant?: "yellow" | "dark" | "ghost"; type?: "button" | "submit" }>();
defineEmits<{ click: [MouseEvent] }>();
const tag = computed(() => (props.to ? RouterLink : props.href ? "a" : "button"));
const attrs = computed(() =>
  props.to ? { to: props.to } : props.href ? { href: props.href, target: "_blank", rel: "noopener noreferrer" } : { type: props.type ?? "button" },
);
</script>

<template>
  <component :is="tag" v-bind="attrs" class="base-button" :class="`is-${variant ?? 'yellow'}`" @click="$emit('click', $event)">
    <span class="title"><slot /></span>
  </component>
</template>

<style scoped>
.base-button {
  pointer-events: all; display: inline-flex; align-items: center; height: 4.5rem; padding: 0 2rem;
  font-family: var(--font-f-primary); text-transform: uppercase; font-size: 1.4rem; font-weight: 300; line-height: 1.28;
  border-radius: 0.4rem; white-space: nowrap;
  clip-path: polygon(0 0, 100% 0, 100% calc(100% - 1.5rem), calc(100% - 1.5rem) 100%, 0 100%, 0 0);
  transition: clip-path 0.25s ease-out;
}
.base-button:hover { clip-path: polygon(1.5rem 0, 100% 0, 100% 100%, 100% 100%, 0 100%, 0 1.5rem); }
.is-yellow { color: var(--color-black); background: var(--color-yellow); }
.is-dark { color: var(--color-creme); background: var(--color-black); }
.is-ghost { color: var(--color-creme); background: transparent; box-shadow: inset 0 0 0 1px var(--color-grey); }
</style>
