"""Per-lake trend statistics: Theil-Sen slope, Mann-Kendall (plain and autocorrelation-corrected), block-bootstrap CI, Pettitt change point."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from lakewatch.stats.changepoint import pettitt

TREND_COLS = ["n_years", "first_year", "last_year", "mean_pct", "max_pct", "slope_pp_yr", "slope_lo", "slope_hi", "tau", "p_mk",
              "p_mmk", "boot_lo", "boot_hi", "cp_year", "cp_p", "step_before", "step_after"]


def _block_bootstrap_ci(years, y, slope, intercept, n_boot: int, seed: int):
    """95% CI for the Theil-Sen slope by resampling blocks of residuals (keeps year-to-year correlation)."""
    rng = np.random.default_rng(seed)
    n = len(y)
    fit = intercept + slope * years
    resid = y - fit
    b = max(2, int(round(n ** (1 / 3))))
    slopes = np.empty(n_boot)
    for i in range(n_boot):
        pieces, total = [], 0
        while total < n:
            s = int(rng.integers(0, n - b + 1))
            pieces.append(resid[s:s + b])
            total += b
        yb = fit + np.concatenate(pieces)[:n]
        slopes[i] = stats.theilslopes(yb, years)[0]
    return float(np.percentile(slopes, 2.5)), float(np.percentile(slopes, 97.5))


def lake_trend(years, pct, n_boot: int = 0, seed: int = 0, with_cp: bool = True) -> dict:
    """Trend of one lake's water cover (percent of outline) against year. Slope is in percentage points per year."""
    years = np.asarray(years, dtype=float)
    y = np.asarray(pct, dtype=float)
    out = {c: np.nan for c in TREND_COLS}
    out.update(n_years=len(y), first_year=float(years.min()) if len(y) else np.nan, last_year=float(years.max()) if len(y) else np.nan,
               mean_pct=float(np.mean(y)) if len(y) else np.nan, max_pct=float(np.max(y)) if len(y) else np.nan)
    if len(y) < 5:
        return out
    slope, intercept, lo, hi = stats.theilslopes(y, years, alpha=0.95)
    out.update(slope_pp_yr=float(slope), slope_lo=float(lo), slope_hi=float(hi))
    kt = stats.kendalltau(years, y)
    out["tau"], out["p_mk"] = float(kt.statistic), float(kt.pvalue)
    try:                                              # Hamed-Rao modified Mann-Kendall: corrects for autocorrelation
        import pymannkendall as mk
        out["p_mmk"] = float(mk.hamed_rao_modification_test(y).p)
    except Exception:
        pass
    if n_boot and n_boot > 0:
        out["boot_lo"], out["boot_hi"] = _block_bootstrap_ci(years, y, slope, intercept, n_boot, seed)
    if with_cp:
        cp = pettitt(y)
        if cp["index"] is not None:
            t = cp["index"]
            out["cp_year"] = float(years[t + 1])      # first year of the new regime
            out["cp_p"] = cp["p"]
            out["step_before"] = float(np.mean(y[: t + 1]))
            out["step_after"] = float(np.mean(y[t + 1:]))
    return out


def wide_water_pct(ly: pd.DataFrame, column: str = "water_share") -> pd.DataFrame:
    """Usable lake-years as a lake x year table of percent water cover (NaN where not usable)."""
    u = ly[ly["usable"]]
    w = u.pivot(index="lake_id", columns="year", values=column) * 100.0
    return w.sort_index(axis=1)


def trend_table(wide: pd.DataFrame, min_years: int, min_peak_pct: float, n_boot: int = 0, seed: int = 0, with_cp: bool = True) -> pd.DataFrame:
    """Trend statistics for every lake with >= min_years usable years that reached min_peak_pct water cover."""
    rows = []
    for lid, row in wide.iterrows():
        s = row.dropna()
        if len(s) < min_years or s.max() < min_peak_pct:
            continue
        r = lake_trend(s.index.to_numpy(), s.to_numpy(), n_boot, seed + int(lid), with_cp)
        r["lake_id"] = int(lid)
        rows.append(r)
    return pd.DataFrame(rows) if rows else pd.DataFrame(columns=["lake_id"] + TREND_COLS)
