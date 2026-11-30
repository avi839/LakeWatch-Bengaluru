"""Benchmark: the same lake-year aggregation with NumPy, pandas, (DuckDB) and Spark on growing data volumes. Honest crossover analysis."""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from lakewatch.log import get_logger

log = get_logger()


def _years(cfg, n):
    meta = json.loads((cfg.path("interim") / "window.json").read_text())
    ys = meta["years"]
    return ys[len(ys) - n:] if n < len(ys) else ys


def _numpy(cfg, ys):
    from lakewatch.stats.aggregate_numpy import aggregate_numpy
    interim = cfg.path("interim")
    classes = {y: np.load(interim / "classes" / f"{y}.npy") for y in ys}
    aggregate_numpy(classes, np.load(interim / "lake_raster.npy"))


def _pandas(cfg, ys):
    px = cfg.path("interim") / "pixels"
    parts = [pd.read_parquet(px / f"year={y}" / "part-0.parquet").assign(year=y) for y in ys]
    df = pd.concat(parts, ignore_index=True)
    df.groupby("year")["cls"].agg(["size", lambda s: (s == 0).sum()])
    lp = df[df["lake_id"] > 0]
    ever = lp.groupby(["row", "col"])["cls"].max().rename("mx").reset_index()
    j = lp.merge(ever, on=["row", "col"])
    j.assign(w=j["cls"].isin([2, 3])).groupby(["lake_id", "year"])["w"].sum()


def _duckdb(cfg, ys):
    import duckdb
    px = (cfg.path("interim") / "pixels").as_posix()
    con = duckdb.connect()
    lst = ",".join(str(y) for y in ys)
    con.execute(f"create view p as select * from read_parquet('{px}/*/*.parquet', hive_partitioning=1) where year in ({lst})")
    con.execute("select year, count(*), sum(case when cls=0 then 1 else 0 end) from p group by year").fetchall()
    con.execute("""with l as (select * from p where lake_id>0), e as (select row, col, max(cls) mx from l group by row, col)
                   select l.lake_id, l.year, count(*), sum(case when l.cls in (2,3) then 1 else 0 end) from l join e using(row,col) group by 1,2""").fetchall()


def _spark(cfg, ys, master):
    from pyspark.sql import functions as F
    from lakewatch.spark_jobs.session import get_spark
    spark = get_spark(cfg, "lakewatch-bench", master=master)
    try:
        px = spark.read.parquet((cfg.path("interim") / "pixels").as_posix()).filter(F.col("year").isin(ys))
        px.groupBy("year").agg(F.count("*"), F.sum((F.col("cls") == 0).cast("int"))).collect()
        lp = px.filter(F.col("lake_id") > 0)
        ever = lp.groupBy("row", "col").agg(F.max("cls").alias("mx"))
        lp.join(ever, ["row", "col"]).groupBy("lake_id", "year").agg(F.count("*"), F.sum(F.col("cls").isin(2, 3).cast("int"))).collect()
    finally:
        spark.stop()


def run(cfg) -> pd.DataFrame:
    meta = json.loads((cfg.path("interim") / "window.json").read_text())
    H, W = meta["shape"]
    n_all = len(meta["years"])
    sizes = sorted({max(2, n_all // 8), max(3, n_all // 4), max(4, n_all // 2), n_all})
    engines = [("numpy", _numpy), ("pandas", _pandas), ("spark local[1]", lambda c, y: _spark(c, y, "local[1]")), ("spark local[*]", lambda c, y: _spark(c, y, "local[*]"))]
    try:
        import duckdb  # noqa: F401
        engines.insert(2, ("duckdb", _duckdb))
    except ImportError:
        log.info("duckdb not installed (pip install duckdb) - skipping that engine")
    rows = []
    for n in sizes:
        ys = _years(cfg, n)
        scanned = n * H * W if meta["l2_scope"] == "all" else None
        for name, fn in engines:
            t0 = time.perf_counter()
            try:
                fn(cfg, ys)
                sec = round(time.perf_counter() - t0, 2)
            except MemoryError:
                sec = np.nan
            rows.append({"engine": name, "years": n, "pixel_year_rows": scanned, "seconds": sec})
            log.info("benchmark %-16s %2d years: %s s", name, n, sec)
    out = pd.DataFrame(rows)
    out.to_csv(cfg.path("processed") / "benchmark_results.csv", index=False)
    return out
