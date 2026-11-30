"""Spark job: L2 pixel-year table -> L3 lake-year time series + city-wide yearly totals.

This is the "big data" step. Spark scans every pixel of every year (136.8 M rows for the real Bengaluru data),
works out which pixels ever held water, and aggregates per lake per year. Only the small result is collected.
"""
from __future__ import annotations

import json
import time

import pandas as pd

from lakewatch.log import get_logger, write_runlog
from lakewatch.spark_jobs.session import get_spark
from lakewatch.stats.lakeyear import finalize, good_years_from_city

log = get_logger()


def run(cfg) -> dict:
    from pyspark.sql import functions as F

    interim, processed = cfg.path("interim"), cfg.path("processed")
    pixels = interim / "pixels"
    if not pixels.exists():
        raise FileNotFoundError("No L2 pixel table. Run: lakewatch prepare")
    t0 = time.perf_counter()
    spark = get_spark(cfg, "lakewatch-aggregate")
    px = spark.read.parquet(pixels.as_posix())

    def cnt(v):
        return F.sum((F.col("cls") == v).cast("int"))

    # 1) whole-window yearly totals: scans EVERY pixel of every year
    city = (px.groupBy("year").agg(F.count("*").alias("n"), cnt(0).alias("nodata"), cnt(2).alias("seasonal"), cnt(3).alias("permanent"))
              .orderBy("year").toPandas())
    total_rows = int(city["n"].sum())
    pix_area = float(cfg.get("analysis.pixel_area_m2"))
    city["valid_pct"] = 100.0 * (1.0 - city["nodata"] / city["n"])
    city["perm_km2"] = city["permanent"] * pix_area / 1e6
    city["seas_km2"] = city["seasonal"] * pix_area / 1e6
    city["tot_km2"] = city["perm_km2"] + city["seas_km2"]
    good = good_years_from_city(city, float(cfg.get("analysis.min_valid_pct_city")), cfg.get("analysis.study_years"))
    log.info("pixel-year rows scanned: %s | years with data: %s-%s (%d)", f"{total_rows:,}", good[0] if good else "-", good[-1] if good else "-", len(good))

    # 2) per-lake counts. A pixel that never held water in any year is land; a 0 on a pixel that DID hold water in other years is "no observation".
    lpx = px.filter(F.col("lake_id") > 0)
    ever = lpx.groupBy("row", "col").agg(F.max("cls").alias("mx"))
    ly = (lpx.join(ever, ["row", "col"]).groupBy("lake_id", "year")
             .agg(F.count("*").alias("n_pix"),
                  F.sum(F.col("cls").isin(2, 3).cast("int")).alias("water"),
                  cnt(2).alias("seasonal"), cnt(3).alias("permanent"),
                  F.sum(((F.col("cls") == 0) & (F.col("mx") > 0)).cast("int")).alias("missing"),
                  F.sum((F.col("mx") > 0).cast("int")).alias("ever_n"))
             .toPandas())
    spark_version = spark.version
    spark.stop()

    for c in ("lake_id", "year", "n_pix", "water", "seasonal", "permanent", "missing", "ever_n"):
        ly[c] = ly[c].astype("int64")
    ly = finalize(ly, good, int(cfg.get("analysis.min_lake_pixels")), float(cfg.get("analysis.max_missing_fraction")))
    ly.to_parquet(processed / "lake_year.parquet", index=False)
    city.to_parquet(processed / "city_yearly.parquet", index=False)
    (processed / "study_years.json").write_text(json.dumps({"good_years": good}), encoding="utf-8")
    info = {"engine": "spark", "spark_version": spark_version, "master": cfg.get("spark.master"), "pixel_year_rows": total_rows,
            "years_with_data": good, "lake_year_rows": int(len(ly)), "seconds": round(time.perf_counter() - t0, 2)}
    write_runlog(cfg.path("logs"), "aggregate_run", info)
    log.info("aggregate done: %s lake-year rows in %.1f s", f"{len(ly):,}", info["seconds"])
    return info
