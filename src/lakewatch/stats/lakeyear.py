"""Shared definitions for the L3 lake-year table (used by the Spark job, the NumPy cross-check and the sensitivity runs)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def finalize(df: pd.DataFrame, good_years, min_pixels: int, max_missing: float) -> pd.DataFrame:
    """Add shares and the `usable` flag to raw per-lake-per-year counts.

    n_pix     pixels inside the lake outline          water      seasonal + permanent water pixels
    ever_n    pixels that held water in any year       missing    water-capable pixels with no observation that year
    water_share = water / n_pix  (pixels that never held water count as land)
    usable   = good year AND n_pix >= min_pixels AND missing/ever_n <= max_missing
    """
    out = df.copy()
    out["miss_frac"] = np.where(out["ever_n"] > 0, out["missing"] / out["ever_n"].where(out["ever_n"] > 0, 1), 0.0)
    out["water_share"] = out["water"] / out["n_pix"]
    out["perm_share"] = out["permanent"] / out["n_pix"]
    out["usable"] = out["year"].isin(list(good_years)) & (out["n_pix"] >= min_pixels) & (out["miss_frac"] <= max_missing)
    cols = ["lake_id", "year", "n_pix", "water", "seasonal", "permanent", "missing", "ever_n", "miss_frac", "water_share", "perm_share", "usable"]
    return out[cols].sort_values(["lake_id", "year"]).reset_index(drop=True)


def good_years_from_city(city: pd.DataFrame, min_valid_pct: float, study_years="auto") -> list[int]:
    ok = city.loc[city["valid_pct"] > min_valid_pct, "year"].astype(int).tolist()
    if study_years not in (None, "auto"):
        a, b = int(study_years[0]), int(study_years[1])
        ok = [y for y in ok if a <= y <= b]
    return sorted(ok)
