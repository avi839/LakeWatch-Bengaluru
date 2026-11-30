"""Rainfall adjustment: separate lasting change from climate swings.

If data/external/rainfall.csv exists (columns: year, rain_mm) it is used. Otherwise a REGIONAL PROXY is used: for each lake, the mean water cover of
all OTHER lakes each year (a common-mode signal driven mostly by rainfall). The proxy is labelled as such everywhere.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats


def load_rainfall(cfg) -> pd.Series | None:
    p = cfg.resolve(cfg.get("rainfall.file"))
    if not p.exists():
        return None
    df = pd.read_csv(p)
    yc, vc = cfg.get("rainfall.year_column"), cfg.get("rainfall.value_column")
    if yc not in df.columns or vc not in df.columns:
        return None
    s = pd.to_numeric(df.set_index(yc)[vc], errors="coerce").dropna()
    s.index = s.index.astype(int)
    return s if len(s) >= 10 else None


def zscore(s: pd.Series) -> pd.Series:
    sd = s.std(ddof=0)
    return (s - s.mean()) / (sd if sd > 0 else 1.0)


def adjusted_trend(years: np.ndarray, y: np.ndarray, z: np.ndarray) -> dict:
    """Remove the linear effect of the climate index z from the water cover y, then test the trend of what is left."""
    out = {"adj_slope": np.nan, "adj_lo": np.nan, "adj_hi": np.nan, "adj_p": np.nan, "rain_beta": np.nan, "rain_r2": np.nan}
    if len(y) < 8 or np.std(z) == 0:
        return out
    beta = float(np.cov(z, y, ddof=0)[0, 1] / np.var(z))
    adj = y - beta * (z - z.mean())
    slope, _, lo, hi = stats.theilslopes(adj, years, alpha=0.95)
    kt = stats.kendalltau(years, adj)
    r = np.corrcoef(z, y)[0, 1]
    out.update(adj_slope=float(slope), adj_lo=float(lo), adj_hi=float(hi), adj_p=float(kt.pvalue), rain_beta=beta, rain_r2=float(r ** 2))
    return out


def adjust_all(wide: pd.DataFrame, tested_ids, rain: pd.Series | None) -> tuple[pd.DataFrame, str]:
    """Rainfall-adjusted trend per tested lake. Returns (table, source label)."""
    rows = []
    source = "rainfall file" if rain is not None else "regional proxy (mean of the other lakes)"
    for lid in tested_ids:
        s = wide.loc[lid].dropna()
        if rain is not None:
            idx = [yr for yr in s.index if yr in rain.index]
            if len(idx) < 8:
                continue
            z = zscore(rain.loc[idx]).to_numpy()
            s = s.loc[idx]
        else:
            others = wide.drop(index=lid).reindex(columns=s.index).mean(axis=0)
            if others.notna().sum() < 8:
                continue
            z = zscore(others).to_numpy()
        r = adjusted_trend(s.index.to_numpy().astype(float), s.to_numpy(), z)
        r["lake_id"] = int(lid)
        rows.append(r)
    return pd.DataFrame(rows), source
