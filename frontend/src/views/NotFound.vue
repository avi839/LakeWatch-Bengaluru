<script setup lang="ts">
import BaseButton from "@/components/BaseButton.vue";
</script>

<template>
  <section class="nf">
    <div class="t-label code">Error 404 · no water here</div>
    <h1 class="t-display">This page has dried up.</h1>
    <BaseButton to="/">Back home</BaseButton>
  </section>
</template>

<style scoped>
.nf { min-height: 100svh; display: flex; flex-direction: column; justify-content: center; align-items: flex-start; gap: 3.2rem; padding: 0 1.6rem; }
.code { padding: 0.4rem 1rem; border: 1px solid; animation: 1s step-start infinite flash; }
</style>
