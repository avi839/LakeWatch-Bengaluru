import numpy as np

from lakewatch.stats.changepoint import pettitt
from lakewatch.stats.fdr import bh_qvalues
from lakewatch.stats.trends import lake_trend


def test_bh_qvalues_known_example():
    q = bh_qvalues([0.01, 0.04, 0.03, 0.5])
    assert np.allclose(q, [0.04, 0.0533333, 0.0533333, 0.5], atol=1e-4)
    assert np.isnan(bh_qvalues([np.nan, 0.2])[0])


def test_trend_recovers_a_known_slope():
    years = np.arange(1988, 2022)
    y = 80 - 1.5 * (years - 1988) + np.random.default_rng(0).normal(0, 1, len(years))
    r = lake_trend(years, y, n_boot=100, seed=1)
    assert abs(r["slope_pp_yr"] + 1.5) < 0.15
    assert r["slope_lo"] < r["slope_pp_yr"] < r["slope_hi"]
    assert r["boot_lo"] < -1.3 and r["boot_hi"] > -1.7
    assert r["p_mk"] < 1e-6


def test_flat_series_is_not_significant():
    years = np.arange(1988, 2022)
    y = 50 + np.random.default_rng(3).normal(0, 3, len(years))
    assert lake_trend(years, y)["p_mk"] > 0.05


def test_pettitt_finds_a_step():
    x = np.r_[np.full(20, 80.0), np.full(14, 20.0)] + np.random.default_rng(2).normal(0, 2, 34)
    r = pettitt(x)
    assert r["p"] < 0.001 and abs(r["index"] - 19) <= 1
