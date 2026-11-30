"""Pettitt change-point test (non-parametric): when did a lake's water cover shift to a new level?"""
from __future__ import annotations

import numpy as np


def pettitt(x) -> dict:
    """Returns index of the last observation of the first regime, the approximate p-value and the statistic K.

    U_t = sum_{i<=t} sum_{j>t} sign(x_i - x_j);  K = max |U_t|;  p ~= 2 exp(-6 K^2 / (n^3 + n^2)).
    """
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 6:
        return {"index": None, "p": np.nan, "K": np.nan}
    sgn = np.sign(x[:, None] - x[None, :])
    U = np.array([sgn[: t + 1, t + 1:].sum() for t in range(n - 1)])
    t = int(np.abs(U).argmax())
    K = float(np.abs(U[t]))
    p = float(min(1.0, 2.0 * np.exp(-6.0 * K ** 2 / (n ** 3 + n ** 2))))
    return {"index": t, "p": p, "K": K}
