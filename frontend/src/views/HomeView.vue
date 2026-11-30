<script setup lang="ts">
import { onMounted, ref, shallowRef } from "vue";
import { api, type ChangePoint, type Insight, type LakeListItem, type LakesGeoJSON, type Summary } from "@/lib/api";
import { layerContext, type LayerContext } from "@/lib/waterLayers";
import { ScrollTrigger } from "@/lib/motion";
import HomeHero from "@/sections/HomeHero.vue";
import HomeValues from "@/sections/HomeValues.vue";
import HomeRecord from "@/sections/HomeRecord.vue";
import HomeInsights from "@/sections/HomeInsights.vue";
import HomeCauses from "@/sections/HomeCauses.vue";
import ApiState from "@/components/ApiState.vue";
import AppFooter from "@/components/AppFooter.vue";

const summary = ref<Summary | null>(null);
const ctx = shallowRef<LayerContext | null>(null);
const lakes = shallowRef<LakeListItem[]>([]);
const geo = shallowRef<LakesGeoJSON | null>(null);
const insights = shallowRef<Insight[]>([]);
const changepoints = shallowRef<ChangePoint[]>([]);
const error = ref<unknown>(null);

onMounted(async () => {
  const results = await Promise.allSettled([api.summary(), layerContext(), api.lakes(), api.geojson(), api.insights(), api.changepoints()]);
  const [s, c, l, g, i, cp] = results;
  if (s.status === "fulfilled") summary.value = s.value; else error.value = s.reason;
  if (c.status === "fulfilled") ctx.value = c.value;
  if (l.status === "fulfilled") lakes.value = l.value.items;
  if (g.status === "fulfilled") geo.value = g.value;
  if (i.status === "fulfilled") insights.value = i.value;
  if (cp.status === "fulfilled") changepoints.value = cp.value;
  requestAnimationFrame(() => ScrollTrigger.refresh());
});
</script>

<template>
  <div class="page home">
    <HomeHero :summary="summary" :ctx="ctx" :lakes="lakes" :geo="geo" />
    <section v-if="error" class="api-error"><ApiState :error="error" /></section>
    <HomeValues :summary="summary" :ctx="ctx" :lakes="lakes" :geo="geo" />
    <HomeRecord :summary="summary" :ctx="ctx" :lakes="lakes" :geo="geo" :changepoints="changepoints" />
    <HomeCauses :ctx="ctx" :summary="summary" />
    <HomeInsights :insights="insights" />
    <AppFooter />
  </div>
</template>

<style scoped>
.api-error { padding: 4rem 1.6rem; border-top: 1px solid var(--color-grey-2); }
</style>
