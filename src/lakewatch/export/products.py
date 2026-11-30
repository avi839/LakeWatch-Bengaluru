"""Stage "export": API-ready files (lakes GeoJSON with trends, time series JSON, raster-layer info)."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from lakewatch.ingest.lakes import read_clean_lakes
from lakewatch.log import get_logger

log = get_logger()


def _clean(v):
    if isinstance(v, (np.floating, float)):
        return None if not np.isfinite(v) else round(float(v), 5)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def run(cfg) -> dict:
    processed, interim = cfg.path("processed"), cfg.path("interim")
    tr = pd.read_parquet(processed / "lake_trends.parquet")
    ly = pd.read_parquet(processed / "lake_year.parquet")
    lakes = read_clean_lakes(cfg)[["lake_id", "geometry"]]
    keep = [c for c in tr.columns if c not in ("lon", "lat")] + ["lon", "lat"]
    merged = lakes.merge(tr[keep].drop_duplicates("lake_id"), on="lake_id", how="left")
    feats = []
    for _, r in merged.iterrows():
        props = {c: _clean(r[c]) for c in merged.columns if c != "geometry"}
        feats.append({"type": "Feature", "geometry": json.loads(json.dumps(r.geometry.__geo_interface__)), "properties": props})
    (processed / "lakes_trends.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")

    ts = {}
    for lid, g in ly.groupby("lake_id"):
        g = g.sort_values("year")
        ts[int(lid)] = {"years": g["year"].astype(int).tolist(), "water_pct": [round(v * 100, 3) for v in g["water_share"]],
                        "permanent_pct": [round(v * 100, 3) for v in g["perm_share"]], "usable": g["usable"].astype(bool).tolist()}
    (processed / "timeseries.json").write_text(json.dumps(ts), encoding="utf-8")

    meta = json.loads((interim / "window.json").read_text())
    from affine import Affine
    t = Affine(*meta["transform"])
    H, W = meta["shape"]
    west, north, east, south = t.c, t.f, t.c + t.a * W, t.f + t.e * H
    info = {"bounds": {"west": west, "south": south, "east": east, "north": north}, "shape": [H, W], "years": meta["years"],
            "classes": {"0": "no data or outside the ever-wet area", "1": "not water", "2": "seasonal water", "3": "permanent water"}}
    (processed / "layers_info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    log.info("export: %d lakes, %d time series, layer bounds %s", len(feats), len(ts), [round(v, 4) for v in (west, south, east, north)])
    return {"lakes": len(feats), "timeseries": len(ts)}
