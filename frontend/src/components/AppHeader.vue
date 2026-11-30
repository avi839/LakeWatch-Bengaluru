<script setup lang="ts">
import { RouterLink } from "vue-router";
import { ui } from "@/lib/ui";
</script>

<template>
  <header class="header" :class="{ 'is-light': ui.headerLight && !ui.menuOpen, 'is-menu': ui.menuOpen }">
    <RouterLink to="/" class="logo" aria-label="LakeWatch home">LAKEWATCH</RouterLink>
    <button class="menu-button" :aria-expanded="ui.menuOpen" aria-controls="site-menu" @click="ui.menuOpen = !ui.menuOpen">
      <span class="label">{{ ui.menuOpen ? "Close" : "Menu" }}</span>
      <svg class="cross-svg" viewBox="0 0 16 16" aria-hidden="true"><path d="M8 0v16M0 8h16" stroke="currentColor" stroke-width="1.4" /></svg>
    </button>
  </header>
</template>

<style scoped>
.header {
  position: fixed; inset: 0 0 auto; z-index: 60; display: flex; justify-content: space-between; align-items: center;
  padding: 1.6rem; pointer-events: none; font-family: var(--font-f-secondary); font-size: 1.6rem; color: var(--color-creme);
  transition: color 0.25s linear;
}
.header.is-light { color: var(--color-black); }
.logo, .menu-button { pointer-events: auto; }
.logo { letter-spacing: 0.02em; }
.menu-button { display: flex; align-items: center; gap: 0.8rem; }
.cross-svg { width: 1.6rem; height: 1.6rem; transform-origin: 50%; transition: transform 0.25s linear; }
.is-menu .cross-svg { transform: rotate(45deg); }
@media (width <= 600px) { .header { padding: 1.2rem; } }
</style>
