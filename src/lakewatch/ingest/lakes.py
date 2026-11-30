"""Load and clean the lake outlines (ATREE-CSEI map via OpenCity, or any polygon file with a name column)."""
from __future__ import annotations

import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from lakewatch.geo import haversine_km
from lakewatch.log import get_logger

log = get_logger()
EXTS = (".kml", ".kmz", ".geojson", ".json", ".gpkg", ".shp")


def find_lake_file(cfg) -> Path:
    given = cfg.get("lakes.file", "auto")
    if given and given != "auto":
        p = cfg.resolve(given)
        if not p.exists():
            raise FileNotFoundError(f"lakes.file points to a missing file: {p}")
        return p
    folder = cfg.path("raw_lakes")
    for ext in EXTS:
        hits = sorted(folder.glob(f"*{ext}"))
        if hits:
            return hits[0]
    raise FileNotFoundError(f"No lake outline file found in {folder}. Copy your lakes .kml/.kmz/.geojson file there.")


def _read(path: Path, workdir: Path) -> gpd.GeoDataFrame:
    if path.suffix.lower() == ".kmz":
        out = workdir / "_kmz"
        out.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(path) as zf:
            zf.extractall(out)
        kmls = sorted(out.rglob("*.kml"))
        if not kmls:
            raise ValueError(f"No .kml inside {path}")
        path = kmls[0]
    return gpd.read_file(path)


def load_lakes(cfg, save: bool = True) -> gpd.GeoDataFrame:
    """Clean lake table: lake_id (1..N in file order), name, valley, custodian, ward, ward_no, lon, lat, dist_centre_km.

    Councillor names and phone numbers in the source file are NOT carried over (privacy).
    Lake ids follow the file order, so the same file always gives the same ids.
    """
    path = find_lake_file(cfg)
    gdf = _read(path, cfg.path("interim"))
    if gdf.crs is None:
        gdf = gdf.set_crs(4326)
    gdf = gdf.to_crs(4326).reset_index(drop=True)
    geoms = shapely.force_2d(gdf.geometry.to_numpy())
    fixed = [(g if (g is None or g.is_valid) else g.buffer(0)) for g in geoms]
    geom_series = gpd.GeoSeries(fixed, index=gdf.index, crs=4326)

    def col(key: str, default: str = ""):
        f = cfg.get(f"lakes.{key}")
        s = gdf[f].astype(str).str.strip() if f in gdf.columns else pd.Series(default, index=gdf.index)
        return s.replace({"None": default, "nan": default})

    out = gpd.GeoDataFrame({
        "lake_id": np.arange(1, len(gdf) + 1, dtype="int32"),
        "name": col("name_field", ""),
        "valley": col("valley_field", "unknown").replace({"": "unknown"}),
        "custodian": col("custodian_field", "unknown").replace({"": "unknown"}),
        "ward": col("ward_field", "unknown").replace({"": "unknown"}),
        "ward_no": col("ward_no_field", ""),
    }, geometry=geom_series, crs=4326)
    sa = cfg.get("lakes.source_area_field")
    out["source_area_m2"] = pd.to_numeric(gdf[sa], errors="coerce") if sa in gdf.columns else np.nan
    blank = out["name"].eq("")
    out.loc[blank, "name"] = "Lake " + out.loc[blank, "lake_id"].astype(str)

    pts = out.geometry.representative_point()
    out["lon"] = pts.x.round(6)
    out["lat"] = pts.y.round(6)
    clon, clat = cfg.get("study_area.city_centre")
    out["dist_centre_km"] = np.round(haversine_km(out["lon"].to_numpy(), out["lat"].to_numpy(), clon, clat), 3)
    log.info("lakes: %d polygons loaded from %s", len(out), path.name)
    if save:
        d = cfg.path("interim")
        out.to_file(d / "lakes_clean.geojson", driver="GeoJSON")
        out.drop(columns="geometry").to_csv(d / "lakes_attrs.csv", index=False)
    return out


def read_clean_lakes(cfg) -> gpd.GeoDataFrame:
    p = cfg.path("interim") / "lakes_clean.geojson"
    if not p.exists():
        return load_lakes(cfg)
    return gpd.read_file(p)
