"""Sensitivity analysis: how much do the headline counts change when analysis choices change?"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from lakewatch.log import get_logger, timed
from lakewatch.prepare.build import build_lake_raster
from lakewatch.ingest.lakes import read_clean_lakes
from lakewatch.stats.aggregate_numpy import aggregate_numpy
from lakewatch.stats.lakeyear import finalize
from lakewatch.stats.trends import trend_table, wide_water_pct
from lakewatch.stats.windows import window_changes

import warnings
warnings.filterwarnings("ignore", message="Geometry is in a geographic CRS")
log = get_logger()


def _evaluate(raw: pd.DataFrame, good, A: dict, pix_area: float, min_pixels: int, max_missing: float, column: str) -> dict:
    ly = finalize(raw, good, min_pixels, max_missing)
    wide = wide_water_pct(ly, column)
    tt = trend_table(wide, int(A["min_usable_years"]), float(A["min_peak_water_share"]) * 100.0, 0, 0, False)
    n_pix = raw.groupby("lake_id")["n_pix"].first()
    attrs = pd.DataFrame({"lake_id": n_pix.index, "area_ha": n_pix.to_numpy() * pix_area / 10000.0})
    ly_ws = ly.copy()
    if column == "perm_share":
        ly_ws["water_share"] = ly_ws["perm_share"]
    _, ws = window_changes(ly_ws, attrs, A["windows"], float(A["min_peak_water_share"]), float(A["loss_threshold_points"]))
    alpha = float(A["alpha"])
    sig = tt["p_mk"] < alpha if len(tt) else pd.Series(dtype=bool)
    return {"lakes_tested": int(len(tt)), "sig_decline": int((sig & (tt["slope_pp_yr"] < 0)).sum()) if len(tt) else 0,
            "sig_increase": int((sig & (tt["slope_pp_yr"] > 0)).sum()) if len(tt) else 0,
            "persistent_loss": int(ws["persistent_loss_count"]), "net_change_ha_window1": ws["net_change_ha"][0] if ws["net_change_ha"] else None}


def run(cfg) -> pd.DataFrame:
    interim, processed = cfg.path("interim"), cfg.path("processed")
    meta = json.loads((interim / "window.json").read_text())
    good = json.loads((processed / "study_years.json").read_text())["good_years"]
    classes = {y: np.load(interim / "classes" / f"{y}.npy") for y in meta["years"]}
    lake_r = np.load(interim / "lake_raster.npy")
    A = cfg.get("analysis")
    pix_area = float(A["pixel_area_m2"])
    base_px, base_miss = int(A["min_lake_pixels"]), float(A["max_missing_fraction"])
    px_deg = float(cfg.get("grid.pixel_size_deg"))
    lakes = read_clean_lakes(cfg)
    transform = rasterio_transform(meta)
    rows = []
    with timed("sensitivity runs"):
        raw0 = aggregate_numpy(classes, lake_r)
        for name, mp, mm, col in [("baseline", base_px, base_miss, "water_share"), ("permanent water only", base_px, base_miss, "perm_share"),
                                  ("min 30 pixels per lake", 30, base_miss, "water_share"), ("min 50 pixels per lake", 50, base_miss, "water_share"),
                                  ("max 10% missing", base_px, 0.1, "water_share"), ("max 30% missing", base_px, 0.3, "water_share")]:
            rows.append({"variant": name, **_evaluate(raw0, good, A, pix_area, mp, mm, col)})
        for name, d in (("outline shrunk by 1 pixel", -px_deg), ("outline grown by 1 pixel", px_deg)):
            g = lakes.copy()
            g["geometry"] = g.geometry.buffer(d)
            g = g[~g.geometry.is_empty]
            lr = build_lake_raster(g, transform, lake_r.shape, cfg.get("study_area.city_centre"))
            rows.append({"variant": name, **_evaluate(aggregate_numpy(classes, lr), good, A, pix_area, base_px, base_miss, "water_share")})
    out = pd.DataFrame(rows)
    out.to_csv(processed / "sensitivity.csv", index=False)
    log.info("sensitivity:\n%s", out.to_string(index=False))
    return out


def rasterio_transform(meta: dict):
    from affine import Affine
    return Affine(*meta["transform"])
