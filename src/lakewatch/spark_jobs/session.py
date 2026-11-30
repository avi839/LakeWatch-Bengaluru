"""Create the local Spark session (laptop friendly; no cluster, no Hadoop install needed for reading Parquet)."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def get_spark(cfg, app_name: str = "lakewatch", master: str | None = None, shuffle_partitions: int | None = None):
    from pyspark.sql import SparkSession

    # Make Spark's Python workers use THIS Python and be able to import lakewatch.
    os.environ.setdefault("PYSPARK_PYTHON", sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", sys.executable)
    pkg_root = str(Path(__file__).resolve().parents[2])
    os.environ["PYTHONPATH"] = pkg_root + os.pathsep + os.environ.get("PYTHONPATH", "")
    tmp = cfg.path("interim") / "spark_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    b = (SparkSession.builder.appName(app_name)
         .master(master or cfg.get("spark.master", "local[*]"))
         .config("spark.driver.memory", str(cfg.get("spark.driver_memory", "4g")))
         .config("spark.sql.shuffle.partitions", str(shuffle_partitions or cfg.get("spark.shuffle_partitions", 32)))
         .config("spark.sql.ansi.enabled", "false")                       # Spark 4 turns ANSI on; keep Spark 3 behaviour
         .config("spark.ui.enabled", str(bool(cfg.get("spark.ui_enabled", False))).lower())
         .config("spark.driver.host", "127.0.0.1")                         # avoids VPN / hostname problems on laptops
         .config("spark.driver.bindAddress", "127.0.0.1")
         .config("spark.local.dir", str(tmp))
         .config("spark.sql.execution.arrow.pyspark.enabled", "true")
         .config("spark.sql.session.timeZone", "UTC")
         .config("spark.sql.adaptive.enabled", "true"))
    spark = b.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark
