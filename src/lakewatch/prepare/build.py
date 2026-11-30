"""Stage "prepare": turn raw tiles + lake outlines into the L1 / L2 data (see docs/METHODS.md).

L1: lake_raster.npy (which lake each 30 m pixel belongs to), classes/{year}.npy (clipped class maps), window.json
L2: pixels/year=YYYY/part-0.parquet  one row per pixel per year: row, col, lake_id, cls  (cls: 0 none/outside, 1 not water, 2 seasonal, 3 permanent)
Parquet is written with pyarrow (not Spark) so the pipeline never needs Hadoop/winutils on Windows.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import rasterio
from rasterio.features import rasterize

from lakewatch.geo import find_year_files, utm_epsg, window_for_bbox
from lakewatch.ingest.lakes import load_lakes
from lakewatch.log import get_logger, timed, write_runlog

log = get_logger()


def build_lake_raster(lakes, transform, shape, centre) -> np.ndarray:
    """Burn lake ids onto the grid. Big lakes first so small lakes inside/next to them keep their own id."""
    areas = lakes.to_crs(utm_epsg(*centre)).geometry.area.to_numpy()
    order = np.argsort(-np.nan_to_num(areas))
    shapes = []
    for i in order:
        g = lakes.geometry.iloc[i]
        if g is not None and not g.is_empty:
            shapes.append((g, int(lakes["lake_id"].iloc[i])))
    return rasterize(shapes, out_shape=shape, transform=transform, fill=0, dtype="int16")


def run(cfg) -> dict:
    raw = cfg.path("raw_jrc")
    interim = cfg.path("interim")
    files = find_year_files(raw)
    y0, y1 = cfg.get("jrc.years")
    years = [y for y in sorted(files) if int(y0) <= y <= int(y1)]
    if not years:
        raise FileNotFoundError(f"No yearlyClassification*.tif files in {raw}. Run: lakewatch download")
    lakes = load_lakes(cfg)

    with rasterio.open(files[years[0]]) as src:
        win = window_for_bbox(src, cfg.bbox)
        transform = src.window_transform(win)
        H, W = int(win.height), int(win.width)
        crs = str(src.crs)
    log.info("window: %d rows x %d cols = %s pixels per year", H, W, f"{H * W:,}")

    lake_r = build_lake_raster(lakes, transform, (H, W), cfg.get("study_area.city_centre"))
    np.save(interim / "lake_raster.npy", lake_r)
    counts = np.bincount(lake_r.ravel(), minlength=len(lakes) + 1)
    attrs = lakes.drop(columns="geometry").copy()
    attrs["n_pix"] = counts[attrs["lake_id"].to_numpy()]
    attrs["area_ha"] = attrs["n_pix"] * float(cfg.get("analysis.pixel_area_m2")) / 10000.0
    attrs.to_csv(interim / "lakes_attrs.csv", index=False)
    log.info("lakes with at least one pixel: %d of %d", int((attrs["n_pix"] > 0).sum()), len(attrs))

    cls_dir, px_dir = interim / "classes", interim / "pixels"
    for d in (cls_dir, px_dir):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    rr, cc = np.indices((H, W))
    rr, cc, lk = rr.ravel().astype("int16"), cc.ravel().astype("int16"), lake_r.ravel()
    scope = str(cfg.get("l2.scope", "all"))
    total_rows = 0
    with timed("write L1 class maps and L2 pixel-year table"):
        for y in years:
            with rasterio.open(files[y]) as src:
                arr = src.read(1, window=win)
            if arr.shape != (H, W):
                raise ValueError(f"{y}: window shape {arr.shape} differs from {(H, W)}")
            arr = arr.astype("int8")
            np.save(cls_dir / f"{y}.npy", arr)
            flat = arr.ravel()
            keep = np.ones(flat.size, bool) if scope == "all" else (lk > 0)
            table = pa.table({"row": rr[keep], "col": cc[keep], "lake_id": lk[keep], "cls": flat[keep]})
            part = px_dir / f"year={y}"
            part.mkdir()
            pq.write_table(table, part / "part-0.parquet", compression="snappy")
            total_rows += int(keep.sum())
    meta = {"bbox": cfg.bbox, "shape": [H, W], "crs": crs, "transform": list(transform)[:6], "years": years,
            "pixel_area_m2": float(cfg.get("analysis.pixel_area_m2")), "l2_scope": scope, "l2_rows": total_rows,
            "lakes": int(len(lakes)), "lakes_with_pixels": int((attrs["n_pix"] > 0).sum())}
    (interim / "window.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    write_runlog(cfg.path("logs"), "prepare_run", meta)
    log.info("L2 pixel-year rows written: %s", f"{total_rows:,}")
    return meta
