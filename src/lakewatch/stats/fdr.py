"""Benjamini-Hochberg false-discovery-rate adjustment (q-values)."""
from __future__ import annotations

import numpy as np


def bh_qvalues(p) -> np.ndarray:
    """q-values for an array of p-values (NaN stays NaN). A lake is 'significant after FDR control' when q < alpha."""
    p = np.asarray(p, dtype=float)
    q = np.full(p.shape, np.nan)
    ok = np.isfinite(p)
    m = int(ok.sum())
    if m == 0:
        return q
    pv = p[ok]
    order = np.argsort(pv)
    ranked = pv[order] * m / (np.arange(m) + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]       # enforce monotonicity from the largest p downwards
    out = np.empty(m)
    out[order] = np.minimum(ranked, 1.0)
    q[ok] = out
    return q
