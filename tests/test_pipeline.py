import json

import numpy as np
import pandas as pd

from lakewatch.stats.aggregate_numpy import aggregate_numpy
from lakewatch.stats.lakeyear import finalize
from lakewatch.stats.trends import trend_table, wide_water_pct


def test_empty_early_years_are_detected(demo_cfg):
    good = json.loads((demo_cfg.path("processed") / "study_years.json").read_text())["good_years"]
    assert min(good) == 1988 and max(good) == 2021 and len(good) == 34


def test_pixel_year_table_size(demo_cfg):
    meta = json.loads((demo_cfg.path("interim") / "window.json").read_text())
    H, W = meta["shape"]
    assert meta["l2_rows"] == H * W * 38
    log = json.loads((demo_cfg.path("logs") / "aggregate_run.json").read_text())
    assert log["pixel_year_rows"] == meta["l2_rows"]


def test_spark_matches_numpy(demo_cfg):
    interim, processed = demo_cfg.path("interim"), demo_cfg.path("processed")
    meta = json.loads((interim / "window.json").read_text())
    classes = {y: np.load(interim / "classes" / f"{y}.npy") for y in meta["years"]}
    good = json.loads((processed / "study_years.json").read_text())["good_years"]
    npy = finalize(aggregate_numpy(classes, np.load(interim / "lake_raster.npy")), good, 15, 0.2)
    spk = pd.read_parquet(processed / "lake_year.parquet")
    pd.testing.assert_frame_equal(npy.reset_index(drop=True), spk.reset_index(drop=True), check_dtype=False, check_exact=False, rtol=1e-9)


def test_recovers_the_known_truth(demo_cfg):
    tr = pd.read_parquet(demo_cfg.path("processed") / "lake_trends.parquet")
    truth = pd.read_csv(demo_cfg.path("external") / "synthetic_truth.csv")
    m = tr.merge(truth, on="lake_id")
    for _, r in m.iterrows():
        if r["expected"] == "not tested":
            assert not r["tested"], r["name"]
        else:
            assert r["direction"] == r["expected"], (r["name"], r["direction"], r["expected"])
    collapse = m[m["profile"] == "collapse"]
    assert (collapse["cp_year"].between(2007, 2009)).all()


def test_spark_and_pandas_trend_engines_agree(demo_cfg):
    ly = pd.read_parquet(demo_cfg.path("processed") / "lake_year.parquet")
    tr = pd.read_parquet(demo_cfg.path("processed") / "lake_trends.parquet")
    tt = trend_table(wide_water_pct(ly), 20, 5.0, 100, 42).set_index("lake_id")
    s = tr[tr["tested"]].set_index("lake_id")
    assert set(tt.index) == set(s.index)
    assert np.allclose(tt["slope_pp_yr"], s.loc[tt.index, "slope_pp_yr"], atol=1e-9)
    assert np.allclose(tt["boot_lo"], s.loc[tt.index, "boot_lo"], atol=1e-9)


def test_privacy_no_councillor_columns(demo_cfg):
    cols = set(pd.read_csv(demo_cfg.path("interim") / "lakes_attrs.csv").columns)
    assert not any("coun" in c.lower() or "contact" in c.lower() or "phone" in c.lower() for c in cols)


def test_sensitivity_baseline_matches_main_result(demo_cfg):
    sens = pd.read_csv(demo_cfg.path("processed") / "sensitivity.csv").set_index("variant")
    s = json.loads((demo_cfg.path("processed") / "summary.json").read_text())
    assert sens.loc["baseline", "sig_decline"] == s["significant_decline"]
    assert sens.loc["baseline", "sig_increase"] == s["significant_increase"]
    assert len(sens) == 8


def test_gallery_builds(demo_cfg):
    from lakewatch.viz import gallery
    r = gallery.run(demo_cfg)
    assert len(r["built"]) >= 15
