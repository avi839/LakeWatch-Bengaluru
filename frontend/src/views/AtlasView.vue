<script setup lang="ts">
// Map explorer. Yearly water overlay (recoloured /layers/{year}.png) with a time scrubber,
// optional "early water" layer, lake polygons coloured by trend direction or slope, a filterable
// list, and the lake detail panel. No third-party basemap by default (set VITE_BASEMAP_STYLE).
import { computed, nextTick, onBeforeUnmount, onMounted, ref, shallowRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { Map as MapLibreMap, setWorkerUrl, type ImageSource, type StyleSpecification, type ExpressionSpecification } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
// MapLibre looks for its worker next to its own module, which Vite relocates when bundling.
// Let Vite build the worker and hand MapLibre the resulting URL.
import maplibreWorkerUrl from "maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url";
setWorkerUrl(maplibreWorkerUrl);
import { api, type Direction, type LakeListItem, type LakesGeoJSON, type Summary } from "@/lib/api";
import { layer, layerContext, type LayerContext } from "@/lib/waterLayers";
import { featureBounds } from "@/lib/geo";
import { satelliteSource } from "@/lib/satellite";
import { DIRECTION_COLOR, DIRECTION_LABEL, num, shortName, signed } from "@/lib/format";
import { gsap, lockScroll, reducedMotion } from "@/lib/motion";
import ApiState from "@/components/ApiState.vue";
import LakePanel from "@/components/LakePanel.vue";

const route = useRoute();
const router = useRouter();
const mapEl = ref<HTMLElement>();
const root = ref<HTMLElement>();
let map: MapLibreMap | null = null;

const ctx = shallowRef<LayerContext | null>(null);
const geo = shallowRef<LakesGeoJSON | null>(null);
const lakes = shallowRef<LakeListItem[]>([]);
const summary = ref<Summary | null>(null);
const error = ref<unknown>(null);

const yearIdx = ref(0);
const playing = ref(false);
const showEarly = ref(false);
const colorBy = ref<"direction" | "slope">("direction");
const search = ref("");
const dirFilter = ref<Direction | "all">("all");
const selected = ref<number | null>(route.query.lake ? Number(route.query.lake) : null);
const listOpen = ref(true);

const years = computed(() => ctx.value?.years ?? []);
const year = computed(() => years.value[yearIdx.value] ?? null);
const city = computed(() => (year.value != null ? ctx.value?.city.get(year.value) : undefined));
const earlyWindow = computed<[number, number]>(() => {
  const m = summary.value?.window_labels?.[0]?.match(/(\d{4})-(\d{4})/);
  return m ? [Number(m[1]), Number(m[2])] : [years.value[0] ?? 1988, (years.value[0] ?? 1988) + 9];
});

const counts = computed(() => {
  const c: Record<string, number> = { all: lakes.value.length, decline: 0, increase: 0, none: 0, "not tested": 0 };
  lakes.value.forEach((l) => (c[l.direction] = (c[l.direction] ?? 0) + 1));
  return c;
});
const filtered = computed(() => {
  const q = search.value.trim().toLowerCase();
  return lakes.value
    .filter((l) => (dirFilter.value === "all" || l.direction === dirFilter.value) && (!q || (l.name ?? "").toLowerCase().includes(q)))
    .sort((a, b) => (a.slope_pp_yr ?? 99) - (b.slope_pp_yr ?? 99));
});

const fillColor = computed<ExpressionSpecification>(() =>
  colorBy.value === "direction"
    ? ["match", ["get", "direction"], "decline", DIRECTION_COLOR.decline, "increase", DIRECTION_COLOR.increase, "none", DIRECTION_COLOR.none, DIRECTION_COLOR["not tested"]]
    : ["case", ["!", ["has", "slope_pp_yr"]], DIRECTION_COLOR["not tested"], ["==", ["get", "slope_pp_yr"], null], DIRECTION_COLOR["not tested"],
        ["interpolate", ["linear"], ["to-number", ["get", "slope_pp_yr"], 0], -3, "#f1664d", -1, "#a8503e", 0, "#595a51", 1, "#4a9a7c", 3, "#00d399"]],
);

// Sentinel-2 cloudless imagery, desaturated and darkened so the water layer and lake colours read on top.
function satelliteStyle(): StyleSpecification {
  return {
    version: 8,
    sources: { sat: satelliteSource() },
    layers: [
      { id: "bg", type: "background", paint: { "background-color": "#13140e" } },
      { id: "sat", type: "raster", source: "sat", paint: { "raster-saturation": -0.55, "raster-brightness-max": 0.62, "raster-contrast": 0.1 } },
    ],
  };
}

async function earlyCanvas(): Promise<HTMLCanvasElement | null> {
  const [a, z] = earlyWindow.value;
  const imgs = (await Promise.all(years.value.filter((y) => y >= a && y <= z).map((y) => layer(y, "loss").catch(() => null)))).filter(Boolean) as HTMLCanvasElement[];
  if (!imgs.length) return null;
  const c = document.createElement("canvas");
  c.width = imgs[0].width; c.height = imgs[0].height;
  const g = c.getContext("2d")!;
  g.globalAlpha = 1 / imgs.length;
  imgs.forEach((i) => g.drawImage(i, 0, 0));
  return c;
}

async function updateWater() {
  if (!map || year.value == null) return;
  const y = year.value;
  const img = await layer(y, "water").catch(() => null);
  if (!img || y !== year.value || !map) return;
  (map.getSource("water") as ImageSource | undefined)?.updateImage({ image: img });
}

async function initMap() {
  const c = ctx.value!;
  const b = c.info.bounds;
  const coords: [[number, number], [number, number], [number, number], [number, number]] = [[b.west, b.north], [b.east, b.north], [b.east, b.south], [b.west, b.south]];
  const basemap = import.meta.env.VITE_BASEMAP_STYLE as string | undefined;
  map = new MapLibreMap({
    container: mapEl.value!, style: basemap || satelliteStyle(), bounds: [[b.west, b.south], [b.east, b.north]],
    fitBoundsOptions: { padding: 60 }, attributionControl: { compact: true, customAttribution: "Water: JRC Global Surface Water (Pekel et al. 2016) · Lakes: ATREE-CSEI / OpenCity" },
    dragRotate: false, pitchWithRotate: false, maxZoom: 17,
  });
  map.touchZoomRotate.disableRotation();
  map.on("load", async () => {
    if (!map) return;
    const first = await layer(year.value ?? c.years[0], "water");
    map.addSource("water", { type: "image", coordinates: coords });
    (map.getSource("water") as ImageSource).updateImage({ image: first });
    const early = await earlyCanvas();
    if (early) {
      map.addSource("early", { type: "image", coordinates: coords });
      (map.getSource("early") as ImageSource).updateImage({ image: early });
      map.addLayer({ id: "early", type: "raster", source: "early", paint: { "raster-opacity": showEarly.value ? 1 : 0, "raster-resampling": "nearest", "raster-opacity-transition": { duration: 400 } } });
    }
    map.addLayer({ id: "water", type: "raster", source: "water", paint: { "raster-opacity": 0.95, "raster-resampling": "nearest", "raster-fade-duration": 0 } });
    if (geo.value) {
      map.addSource("lakes", { type: "geojson", data: geo.value as never, promoteId: "lake_id" });
      map.addLayer({ id: "lakes-fill", type: "fill", source: "lakes", paint: { "fill-color": fillColor.value, "fill-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 0.45, 0.18] } });
      map.addLayer({ id: "lakes-line", type: "line", source: "lakes", paint: { "line-color": fillColor.value, "line-width": 1.1, "line-opacity": 0.9 } });
      map.addLayer({ id: "lakes-selected", type: "line", source: "lakes", filter: ["==", ["get", "lake_id"], selected.value ?? -1], paint: { "line-color": "#ebfc72", "line-width": 2.4 } });
      let hovered: number | null = null;
      map.on("mousemove", "lakes-fill", (e) => {
        const id = e.features?.[0]?.id as number | undefined;
        if (hovered != null && hovered !== id) map!.setFeatureState({ source: "lakes", id: hovered }, { hover: false });
        if (id != null) { hovered = id; map!.setFeatureState({ source: "lakes", id }, { hover: true }); }
        map!.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", "lakes-fill", () => { if (hovered != null) map!.setFeatureState({ source: "lakes", id: hovered }, { hover: false }); hovered = null; map!.getCanvas().style.cursor = ""; });
      map.on("click", "lakes-fill", (e) => { const id = e.features?.[0]?.properties?.lake_id; if (id != null) select(Number(id)); });
      if (selected.value != null) flyTo(selected.value);
    }
  });
}

function flyTo(id: number) {
  const f = geo.value?.features.find((x) => x.properties.lake_id === id);
  if (!f || !map) return;
  const panelW = window.innerWidth > 600 ? (window.innerWidth / 160) * 80 : 0;
  map.fitBounds(featureBounds(f), { padding: { top: 120, bottom: 200, left: listOpen.value && window.innerWidth > 600 ? (window.innerWidth / 160) * 42 : 40, right: panelW + 40 }, maxZoom: 15.5, duration: reducedMotion() ? 0 : 1400 });
}

function select(id: number | null) {
  selected.value = id;
  router.replace({ query: id != null ? { lake: String(id) } : {} });
}

watch(selected, (id) => {
  map?.getLayer("lakes-selected") && map.setFilter("lakes-selected", ["==", ["get", "lake_id"], id ?? -1]);
  if (id != null) flyTo(id);
});
watch(year, updateWater);
watch(showEarly, (v) => map?.getLayer("early") && map.setPaintProperty("early", "raster-opacity", v ? 1 : 0));
watch(fillColor, (c) => { if (!map?.getLayer("lakes-fill")) return; map.setPaintProperty("lakes-fill", "fill-color", c); map.setPaintProperty("lakes-line", "line-color", c); });

// playback: one year every 450 ms, loops
let playTimer: number | undefined;
watch(playing, (p) => {
  clearInterval(playTimer);
  if (p) playTimer = window.setInterval(() => { yearIdx.value = (yearIdx.value + 1) % Math.max(1, years.value.length); }, 450);
});
function onKey(e: KeyboardEvent) {
  if ((e.target as HTMLElement)?.tagName === "INPUT") return;
  if (e.key === "ArrowRight") yearIdx.value = Math.min(years.value.length - 1, yearIdx.value + 1);
  else if (e.key === "ArrowLeft") yearIdx.value = Math.max(0, yearIdx.value - 1);
  else if (e.key === " ") { e.preventDefault(); playing.value = !playing.value; }
  else if (e.key === "Escape" && selected.value != null) panel.value?.close();
}
const panel = ref<InstanceType<typeof LakePanel>>();

onMounted(async () => {
  lockScroll(true);
  window.addEventListener("keydown", onKey);
  try {
    const [c, g, l, s] = await Promise.all([layerContext(), api.geojson(), api.lakes(), api.summary()]);
    ctx.value = c; geo.value = g; lakes.value = l.items; summary.value = s;
    yearIdx.value = c.years.length - 1;
    await nextTick();
    initMap();
    if (!reducedMotion()) gsap.from(root.value!.querySelectorAll(".hud-in"), { autoAlpha: 0, y: 20, duration: 1, ease: "power4.out", stagger: 0.08, delay: 0.2 });
  } catch (e) { error.value = e; }
});
onBeforeUnmount(() => { lockScroll(false); window.removeEventListener("keydown", onKey); clearInterval(playTimer); map?.remove(); map = null; });
</script>

<template>
  <div ref="root" class="atlas">
    <div ref="mapEl" class="map" />
    <div v-if="error" class="error"><ApiState :error="error" /></div>

    <template v-else-if="ctx">
      <!-- list -->
      <aside class="list hud-in" :class="{ 'is-closed': !listOpen }" data-lenis-prevent>
        <div class="list-head">
          <h1 class="t-title blinker">Lake atlas</h1>
          <button class="t-micro toggle" :aria-expanded="listOpen" @click="listOpen = !listOpen">{{ listOpen ? "Hide" : "Lakes" }}</button>
        </div>
        <template v-if="listOpen">
          <input v-model="search" class="field" type="search" placeholder="Search lakes" aria-label="Search lakes by name" />
          <div class="chips">
            <button v-for="d in (['all', 'decline', 'increase', 'none', 'not tested'] as const)" :key="d" class="chip" :class="{ 'is-active': dirFilter === d }" @click="dirFilter = d">
              <i v-if="d !== 'all'" class="sw" :style="{ color: DIRECTION_COLOR[d] }" />{{ d === "all" ? "All" : DIRECTION_LABEL[d] }} {{ counts[d] ?? 0 }}
            </button>
          </div>
          <ul class="rows">
            <li v-for="l in filtered" :key="l.lake_id">
              <button class="row" :class="{ 'is-active': selected === l.lake_id }" @click="select(l.lake_id)">
                <i class="dot" :style="{ background: DIRECTION_COLOR[l.direction] }" />
                <span class="nm">{{ shortName(l.name, 30) }}</span>
                <span class="t-micro sl" :style="{ color: l.direction === 'decline' ? 'var(--color-red)' : l.direction === 'increase' ? 'var(--color-green)' : 'var(--color-grey)' }">{{ l.slope_pp_yr != null ? signed(l.slope_pp_yr, 2) : "—" }}</span>
              </button>
            </li>
            <li v-if="!filtered.length" class="t-micro empty">No lakes match</li>
          </ul>
          <div class="t-micro foot">Sorted by trend, pts / yr · {{ filtered.length }} lakes</div>
        </template>
      </aside>

      <!-- layer controls -->
      <div class="layers hud-in">
        <div class="t-micro lbl">Colour lakes by</div>
        <div class="chips">
          <button class="chip" :class="{ 'is-active': colorBy === 'direction' }" @click="colorBy = 'direction'">Direction</button>
          <button class="chip" :class="{ 'is-active': colorBy === 'slope' }" @click="colorBy = 'slope'">Slope</button>
        </div>
        <button class="chip early" :class="{ 'is-active': showEarly }" @click="showEarly = !showEarly"><i class="sw" style="color: var(--color-red)" />Early water {{ earlyWindow[0] }}–{{ earlyWindow[1] }}</button>
        <div class="legend t-micro">
          <template v-if="colorBy === 'direction'">
            <span v-for="d in (['decline', 'increase', 'none', 'not tested'] as const)" :key="d"><i :style="{ background: DIRECTION_COLOR[d] }" />{{ DIRECTION_LABEL[d] }}</span>
          </template>
          <template v-else><span class="ramp" /><span class="ends"><b>−3</b><b>0</b><b>+3 pts/yr</b></span></template>
          <span><i style="background: var(--color-creme)" />Water this year</span>
          <span><i style="background: color-mix(in srgb, var(--color-creme) 45%, transparent)" />Seasonal water</span>
        </div>
      </div>

      <!-- timeline -->
      <div class="timeline hud-in">
        <button class="play" :aria-label="playing ? 'Pause' : 'Play'" @click="playing = !playing">
          <svg v-if="!playing" viewBox="0 0 12 12"><path d="M2 1l9 5-9 5z" fill="currentColor" /></svg>
          <svg v-else viewBox="0 0 12 12"><path d="M2 1h3v10H2zM7 1h3v10H7z" fill="currentColor" /></svg>
        </button>
        <div class="year t-display">{{ year }}</div>
        <div class="scrub">
          <input v-model.number="yearIdx" type="range" min="0" :max="Math.max(0, years.length - 1)" step="1" aria-label="Year" />
          <div class="ticks t-micro"><span v-for="(y, i) in years" :key="y" :class="{ 'is-on': i === yearIdx, 'is-label': y % 5 === 0 }">{{ y % 5 === 0 ? y : "" }}</span></div>
        </div>
        <div class="readout t-micro">
          <div><span>Water</span>{{ city ? num(city.tot_km2, 2) : "—" }} km²</div>
          <div><span>Permanent</span>{{ city ? num(city.perm_km2, 2) : "—" }} km²</div>
          <div class="hint">← → · Space</div>
        </div>
      </div>
    </template>
    <div v-else class="error"><ApiState loading /></div>

    <LakePanel ref="panel" :lake-id="selected" @close="select(null)" />
  </div>
</template>

<style scoped>
.atlas { position: fixed; inset: 0; background: var(--color-black); overflow: hidden; }
.map { position: absolute; inset: 0; }
.error { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; }

.list { position: absolute; z-index: 5; top: 6.4rem; left: 1.6rem; bottom: 17rem; width: 40rem; display: flex; flex-direction: column; gap: 1.2rem; padding: 2rem; background: color-mix(in srgb, var(--color-black) 88%, transparent); border: 1px solid var(--color-grey-2); border-radius: 0.4rem; backdrop-filter: blur(8px); }
.list.is-closed { bottom: auto; }
.list-head { display: flex; justify-content: space-between; align-items: center; }
.toggle { color: var(--color-grey); }
.toggle:hover { color: var(--color-yellow); }
.chips { display: flex; flex-wrap: wrap; gap: 0.6rem; }
.rows { flex: 1; overflow-y: auto; margin: 0 -2rem; padding: 0 2rem; scrollbar-width: thin; scrollbar-color: var(--color-grey-2) transparent; overscroll-behavior: contain; }
.row { width: 100%; display: grid; grid-template-columns: 0.8rem 1fr auto; align-items: center; gap: 1.2rem; padding: 1rem 0; border-bottom: 1px solid var(--color-grey-2); text-align: left; transition: color 0.2s linear; }
.row:hover, .row.is-active { color: var(--color-yellow); }
.dot { width: 0.6rem; height: 0.6rem; }
.nm { font-family: var(--font-f-secondary); font-size: 1.5rem; }
.empty { padding: 2rem 0; color: var(--color-grey); }
.foot { color: var(--color-grey); }

.layers { position: absolute; z-index: 4; top: 6.4rem; right: 1.6rem; width: 30rem; display: flex; flex-direction: column; gap: 1rem; padding: 2rem; background: color-mix(in srgb, var(--color-black) 88%, transparent); border: 1px solid var(--color-grey-2); border-radius: 0.4rem; backdrop-filter: blur(8px); }
.lbl { color: var(--color-grey); }
.early { align-self: flex-start; }
.legend { display: flex; flex-direction: column; gap: 0.6rem; margin-top: 0.6rem; color: color-mix(in srgb, var(--color-creme) 70%, transparent); }
.legend i { display: inline-block; width: 0.8rem; height: 0.8rem; margin-right: 0.8rem; vertical-align: -0.1rem; }
.ramp { height: 0.8rem; background: linear-gradient(90deg, #f1664d, #a8503e, #595a51, #4a9a7c, #00d399); }
.ends { display: flex; justify-content: space-between; }
.ends b { font-weight: 300; }

.timeline { position: absolute; z-index: 4; left: 1.6rem; right: 1.6rem; bottom: 1.6rem; display: grid; grid-template-columns: auto auto 1fr auto; align-items: center; gap: 2.4rem; padding: 1.6rem 2.4rem; background: color-mix(in srgb, var(--color-black) 88%, transparent); border: 1px solid var(--color-grey-2); border-radius: 0.4rem; backdrop-filter: blur(8px); }
.play { width: 4.5rem; height: 4.5rem; display: flex; align-items: center; justify-content: center; background: var(--color-yellow); color: var(--color-black); border-radius: 0.4rem; clip-path: polygon(0 0, 100% 0, 100% calc(100% - 1rem), calc(100% - 1rem) 100%, 0 100%); }
.play svg { width: 1.2rem; height: 1.2rem; }
.year { font-size: 6.4rem; color: var(--color-yellow); min-width: 18rem; font-variant-numeric: tabular-nums; }
.scrub { position: relative; }
.scrub input { width: 100%; height: 2.4rem; background: transparent; cursor: pointer; }
.scrub input::-webkit-slider-runnable-track { height: 1px; background: var(--color-grey); }
.scrub input::-moz-range-track { height: 1px; background: var(--color-grey); }
.scrub input::-webkit-slider-thumb { appearance: none; width: 1.2rem; height: 2.4rem; margin-top: -1.2rem; background: var(--color-yellow); border-radius: 0.1rem; }
.scrub input::-moz-range-thumb { width: 1.2rem; height: 2.4rem; background: var(--color-yellow); border: 0; border-radius: 0.1rem; }
.ticks { display: flex; justify-content: space-between; margin-top: 0.4rem; color: var(--color-grey); }
.ticks span { flex: 1; text-align: center; min-width: 0; position: relative; }
.ticks span::before { content: ""; position: absolute; left: 50%; top: -0.8rem; width: 1px; height: 0.4rem; background: var(--color-grey-2); }
.ticks span.is-on { color: var(--color-yellow); }
.ticks span.is-on::before { background: var(--color-yellow); height: 0.8rem; }
.readout { display: flex; flex-direction: column; gap: 0.4rem; text-align: right; }
.readout span { color: var(--color-grey); margin-right: 1rem; }
.hint { color: var(--color-grey-2); }

@media (width <= 600px) {
  .list { left: 1.2rem; right: 1.2rem; width: auto; top: 5rem; bottom: auto; max-height: 45svh; }
  .layers { display: none; }
  .timeline { left: 1.2rem; right: 1.2rem; bottom: 1.2rem; grid-template-columns: auto 1fr; gap: 1.2rem; padding: 1.2rem; }
  .year { font-size: 3.6rem; min-width: 0; }
  .scrub { grid-column: span 2; }
  .readout { display: none; }
}
</style>
