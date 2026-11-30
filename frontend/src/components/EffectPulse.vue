<script setup lang="ts">
// Concentric sonar rings around a dot (hotspot marker).
withDefaults(defineProps<{ rings?: number }>(), { rings: 2 });
</script>

<template>
  <div class="effect-pulse" aria-hidden="true">
    <div v-for="i in rings" :key="i" class="pulse" :style="{ animationDelay: `${(i - 1) * 0.9}s` }" />
  </div>
</template>

<style scoped>
.effect-pulse { position: absolute; display: flex; align-items: center; justify-content: center; will-change: transform; color: currentColor; }
.effect-pulse::before { content: ""; position: absolute; z-index: 1; width: 1rem; height: 1rem; border-radius: 100%; background: currentColor; }
.pulse { position: absolute; inset: 0; border-radius: 100%; background: currentColor; animation: pulse 1.8s var(--ease-out-quad) infinite; }
@media (width <= 600px) { .effect-pulse::before { width: 0.6rem; height: 0.6rem; } }
</style>
