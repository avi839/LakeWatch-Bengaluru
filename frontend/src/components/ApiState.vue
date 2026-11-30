<script setup lang="ts">
// Loading / error states in the HUD style. Tells the user exactly which command fixes the problem.
import { computed } from "vue";
import { ApiError } from "@/lib/api";

const props = defineProps<{ error?: unknown; loading?: boolean; compact?: boolean }>();
const info = computed(() => {
  const e = props.error;
  if (!e) return null;
  if (e instanceof ApiError) {
    if (e.kind === "offline") return { title: "API offline", text: "Start the API in the project folder, then reload.", cmd: "python -m lakewatch serve" };
    if (e.kind === "no-data") return { title: "No data products", text: e.message, cmd: "python -m lakewatch all" };
    if (e.kind === "not-found") return { title: "Not found", text: e.message, cmd: "" };
    return { title: `Error ${e.status}`, text: e.message, cmd: "" };
  }
  return { title: "Error", text: e instanceof Error ? e.message : String(e), cmd: "" };
});
</script>

<template>
  <div class="status" :class="{ 'is-compact': compact }" role="status">
    <template v-if="info">
      <div class="badge t-label">{{ info.title }}</div>
      <p class="t-body text">{{ info.text }}</p>
      <code v-if="info.cmd" class="cmd t-label">{{ info.cmd }}</code>
    </template>
    <div v-else-if="loading" class="loading t-label">Loading</div>
  </div>
</template>

<style scoped>
.status { min-height: 30rem; display: flex; flex-direction: column; justify-content: center; align-items: center; gap: 2.4rem; text-align: center; }
.status.is-compact { min-height: 12rem; gap: 1.2rem; }
.badge { padding: 0.4rem 1rem; color: var(--color-creme); background: var(--color-red); border-radius: 0.2rem; }
.text { max-width: 44rem; color: color-mix(in srgb, currentColor 70%, transparent); }
.cmd { padding: 1rem 1.6rem; border: 1px solid var(--color-grey-2); color: var(--color-yellow); text-transform: none; }
.loading { padding: 0.4rem 1rem; border: 1px solid; animation: 1s step-start infinite flash; }
.loading::after { content: "..."; }
</style>
