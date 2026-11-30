"""Per-lake statistics in parallel with Spark (groupBy(lake_id).applyInPandas). Same maths as the pandas engine."""
from __future__ import annotations

import numpy as np
import pandas as pd

from lakewatch.stats.trends import TREND_COLS, lake_trend

_LONG = {"n_years", "first_year", "last_year"}
SCHEMA = "lake_id long, " + ", ".join(f"{c} {'long' if c in _LONG else 'double'}" for c in TREND_COLS)


def _make_fn(n_boot: int, seed: int, with_cp: bool):
    def fn(pdf: pd.DataFrame) -> pd.DataFrame:
        lid = int(pdf["lake_id"].iloc[0])
        pdf = pdf.sort_values("year")
        r = lake_trend(pdf["year"].to_numpy(), pdf["pct"].to_numpy(), n_boot, seed + lid, with_cp)
        r["lake_id"] = lid
        for c in _LONG:
            r[c] = int(r[c]) if np.isfinite(r[c]) else 0
        return pd.DataFrame([r])[["lake_id"] + TREND_COLS]
    return fn


def run_spark(cfg, wide: pd.DataFrame, min_years: int, min_peak_pct: float, n_boot: int, seed: int) -> pd.DataFrame:
    from lakewatch.spark_jobs.session import get_spark

    keep = [lid for lid, row in wide.iterrows() if row.notna().sum() >= min_years and row.max() >= min_peak_pct]
    if not keep:
        return pd.DataFrame(columns=["lake_id"] + TREND_COLS)
    long = wide.loc[keep].stack().rename("pct").reset_index()
    long.columns = ["lake_id", "year", "pct"]
    long["lake_id"] = long["lake_id"].astype("int64")
    long["year"] = long["year"].astype("int64")
    spark = get_spark(cfg, "lakewatch-trends", shuffle_partitions=8)
    try:
        sdf = spark.createDataFrame(long).repartition(8, "lake_id")
        res = sdf.groupBy("lake_id").applyInPandas(_make_fn(n_boot, seed, True), schema=SCHEMA).toPandas()
    finally:
        spark.stop()
    return res.sort_values("lake_id").reset_index(drop=True)
