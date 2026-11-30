"""Early-versus-late comparisons in several pairs of windows (robustness against the choice of baseline years)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _period_mean(ly_usable: pd.DataFrame, a: int, b: int) -> pd.Series:
    return ly_usable[ly_usable["year"].between(a, b)].groupby("lake_id")["water_share"].mean()


def window_changes(ly: pd.DataFrame, attrs: pd.DataFrame, windows, min_peak_share: float, loss_points: float):
    """Per lake and window: early/late mean water share, change in points, and the hectares gained or lost.

    Only lakes that held >= min_peak_share water cover in the early window are compared.
    Returns (long table, summary dict). `persistent_loss_ids` = lakes that lost more than loss_points in EVERY window.
    """
    u = ly[ly["usable"]]
    area = attrs.set_index("lake_id")["area_ha"]
    frames, summary = [], {"windows": [], "net_change_ha": [], "lost_gt_threshold": [], "gained_gt_threshold": []}
    lost_sets = []
    for i, (e0, e1, l0, l1) in enumerate(windows, start=1):
        d = pd.concat([_period_mean(u, e0, e1).rename("early"), _period_mean(u, l0, l1).rename("late")], axis=1).dropna()
        d = d[d["early"] >= min_peak_share].copy()
        d["change_pp"] = (d["late"] - d["early"]) * 100.0
        d["net_ha"] = (d["late"] - d["early"]) * area.reindex(d.index).to_numpy()
        d["window"] = i
        d["window_label"] = f"{e0}-{e1} vs {l0}-{l1}"
        frames.append(d.reset_index())
        lost = set(d.index[d["change_pp"] < -loss_points])
        lost_sets.append(lost)
        summary["windows"].append(f"{e0}-{e1} vs {l0}-{l1}")
        summary["net_change_ha"].append(round(float(d["net_ha"].sum()), 1))
        summary["lost_gt_threshold"].append(len(lost))
        summary["gained_gt_threshold"].append(int((d["change_pp"] > loss_points).sum()))
    persistent = sorted(set.intersection(*lost_sets)) if lost_sets else []
    summary["persistent_loss_ids"] = [int(x) for x in persistent]
    summary["persistent_loss_count"] = len(persistent)
    table = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    return table, summary
