<script setup lang="ts">
// Ledger: hectares lost and gained by valley / custodian / ward (first comparison window),
// the full sortable lake table, and the sensitivity re-runs.
import { computed, onMounted, ref, shallowRef } from "vue";
import { api, type LakeListItem, type LedgerRow, type SensitivityRow, type Summary } from "@/lib/api";
import { DIRECTION_COLOR, DIRECTION_LABEL, num, pct, signed } from "@/lib/format";
import { ScrollTrigger, gsap, reducedMotion } from "@/lib/motion";
import RevealText from "@/components/RevealText.vue";
import ApiState from "@/components/ApiState.vue";
import LakePanel from "@/components/LakePanel.vue";
import AppFooter from "@/components/AppFooter.vue";

type Group = "valleys" | "custodians" | "wards";
const group = ref<Group>("valleys");
const ledgers = shallowRef<Record<Group, LedgerRow[]>>({ valleys: [], custodians: [], wards: [] });
const lakes = shallowRef<LakeListItem[]>([]);
const sens = shallowRef<SensitivityRow[]>([]);
const summary = ref<Summary | null>(null);
const error = ref<unknown>(null);
const loading = ref(true);
const selected = ref<number | null>(null);

const rows = computed(() => [...ledgers.value[group.value]].sort((a, b) => a.net_change_ha - b.net_change_ha));
const maxHa = computed(() => Math.max(1, ...rows.value.flatMap((r) => [Math.abs(r.loss_ha), Math.abs(r.gain_ha)])));

type SortKey = "name" | "area_ha" | "direction" | "slope_pp_yr" | "change_pp" | "change_ha" | "cp_year";
const sortKey = ref<SortKey>("slope_pp_yr");
const desc = ref(false);
const q = ref("");
const table = computed(() => {
  const s = q.value.trim().toLowerCase();
  const list = lakes.value.filter((l) => !s || [l.name, l.valley, l.custodian, l.ward].some((v) => (v ?? "").toLowerCase().includes(s)));
  const k = sortKey.value;
  return [...list].sort((a, b) => {
    const va = a[k], vb = b[k];
    if (va == null && vb == null) return 0;
    if (va == null) return 1;
    if (vb == null) return -1;
    const c = typeof va === "string" ? va.localeCompare(String(vb)) : (va as number) - (vb as number);
    return desc.value ? -c : c;
  });
});
function sortBy(k: SortKey) { if (sortKey.value === k) desc.value = !desc.value; else { sortKey.value = k; desc.value = k === "area_ha"; } }
const cols: { k: SortKey; label: string; num?: boolean }[] = [
  { k: "name", label: "Lake" }, { k: "area_ha", label: "Area ha", num: true }, { k: "direction", label: "Direction" },
  { k: "slope_pp_yr", label: "Trend pts/yr [95%]", num: true }, { k: "change_pp", label: "Early → late", num: true },
  { k: "change_ha", label: "Change ha", num: true }, { k: "cp_year", label: "Step", num: true },
];

onMounted(async () => {
  try {
    const [v, c, w, l, s, sm] = await Promise.all([api.valleys(), api.custodians(), api.wards(), api.lakes(), api.sensitivity(), api.summary()]);
    ledgers.value = { valleys: v, custodians: c, wards: w };
    lakes.value = l.items; sens.value = s; summary.value = sm;
  } catch (e) { error.value = e; }
  loading.value = false;
  requestAnimationFrame(() => {
    ScrollTrigger.refresh();
    if (!reducedMotion()) gsap.from(".ledger .bar-fill", { scaleX: 0, duration: 1.4, ease: "power4.out", stagger: 0.03, scrollTrigger: { trigger: ".ledger", start: "top 80%", once: true } });
  });
});
</script>

<template>
  <div class="page ledger-page">
    <section class="intro">
      <div class="t-title blinker kicker">Ledger</div>
      <RevealText tag="h1" class="t-display heading" :scroll="false">Who holds the water that was lost.</RevealText>
      <RevealText tag="p" class="t-text lead" :scroll="false" :delay="0.2">Hectares of water gained and lost inside lake outlines, {{ summary?.window_labels?.[0] ?? "first window" }}, summed by valley, custodian and ward.</RevealText>
    </section>

    <ApiState v-if="error || loading" :error="error" :loading="loading" />
    <template v-else>
      <section class="block ledger">
        <div class="tabs">
          <button v-for="g in (['valleys', 'custodians', 'wards'] as const)" :key="g" class="chip" :class="{ 'is-active': group === g }" @click="group = g">{{ g }}</button>
        </div>
        <div class="lrows">
          <div class="lrow head t-micro"><span>Group</span><span>Lakes</span><span class="c">Lost ← · → Gained (ha)</span><span class="r">Net ha</span></div>
          <div v-for="r in rows" :key="r.group" class="lrow">
            <span class="g">{{ r.group }}</span>
            <span class="t-micro n">{{ r.n_lakes }} · <b class="neg">{{ r.n_decline }}↓</b> <b class="pos">{{ r.n_increase }}↑</b></span>
            <span class="bars">
              <span class="half is-loss"><span class="bar-fill" :style="{ width: (Math.abs(r.loss_ha) / maxHa) * 100 + '%' }" /></span>
              <span class="half is-gain"><span class="bar-fill" :style="{ width: (Math.abs(r.gain_ha) / maxHa) * 100 + '%' }" /></span>
            </span>
            <span class="r net" :class="r.net_change_ha < 0 ? 'neg' : 'pos'">{{ signed(r.net_change_ha, 1) }}</span>
          </div>
        </div>
      </section>

      <section class="block">
        <div class="bhead">
          <h2 class="t-heading-s">All lakes</h2>
          <input v-model="q" class="field search" type="search" placeholder="Filter by lake, valley, custodian or ward" aria-label="Filter lakes" />
        </div>
        <div class="table-wrap" data-lenis-prevent>
          <table class="table">
            <thead>
              <tr>
                <th v-for="c in cols" :key="c.k" :class="{ num: c.num }" :aria-sort="sortKey === c.k ? (desc ? 'descending' : 'ascending') : 'none'">
                  <button class="t-micro th" :class="{ 'is-on': sortKey === c.k }" @click="sortBy(c.k)">{{ c.label }}<i v-if="sortKey === c.k">{{ desc ? "↓" : "↑" }}</i></button>
                </th>
                <th class="t-micro">Persistent</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="l in table" :key="l.lake_id" tabindex="0" @click="selected = l.lake_id" @keydown.enter="selected = l.lake_id">
                <td class="nm">{{ l.name }}<div class="t-micro sub">{{ [l.valley, l.custodian].filter(Boolean).join(" · ") }}</div></td>
                <td class="num">{{ num(l.area_ha, 1) }}</td>
                <td><span class="dir t-micro"><i :style="{ background: DIRECTION_COLOR[l.direction] }" />{{ DIRECTION_LABEL[l.direction] }}</span></td>
                <td class="num">{{ signed(l.slope_pp_yr, 2) }} <span class="ci">[{{ signed(l.slope_lo, 2) }}, {{ signed(l.slope_hi, 2) }}]</span></td>
                <td class="num">{{ pct(l.early_share) }} → {{ pct(l.late_share) }}</td>
                <td class="num" :class="(l.change_ha ?? 0) < 0 ? 'neg' : 'pos'">{{ signed(l.change_ha, 1) }}</td>
                <td class="num">{{ l.cp_year ?? "—" }}</td>
                <td class="t-micro">{{ l.persistent_loss ? "Yes" : "" }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="t-micro footnote">Step = Pettitt change-point year (shown for every lake; the lake panel says whether it is significant). Click a row for the full record.</p>
      </section>

      <section class="block">
        <div class="bhead"><h2 class="t-heading-s">Does the answer survive other choices?</h2></div>
        <div class="table-wrap" data-lenis-prevent>
          <table class="table is-sens">
            <thead><tr><th class="t-micro">Variant</th><th class="t-micro num">Tested</th><th class="t-micro num">Decline</th><th class="t-micro num">Increase</th><th class="t-micro num">Persistent loss</th><th class="t-micro num">Net ha, window 1</th></tr></thead>
            <tbody>
              <tr v-for="s in sens" :key="s.variant" :class="{ 'is-base': s.variant === 'baseline', 'is-perm': s.variant === 'permanent water only' }">
                <td class="nm">{{ s.variant }}</td><td class="num">{{ s.lakes_tested }}</td><td class="num">{{ s.sig_decline }}</td><td class="num">{{ s.sig_increase }}</td><td class="num">{{ s.persistent_loss }}</td>
                <td class="num" :class="s.net_change_ha_window1 < 0 ? 'neg' : 'pos'">{{ signed(s.net_change_ha_window1, 1) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p class="t-micro footnote">JRC notes that v1.4 may overestimate seasonal water in 2016–2021. The "permanent water only" row is the check that ignores seasonal water; it matters most for gains.</p>
      </section>
    </template>

    <AppFooter />
    <LakePanel :lake-id="selected" @close="selected = null" />
  </div>
</template>

<style scoped>
.intro { padding: 18rem 1.6rem 8rem; }
.kicker { color: var(--color-yellow); margin-bottom: 3.2rem; }
.heading { max-width: 110rem; margin-bottom: 4rem; }
.lead { max-width: 52rem; margin-left: auto; margin-right: 20rem; color: color-mix(in srgb, var(--color-creme) 75%, transparent); }
.block { margin: 0 1.6rem 12rem; }
.tabs { display: flex; gap: 0.8rem; margin-bottom: 3.2rem; }
.lrows { border-top: 1px solid var(--color-grey-2); }
.lrow { display: grid; grid-template-columns: 28rem 14rem 1fr 12rem; align-items: center; gap: 2.4rem; padding: 1.6rem 0; border-bottom: 1px solid var(--color-grey-2); }
.lrow.head { color: var(--color-grey); padding: 1rem 0; }
.lrow .c { text-align: center; }
.lrow .r { text-align: right; }
.g { font-family: var(--font-f-secondary); font-size: 2rem; }
.n { color: var(--color-grey); }
.n b { font-weight: 300; }
.bars { display: grid; grid-template-columns: 1fr 1fr; gap: 2px; height: 1.6rem; }
.half { position: relative; background: color-mix(in srgb, var(--color-creme) 4%, transparent); }
.half .bar-fill { position: absolute; top: 0; bottom: 0; }
.half.is-loss .bar-fill { right: 0; background: var(--color-red); transform-origin: right; }
.half.is-gain .bar-fill { left: 0; background: var(--color-green); transform-origin: left; }
.net { font-family: var(--font-f-secondary); font-size: 2.4rem; letter-spacing: -0.02em; }
.neg { color: var(--color-red); }
.pos { color: var(--color-green); }
.bhead { display: flex; justify-content: space-between; align-items: flex-end; gap: 3.2rem; margin-bottom: 3.2rem; }
.search { max-width: 52rem; }
.table-wrap { overflow-x: auto; border-top: 1px solid var(--color-grey-2); }
.table { width: 100%; min-width: 96rem; }
.table th { text-align: left; padding: 1.2rem 1.2rem 1.2rem 0; border-bottom: 1px solid var(--color-grey-2); color: var(--color-grey); font-weight: 300; }
.table th.num, .table td.num { text-align: right; }
.th { display: inline-flex; gap: 0.6rem; color: inherit; transition: color 0.2s linear; }
.th:hover, .th.is-on { color: var(--color-yellow); }
.table td { padding: 1.4rem 1.2rem 1.4rem 0; border-bottom: 1px solid var(--color-grey-2); font-size: 1.3rem; font-variant-numeric: tabular-nums; }
.table tbody tr { cursor: pointer; transition: background-color 0.2s linear; }
.table tbody tr:hover, .table tbody tr:focus-visible { background: color-mix(in srgb, var(--color-creme) 5%, transparent); outline: none; }
.is-sens tbody tr { cursor: default; }
.nm { font-family: var(--font-f-secondary); font-size: 1.6rem !important; }
.sub { color: var(--color-grey); margin-top: 0.4rem; }
.dir { display: inline-flex; align-items: center; gap: 0.8rem; }
.dir i { width: 0.6rem; height: 0.6rem; }
.ci { color: var(--color-grey); font-size: 1.1rem; }
.is-base td { color: var(--color-yellow); }
.is-perm td.nm::after { content: " · JRC v1.4 check"; color: var(--color-grey); font-family: var(--font-f-primary); font-size: 1.1rem; text-transform: uppercase; }
.footnote { margin-top: 1.6rem; color: var(--color-grey); white-space: normal; max-width: 90rem; line-height: 1.6; }
@media (width <= 600px) {
  .intro { padding: 12rem 1.2rem 5rem; }
  .lead { margin: 0; }
  .block { margin: 0 1.2rem 8rem; }
  .lrow { grid-template-columns: 1fr auto; gap: 1rem; }
  .lrow .bars { grid-column: span 2; }
  .lrow.head { display: none; }
  .bhead { flex-direction: column; align-items: stretch; }
}
</style>
