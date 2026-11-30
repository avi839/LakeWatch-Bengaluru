"""Plain NumPy version of the lake-year aggregation. Used to cross-check Spark, for sensitivity runs and as a benchmark baseline."""
from __future__ import annotations

import numpy as np
import pandas as pd


def aggregate_numpy(classes: dict[int, np.ndarray], lake_raster: np.ndarray) -> pd.DataFrame:
    """Raw counts per (lake_id, year); same columns as the Spark job produces before finalize()."""
    nl = int(lake_raster.max())
    mask = lake_raster > 0
    lake_flat = lake_raster[mask].astype(np.int64)
    ever = np.zeros(lake_raster.shape, dtype=bool)
    for arr in classes.values():
        ever |= arr > 0
    ever_f = ever[mask]
    n_pix = np.bincount(lake_flat, minlength=nl + 1)
    ever_n = np.bincount(lake_flat[ever_f], minlength=nl + 1)
    ids = np.nonzero(n_pix)[0]
    rows = []
    for y in sorted(classes):
        c = classes[y][mask]
        water = np.bincount(lake_flat[(c == 2) | (c == 3)], minlength=nl + 1)
        seas = np.bincount(lake_flat[c == 2], minlength=nl + 1)
        perm = np.bincount(lake_flat[c == 3], minlength=nl + 1)
        miss = np.bincount(lake_flat[(c == 0) & ever_f], minlength=nl + 1)
        rows.append(pd.DataFrame({"lake_id": ids, "year": y, "n_pix": n_pix[ids], "water": water[ids], "seasonal": seas[ids],
                                  "permanent": perm[ids], "missing": miss[ids], "ever_n": ever_n[ids]}))
    return pd.concat(rows, ignore_index=True)


def city_numpy(classes: dict[int, np.ndarray]) -> pd.DataFrame:
    rows = []
    for y in sorted(classes):
        a = classes[y]
        rows.append({"year": y, "n": a.size, "nodata": int((a == 0).sum()), "seasonal": int((a == 2).sum()), "permanent": int((a == 3).sum())})
    return pd.DataFrame(rows)
