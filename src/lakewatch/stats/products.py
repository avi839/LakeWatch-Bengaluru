"""Stage "trends": L3 lake-year table -> L4 science products (trends, change points, windows, ledgers, summary)."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from lakewatch.log import get_logger, timed
from lakewatch.stats import rainfall as rain_mod
from lakewatch.stats.fdr import bh_qvalues
from lakewatch.stats.trends import trend_table, wide_water_pct
from lakewatch.stats.windows import window_changes

log = get_logger()


def _ledger(df: pd.DataFrame, key: str) -> pd.DataFrame:
    g = df.groupby(key)
    out = pd.DataFrame({
        "n_lakes": g.size(),
        "n_decline": g["direction"].apply(lambda s: int((s == "decline").sum())),
        "n_increase": g["direction"].apply(lambda s: int((s == "increase").sum())),
        "loss_ha": g["change_ha"].apply(lambda s: float(s[s < 0].sum())),
        "gain_ha": g["change_ha"].apply(lambda s: float(s[s > 0].sum())),
        "net_change_ha": g["change_ha"].sum(),
    }).reset_index().rename(columns={key: "group"})
    return out.sort_values("net_change_ha").reset_index(drop=True)


def run(cfg, engine: str | None = None) -> dict:
    processed, interim = cfg.path("processed"), cfg.path("interim")
    ly = pd.read_parquet(processed / "lake_year.parquet")
    attrs = pd.read_csv(interim / "lakes_attrs.csv")
    A = cfg.get("analysis")
    engine = engine or A["engine"]
    wide = wide_water_pct(ly)
    n_boot = int(A["bootstrap"]["n"]) if A["bootstrap"]["enabled"] else 0
    seed = int(A["bootstrap"]["seed"])
    min_years, min_peak = int(A["min_usable_years"]), float(A["min_peak_water_share"]) * 100.0

    with timed(f"per-lake trend statistics ({engine} engine, {n_boot} bootstrap draws per lake)"):
        if engine == "spark":
            from lakewatch.spark_jobs.trend_job import run_spark
            tr = run_spark(cfg, wide, min_years, min_peak, n_boot, seed)
        else:
            tr = trend_table(wide, min_years, min_peak, n_boot, seed)
    tr["q_mk"] = bh_qvalues(tr["p_mk"].to_numpy())
    tr["q_mmk"] = bh_qvalues(tr["p_mmk"].to_numpy())

    table_w, wsum = window_changes(ly, attrs, A["windows"], float(A["min_peak_water_share"]), float(A["loss_threshold_points"]))
    first = table_w[table_w["window"] == 1][["lake_id", "early", "late", "change_pp", "net_ha"]].rename(
        columns={"early": "early_share", "late": "late_share", "net_ha": "change_ha"}) if len(table_w) else pd.DataFrame(columns=["lake_id"])
    base = attrs[["lake_id", "name", "valley", "custodian", "ward", "ward_no", "lon", "lat", "dist_centre_km", "n_pix", "area_ha"]].copy()
    usable_counts = ly[ly["usable"]].groupby("lake_id").size().rename("usable_years")
    peak = ly[ly["usable"]].groupby("lake_id")["water_share"].max().rename("peak_share")
    base = base.merge(usable_counts, on="lake_id", how="left").merge(peak, on="lake_id", how="left")
    base["usable_years"] = base["usable_years"].fillna(0).astype(int)
    out = base.merge(tr, on="lake_id", how="left").merge(first, on="lake_id", how="left")
    out["tested"] = out["slope_pp_yr"].notna()
    alpha = float(A["alpha"])
    # A significant test with a Theil-Sen slope of exactly 0 (common for small, mostly dry lakes) is "none",
    # not "increase": same rule as stats/sensitivity.py and the poster.
    def _direction(sig):
        s = out["slope_pp_yr"]
        return np.select([out["tested"] & sig & (s < 0), out["tested"] & sig & (s > 0), out["tested"]], ["decline", "increase", "none"], "not tested")
    out["direction"] = _direction(out["p_mk"] < alpha)
    out["direction_fdr"] = _direction(out["q_mk"] < alpha)
    out["persistent_loss"] = out["lake_id"].isin(wsum["persistent_loss_ids"])
    out["status"] = np.select([out["tested"], out["usable_years"] == 0, out["peak_share"].fillna(0) < float(A["min_peak_water_share"]), out["usable_years"] < min_years],
                              ["tested", "no usable data", "never held water", "too few usable years"], "other")

    ra, rsrc = rain_mod.adjust_all(wide, out.loc[out["tested"], "lake_id"], rain_mod.load_rainfall(cfg))
    if len(ra):
        out = out.merge(ra, on="lake_id", how="left")
    out["rain_adjust_source"] = rsrc

    out.to_parquet(processed / "lake_trends.parquet", index=False)
    out.drop(columns=[c for c in ("lon", "lat") if False]).to_csv(processed / "lake_trends.csv", index=False)
    table_w.to_parquet(processed / "window_changes.parquet", index=False)
    cp = out[out["tested"]][["lake_id", "name", "area_ha", "cp_year", "cp_p", "step_before", "step_after"]].dropna(subset=["cp_year"])
    cp.to_csv(processed / "changepoints.csv", index=False)

    tested = out[out["tested"]]
    for key, fname in (("valley", "ledger_valley.csv"), ("custodian", "ledger_custodian.csv"), ("ward", "ledger_ward.csv")):
        sub = out[out["change_ha"].notna() & out[key].ne("unknown")]
        if len(sub):
            _ledger(sub, key).to_csv(processed / fname, index=False)

    city = pd.read_parquet(processed / "city_yearly.parquet")
    good = json.loads((processed / "study_years.json").read_text())["good_years"]
    c = city[city["year"].isin(good)]
    per = (lambda a, b: c[c["year"].between(a, b)])
    e0, e1, l0, l1 = A["windows"][0]
    summary = {
        "lake_outlines": int(len(attrs)), "lakes_with_usable_data": int(ly[ly["usable"]]["lake_id"].nunique()),
        "lakes_never_held_water": int((ly[ly["usable"]].groupby("lake_id")["water_share"].max() == 0).sum()),
        "lakes_trend_tested": int(len(tested)),
        "significant_decline": int((tested["direction"] == "decline").sum()), "significant_increase": int((tested["direction"] == "increase").sum()),
        "no_clear_trend": int((tested["direction"] == "none").sum()),
        "significant_decline_fdr": int((tested["direction_fdr"] == "decline").sum()), "significant_increase_fdr": int((tested["direction_fdr"] == "increase").sum()),
        "expected_false_positives_at_alpha": round(len(tested) * alpha, 1),
        "persistent_loss_lakes": int(wsum["persistent_loss_count"]), "window_labels": wsum["windows"],
        "window_net_change_ha": wsum["net_change_ha"], "window_lost_gt_threshold": wsum["lost_gt_threshold"],
        "perm_water_km2_early": round(float(per(e0, e1)["perm_km2"].mean()), 2) if len(c) else None,
        "perm_water_km2_late": round(float(per(l0, l1)["perm_km2"].mean()), 2) if len(c) else None,
        "tot_water_km2_early": round(float(per(e0, e1)["tot_km2"].mean()), 2) if len(c) else None,
        "tot_water_km2_late": round(float(per(l0, l1)["tot_km2"].mean()), 2) if len(c) else None,
        "study_years": [min(good), max(good)] if good else None, "n_study_years": len(good), "rain_adjust_source": rsrc,
    }
    run = interim.parent / "logs" / "aggregate_run.json"
    agg = cfg.path("logs") / "aggregate_run.json"
    if agg.exists():
        summary["pixel_year_rows"] = json.loads(agg.read_text()).get("pixel_year_rows")
    (processed / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    log.info("trends: %d tested | decline %d | increase %d | none %d | persistent loss %d", summary["lakes_trend_tested"],
             summary["significant_decline"], summary["significant_increase"], summary["no_clear_trend"], summary["persistent_loss_lakes"])
    return summary
