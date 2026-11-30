"""Synthetic demo data with KNOWN answers: JRC-style yearly tiles + lake outlines + rainfall. Lets you test the whole pipeline with no downloads.

Each demo lake has a known behaviour (decline, increase, stable, collapse in 2008, never wet), a shared rainfall effect (1991 is very dry),
and the 1984-1987 maps are empty, exactly like the real Bengaluru data.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin
from shapely import affinity
from shapely.geometry import Point, mapping

PIX = 0.00025
TILE_W, TILE_N, TILE_PX = 77.30, 13.25, 1000          # demo tile: 1000 x 1000 pixels, top-left corner
PROFILES = ["decline", "decline", "increase", "stable", "collapse", "dry", "stable", "decline",
            "increase", "stable", "decline", "stable", "increase", "collapse", "stable", "decline"]


def _extent(profile: str, y: int) -> float:
    t = (y - 1988) / 33.0
    return {"decline": 0.95 - 0.6 * t, "increase": 0.25 + 0.6 * t, "stable": 0.6, "collapse": 0.85 if y < 2008 else 0.2, "dry": 0.0}[profile]


def make_demo(cfg, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    raw, lakes_dir, ext_dir = cfg.path("raw_jrc"), cfg.path("raw_lakes"), cfg.path("external")
    years = list(range(1984, 2022))
    z = {y: float(v) for y, v in zip(range(1988, 2022), rng.normal(0, 1, 34))}
    z[1991] = -2.2
    cols = np.arange(TILE_PX)
    X = TILE_W + (cols[None, :] + 0.5) * PIX + np.zeros((TILE_PX, 1))
    Yg = TILE_N - (cols[:, None] + 0.5) * PIX + np.zeros((1, TILE_PX))

    feats, truth, specs = [], [], []
    names_v = ["Hebbal valley", "Vrishabhavathi valley"]
    for i, prof in enumerate(PROFILES):
        gi, gj = divmod(i, 4)
        cx = 77.32 + (gj + 0.5) * 0.05 + rng.uniform(-0.008, 0.008)
        cy = 13.22 - (gi + 0.5) * 0.05 + rng.uniform(-0.008, 0.008)
        rx, ry = rng.uniform(8, 42) * PIX, rng.uniform(8, 42) * PIX
        poly = affinity.scale(Point(cx, cy).buffer(1.0, 32), rx, ry)
        name = f"Demo {prof.title()} Kere {i + 1:02d}"
        feats.append({"type": "Feature", "geometry": mapping(poly), "properties": {
            "Name": name, "Valley": names_v[i % 2], "Custodian": ["BBMP", "BDA", "KLCDA"][i % 3],
            "Ward_Name": f"Ward {i % 5 + 1}", "Ward_Numbe": str(i % 5 + 1), "Aream3": round(float(np.pi * rx * ry * 111320 ** 2 * 0.975), 1)}})
        specs.append((cx, cy, rx, ry, prof))
        truth.append({"lake_id": i + 1, "name": name, "profile": prof,
                      "expected": {"decline": "decline", "collapse": "decline", "increase": "increase", "stable": "none", "dry": "not tested"}[prof]})

    stack = {}
    for y in years:
        arr = np.zeros((TILE_PX, TILE_PX), dtype="uint8")
        if y >= 1988:
            for (cx, cy, rx, ry, prof), k in zip(specs, range(len(specs))):
                r = np.sqrt(((X - cx) / rx) ** 2 + ((Yg - cy) / ry) ** 2)
                inside = r < 1.0
                ext = float(np.clip(_extent(prof, y) * (1 + 0.2 * z[y]) + rng.normal(0, 0.02), 0, 1))
                jitter = np.random.default_rng(1000 + k).normal(0, 0.05, r.shape)
                wet = inside & ((r + jitter) < ext)
                arr[wet & ((r + jitter) < 0.6 * ext)] = 3
                arr[wet & ~((r + jitter) < 0.6 * ext)] = 2
        stack[y] = arr
    ever = np.zeros((TILE_PX, TILE_PX), bool)
    for y in years:
        ever |= (stack[y] >= 2)
    for y in years:
        arr = stack[y]
        if y >= 1988:
            arr[(arr == 0) & ever] = 1                      # not water, but inside the ever-wet extent
        if y == 1995:                                       # a patch of "no observation" inside lake 3
            cx, cy, rx, ry, _ = specs[2]
            patch = (np.abs(X - cx) < rx * 0.7) & (np.abs(Yg - cy) < ry * 0.7)
            arr[patch & ever] = 0
        profile = {"driver": "GTiff", "height": TILE_PX, "width": TILE_PX, "count": 1, "dtype": "uint8", "crs": "EPSG:4326",
                   "transform": from_origin(TILE_W, TILE_N, PIX, PIX), "compress": "deflate"}
        sep = "_" if y == 2021 else "-"
        with rasterio.open(raw / f"yearlyClassification{y}{sep}demo.tif", "w", **profile) as dst:
            dst.write(arr, 1)
    (lakes_dir / "demo_lakes.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    pd.DataFrame({"year": list(z), "rain_mm": [round(900 + 150 * v, 1) for v in z.values()]}).to_csv(ext_dir / "rainfall.csv", index=False)
    t = pd.DataFrame(truth)
    t.to_csv(ext_dir / "synthetic_truth.csv", index=False)
    return t
