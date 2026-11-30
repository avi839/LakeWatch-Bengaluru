"""Near-real-time monitor: latest Sentinel-2 water per lake (MNDWI), from a free STAC catalogue (default: Element 84 Earth Search).

Needs internet and `pip install pystac-client`. NOTE: the pure functions here are unit-tested; the live STAC/COG reading could not be tested
offline when this project was written, so run `lakewatch monitor --dry-run` first and check the asset names in config/settings.yaml (monitor.assets).
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

from lakewatch.log import get_logger
from lakewatch.monitor.anomaly import baseline, classify

log = get_logger()
SCL_BAD = (0, 1, 3, 8, 9, 10, 11)       # no data, saturated, cloud shadow, cloud (medium/high), cirrus, snow


def mndwi(green: np.ndarray, swir: np.ndarray) -> np.ndarray:
    """Modified Normalised Difference Water Index = (green - swir) / (green + swir). Water is usually above 0."""
    g, s = green.astype("float32"), swir.astype("float32")
    den = g + s
    return np.where(den != 0, (g - s) / np.where(den == 0, 1, den), np.nan)


def water_counts(index: np.ndarray, valid: np.ndarray, lake_raster: np.ndarray, n_lakes: int, threshold: float = 0.0):
    """Per lake: (water pixels, valid pixels, total pixels) by one bincount each."""
    m = lake_raster > 0
    ids = lake_raster[m].astype(np.int64)
    v = valid[m]
    w = v & (index[m] > threshold)
    return (np.bincount(ids[w], minlength=n_lakes + 1), np.bincount(ids[v], minlength=n_lakes + 1), np.bincount(ids, minlength=n_lakes + 1))


def _scale_offset(asset) -> tuple[float, float]:
    try:
        b = asset.extra_fields["raster:bands"][0]
        return float(b.get("scale", 1e-4)), float(b.get("offset", 0.0))
    except Exception:
        return 1e-4, 0.0


def _process_item(item, lakes, cfg) -> list[dict]:
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.features import rasterize
    from rasterio.windows import from_bounds

    ma = cfg.get("monitor.assets")
    thr = float(cfg.get("monitor.mndwi_threshold"))
    with rasterio.open(item.assets[ma["green"]].href) as g_src:
        lk = lakes.to_crs(g_src.crs)
        b = lk.total_bounds
        win = from_bounds(b[0] - 100, b[1] - 100, b[2] + 100, b[3] + 100, transform=g_src.transform).round_offsets().round_lengths()
        win = win.intersection(rasterio.windows.Window(0, 0, g_src.width, g_src.height))
        shape = (int(win.height), int(win.width))
        tf = g_src.window_transform(win)
        green = g_src.read(1, window=win)
        gs, go = _scale_offset(item.assets[ma["green"]])

    from rasterio.transform import array_bounds
    west, south, east, north = array_bounds(shape[0], shape[1], tf)

    def read_like(key):
        """Read another band on the same ground footprint and resample it to the green grid (nearest neighbour)."""
        with rasterio.open(item.assets[key].href) as src:
            w = from_bounds(west, south, east, north, transform=src.transform)
            return src.read(1, window=w, out_shape=shape, resampling=Resampling.nearest, boundless=True, fill_value=0), _scale_offset(item.assets[key])

    swir, (ss, so) = read_like(ma["swir"])
    scl, _ = read_like(ma["scl"])
    green_r = green.astype("float32") * gs + go
    swir_r = swir.astype("float32") * ss + so
    idx = mndwi(green_r, swir_r)
    valid = ~np.isin(scl, SCL_BAD) & (green > 0)
    lr = rasterize([(g, int(i)) for g, i in zip(lk.geometry, lk["lake_id"]) if g is not None and not g.is_empty], out_shape=shape, transform=tf, fill=0, dtype="int32")
    w, v, t = water_counts(idx, valid, lr, int(lakes["lake_id"].max()), thr)
    px_ha = abs(tf.a * tf.e) / 10000.0
    when = item.datetime.date().isoformat()
    cloud = item.properties.get("eo:cloud_cover")
    return [{"scene_id": item.id, "date": when, "scene_cloud_pct": cloud, "lake_id": int(i), "water_ha": float(w[i] * px_ha), "valid_fraction": float(v[i] / t[i]),
             "total_pixels": int(t[i])} for i in range(1, len(t)) if t[i] > 0]


def run(cfg, dry_run: bool = False) -> pd.DataFrame | None:
    try:
        from pystac_client import Client
    except ImportError:
        raise SystemExit("Install the monitor extra first:  pip install pystac-client")
    from lakewatch.ingest.lakes import read_clean_lakes
    lakes = read_clean_lakes(cfg)
    mc = cfg.get("monitor")
    end = datetime.now(timezone.utc)
    start = end - timedelta(days=int(mc["days_back"]))
    b = lakes.total_bounds.tolist()
    client = Client.open(mc["stac_url"])
    search = client.search(collections=[mc["collection"]], bbox=b, datetime=f"{start:%Y-%m-%d}/{end:%Y-%m-%d}", query={"eo:cloud_cover": {"lt": mc["max_cloud_percent"]}})
    items = list(search.items())
    log.info("monitor: %d scenes found between %s and %s (cloud < %s%%)", len(items), start.date(), end.date(), mc["max_cloud_percent"])
    if dry_run:
        for it in items[:10]:
            log.info("  %s  %s  cloud=%s  assets=%s", it.id, it.datetime.date(), it.properties.get("eo:cloud_cover"), sorted(it.assets)[:8])
        return None
    rows = []
    for it in items:
        try:
            rows += _process_item(it, lakes, cfg)
        except Exception as exc:
            log.warning("scene %s skipped: %s", it.id, exc)
    p = cfg.path("processed")
    obs = pd.DataFrame(rows)
    if obs.empty:
        log.warning("no observations produced")
        return obs
    old = p / "monitoring_observations.parquet"
    if old.exists():
        obs = pd.concat([pd.read_parquet(old), obs]).drop_duplicates(["scene_id", "lake_id"])
    obs.to_parquet(old, index=False)
    ly = pd.read_parquet(p / "lake_year.parquet")
    attrs = pd.read_csv(cfg.path("interim") / "lakes_attrs.csv")
    base = baseline(ly, attrs).set_index("lake_id")
    good = obs[obs["valid_fraction"] >= float(mc["min_valid_fraction"])]
    latest = good.sort_values("date").groupby("lake_id").tail(3).groupby("lake_id").agg(latest_date=("date", "max"), water_ha=("water_ha", "median")).reset_index()
    latest = latest.merge(attrs[["lake_id", "name", "area_ha"]], on="lake_id").merge(base.reset_index(), on="lake_id", how="left")
    latest["status"] = [classify(r["water_ha"], r) if pd.notna(r["p05_ha"]) else "no baseline" for _, r in latest.iterrows()]
    latest["checked_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    latest.to_csv(p / "monitoring_status.csv", index=False)
    log.info("monitor: status for %d lakes -> %s", len(latest), p / "monitoring_status.csv")
    return latest
