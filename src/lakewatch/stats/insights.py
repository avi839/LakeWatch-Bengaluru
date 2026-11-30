"""Auto-written insights: every statement on the Lake 2026 poster (and more), computed from YOUR data products.

Output: data/processed/insights.json and outputs/INSIGHTS.md. Numbers are never typed in; they come from the tables.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from lakewatch.log import get_logger

log = get_logger()
SENSOR_EVENTS = {2003: "Landsat 7 scan-line failure", 2011: "Landsat 5 imaging ends", 2013: "Landsat 8 launch", 2021: "Landsat 9"}
POSTER_NAMES = ["rampura", "doddanekundi", "doddagubbi", "madivala", "ulsoor", "lalbagh"]


def _short(n: str) -> str:
    import re
    return re.sub(r"\s+", " ", re.sub(r"\b(kere|lake|tank)\b|\bgovt\.?", "", str(n), flags=re.I)).strip().title()


def build(cfg) -> list[dict]:
    p = cfg.path("processed")
    S = json.loads((p / "summary.json").read_text())
    tr = pd.read_parquet(p / "lake_trends.parquet")
    ly = pd.read_parquet(p / "lake_year.parquet")
    city = pd.read_parquet(p / "city_yearly.parquet")
    good = json.loads((p / "study_years.json").read_text())["good_years"]
    A = cfg.get("analysis")
    alpha, head = float(A["alpha"]), float(A["headline_min_area_ha"])
    t = tr[tr["tested"]]
    items: list[dict] = []

    def add(key, title, text, figs, data=None):
        items.append({"id": key, "title": title, "text": text, "figures": figs, "data": data or {}})

    rows = S.get("pixel_year_rows")
    n_maps = ly["year"].nunique() if False else int(city["year"].nunique())
    px = int(city["n"].iloc[0]) if len(city) else 0
    if rows:
        add("scale", "Scale of the analysis", f"{rows:,} pixel-year records ({n_maps} yearly maps x {px:,} pixels each) were scanned and aggregated with PySpark.", (["14_benchmark.png"] if (p / "benchmark_results.csv").exists() else []), {"rows": rows, "maps": n_maps, "pixels_per_map": px})
    empty = sorted(int(y) for y in city["year"] if y not in good)
    add("coverage", "Satellite coverage", f"The analysis covers {S['study_years'][0]}-{S['study_years'][1]} ({S['n_study_years']} years)." + (f" Maps for {empty[0]}-{empty[-1]} are empty over the study area and are excluded." if empty else ""), ["15_data_quality.png"], {"years": S["study_years"], "empty_years": empty})
    add("funnel", "From outlines to tested lakes", f"{S['lake_outlines']} lake outlines, {S['lakes_with_usable_data']} with usable satellite data, {S['lakes_trend_tested']} trend-tested (at least {A['min_usable_years']} usable years that reached {float(A['min_peak_water_share']) * 100:g}% water cover); {S['lakes_never_held_water']} lakes never held detectable water.", ["15_data_quality.png"], {k: S[k] for k in ("lake_outlines", "lakes_with_usable_data", "lakes_trend_tested", "lakes_never_held_water")})
    add("split", "Winners and losers", f"{S['significant_decline']} of {S['lakes_trend_tested']} lakes show a significant long-term decline in water cover, {S['significant_increase']} a significant increase and {S['no_clear_trend']} no clear trend (Theil-Sen slope, Mann-Kendall p < {alpha:g}). After false-discovery control: {S['significant_decline_fdr']} decline and {S['significant_increase_fdr']} increase. With {S['lakes_trend_tested']} tests, about {S['expected_false_positives_at_alpha']:g} significant trends could arise by chance.", ["01_lake_barcode.png", "02_slope_chart.png", "P1_winners_and_losers.png"], {k: S[k] for k in ("significant_decline", "significant_increase", "no_clear_trend", "significant_decline_fdr", "significant_increase_fdr")})
    names = t[t["persistent_loss"]].sort_values("area_ha", ascending=False)
    add("persistent", "Lakes that lose water however you slice it", f"{S['persistent_loss_lakes']} lakes lost more than {A['loss_threshold_points']:g} percentage points of water cover in all {len(A['windows'])} early-versus-late comparison windows" + (": " + ", ".join(f"{_short(n)} ({a:.0f} ha)" for n, a in zip(names["name"].head(8), names["area_ha"].head(8))) + ("..." if len(names) > 8 else ".") if len(names) else "."), ["02_slope_chart.png", "12_lorenz_loss.png"], {"lake_ids": S.get("persistent_loss_ids", names["lake_id"].tolist())})
    big = t[(t["area_ha"] >= head) & (t["p_mk"] < alpha)]
    dec, inc = big[big["slope_pp_yr"] < 0].nsmallest(3, "slope_pp_yr"), big[big["slope_pp_yr"] > 0].nlargest(3, "slope_pp_yr")
    fmt = lambda df: ", ".join(f"{_short(n)} ({a:.0f} ha, {s:+.2f} pts/yr)" for n, a, s in zip(df["name"], df["area_ha"], df["slope_pp_yr"]))
    add("steepest", f"Steepest trends (lakes of {head:g} ha or more)", f"Steepest decliners: {fmt(dec) or 'none'}. Steepest gainers: {fmt(inc) or 'none'}. Causes are not tested.", ["P1_winners_and_losers.png", "03_ranked_trends_ci.png"], {"decliners": dec["lake_id"].tolist(), "gainers": inc["lake_id"].tolist()})
    ch = t.dropna(subset=["change_ha"])
    bl, bg = ch.nsmallest(3, "change_ha"), ch.nlargest(3, "change_ha")
    add("area", "Largest water-area changes (first window)", "Biggest losses in hectares: " + ", ".join(f"{_short(n)} ({v:+.1f} ha)" for n, v in zip(bl["name"], bl["change_ha"])) + ". Biggest gains: " + ", ".join(f"{_short(n)} ({v:+.1f} ha)" for n, v in zip(bg["name"], bg["change_ha"])) + ".", ["08_loss_ledger.png"], {})
    ex = []
    for key in POSTER_NAMES:
        m = t[t["name"].str.lower().str.startswith(key)].sort_values("area_ha", ascending=False)
        if len(m) and pd.notna(m.iloc[0]["early_share"]):
            r = m.iloc[0]
            ex.append({"lake_id": int(r["lake_id"]), "name": r["name"], "area_ha": round(float(r["area_ha"]), 1), "early_pct": round(float(r["early_share"]) * 100), "late_pct": round(float(r["late_share"]) * 100), "slope_pp_yr": round(float(r["slope_pp_yr"]), 2)})
    if ex:
        add("examples", "The lakes shown on the poster", "; ".join(f"{_short(e['name'])} ({e['area_ha']:.0f} ha): {e['early_pct']}% to {e['late_pct']}% water cover, {e['slope_pp_yr']:+.2f} pts/yr" for e in ex) + ".", ["P3_before_after_poster_lakes.png", "P2_year_by_year.png", "06_before_after_panels.png"], {"lakes": ex})
    if S.get("perm_water_km2_early"):
        pe, pl, te, tl = S["perm_water_km2_early"], S["perm_water_km2_late"], S["tot_water_km2_early"], S["tot_water_km2_late"]
        add("region", "Region-wide surface water", f"Permanent water in the study window averaged {pe} km2 in {A['windows'][0][0]}-{A['windows'][0][1]} and {pl} km2 in {A['windows'][0][2]}-{A['windows'][0][3]} ({100 * (pl / pe - 1):+.0f}%); permanent plus seasonal water {te} to {tl} km2 ({100 * (tl / te - 1):+.0f}%).", ["17_region_water.png"], {"perm_early": pe, "perm_late": pl, "total_early": te, "total_late": tl})
    net = S["window_net_change_ha"]
    flips = len({np.sign(v) for v in net if v != 0}) > 1
    add("flip", "The net change depends on the comparison period" if flips else "The net change across comparison windows", f"Net change in water-covered area inside the outlines for the {len(net)} windows ({'; '.join(S['window_labels'])}): " + ", ".join(f"{v:+.0f} ha" for v in net) + (". The sign flips with the window chosen because rainfall swings dominate totals, so lake-level trends are more reliable than one total." if flips else "."), ["16_sensitivity_matrix.png", "09_rainfall_vs_water.png"], {"net_change_ha": net})
    c = city[city["year"].isin(good)]
    lo, hi = c.loc[c["perm_km2"].idxmin()], c.loc[c["perm_km2"].idxmax()]
    add("rain", "Dry and wet years", f"Region-wide permanent water swings between {lo['perm_km2']:.1f} km2 (lowest, {int(lo['year'])}) and {hi['perm_km2']:.1f} km2 (highest, {int(hi['year'])}); single years can mislead, so trends use every year.", ["17_region_water.png", "09_rainfall_vs_water.png"], {"low_year": int(lo["year"]), "high_year": int(hi["year"])})
    if "adj_p" in t.columns and t["adj_p"].notna().any():
        raw = t[t["direction"] == "decline"]
        kept = raw[(raw["adj_p"] < alpha) & (raw["adj_slope"] < 0)]
        add("adjusted", "Do the declines survive removing the climate signal?", f"{len(kept)} of {len(raw)} significant decliners remain significant declines after removing the climate signal (source: {t['rain_adjust_source'].iloc[0]}).", ["09_rainfall_vs_water.png"], {"kept": len(kept), "of": len(raw)})
    cp = t[t["cp_p"] < alpha].dropna(subset=["cp_year"])
    if len(cp):
        near = {y: int(((cp["cp_year"] - y).abs() <= 1).sum()) for y in SENSOR_EVENTS}
        top = cp["cp_year"].astype(int).value_counts().head(3)
        add("steps", "Step changes", f"{len(cp)} lakes show a significant step change (Pettitt test). Most common years: " + ", ".join(f"{y} ({n} lakes)" for y, n in top.items()) + ". Steps within one year of a Landsat sensor event: " + ", ".join(f"{SENSOR_EVENTS[y]} {y}: {n}" for y, n in near.items()) + ". Steps bunched at a sensor event deserve scrutiny against imagery.", ["10_changepoints.png"], {"near_sensor_event": near})
    lost = (-ch["change_ha"].clip(upper=0)).sort_values(ascending=False)
    if lost.sum() > 0:
        k = max(1, int(round(0.1 * len(lost))))
        add("concentration", "Is the loss concentrated?", f"The top 10% of lakes ({k} lakes) account for {100 * lost.head(k).sum() / lost.sum():.0f}% of all lost water area.", ["12_lorenz_loss.png"], {})
    for key, fname in (("valley", "ledger_valley.csv"), ("custodian", "ledger_custodian.csv")):
        f = p / fname
        if f.exists():
            L = pd.read_csv(f)
            if len(L):
                w = L.sort_values("net_change_ha").iloc[0]
                add(f"ledger_{key}", f"Loss ledger by {key}", f"Largest net loss by {key}: {w['group']} ({w['net_change_ha']:+.1f} ha over {int(w['n_lakes'])} lakes; {int(w['n_decline'])} significant decliners).", ["08_loss_ledger.png"], {})
    sp = p / "sensitivity.csv"
    if sp.exists():
        s2 = pd.read_csv(sp)
        add("robustness", "Robustness to analysis choices", f"Across {len(s2)} analysis variants the number of significant decliners ranges from {int(s2['sig_decline'].min())} to {int(s2['sig_decline'].max())}, significant gainers from {int(s2['sig_increase'].min())} to {int(s2['sig_increase'].max())}, persistent-loss lakes from {int(s2['persistent_loss'].min())} to {int(s2['persistent_loss'].max())}.", ["16_sensitivity_matrix.png"], {})
    return items


def run(cfg) -> list[dict]:
    items = build(cfg)
    p = cfg.path("processed")
    (p / "insights.json").write_text(json.dumps(items, indent=2), encoding="utf-8")
    out = cfg.path("figures").parent / "INSIGHTS.md"
    lines = ["# LakeWatch insights", "", "Written automatically from the data products by `python -m lakewatch insights`. Every number below is computed, not typed.", "",
             "Figure files are in `figures/` (P1-P3 are the charts shown on the Lake 2026 poster).", ""]
    for i, it in enumerate(items, 1):
        lines += [f"## {i}. {it['title']}", "", it["text"], "", "Figures: " + ", ".join(f"`{f}`" for f in it["figures"]), ""]
    out.write_text("\n".join(lines), encoding="utf-8")
    log.info("insights: %d written -> %s", len(items), out)
    return items
