"""Compare the latest satellite water area of each lake with its own 34-year history."""
from __future__ import annotations

import numpy as np
import pandas as pd


def baseline(ly: pd.DataFrame, attrs: pd.DataFrame) -> pd.DataFrame:
    """Per lake: median, 25th and 5th percentile of the annual water area (ha) over usable years."""
    u = ly[ly["usable"]].merge(attrs[["lake_id", "area_ha"]], on="lake_id")
    u["water_ha"] = u["water_share"] * u["area_ha"]
    g = u.groupby("lake_id")["water_ha"]
    return pd.DataFrame({"median_ha": g.median(), "p25_ha": g.quantile(0.25), "p05_ha": g.quantile(0.05)}).reset_index()


def classify(latest_ha: float, base: pd.Series | dict) -> str:
    """alert: below the lake's own 5th percentile; watch: below the 25th; normal otherwise.

    Caution: one scene is one date. A lake can look low at the end of the dry season. Use the history of scenes, not a single date, before acting.
    """
    if latest_ha is None or (isinstance(latest_ha, float) and np.isnan(latest_ha)):
        return "no recent clear image"
    if latest_ha < base["p05_ha"]:
        return "alert"
    if latest_ha < base["p25_ha"]:
        return "watch"
    return "normal"
