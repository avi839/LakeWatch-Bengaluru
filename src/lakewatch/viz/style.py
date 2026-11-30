"""Shared plotting style: colour-blind-safe palette, consistent fonts, helpers."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

NAVY, RED, BLUE, AMBER, TEAL, SLATE, GREY = "#0B2545", "#D1495B", "#2E6FBB", "#EDAE49", "#138A8A", "#44546A", "#B8C2CC"
CLASS_RGB = {0: (245, 245, 245), 1: (226, 220, 205), 2: (123, 179, 226), 3: (11, 70, 150)}   # no data, land, seasonal, permanent


def apply():
    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#8795A5",
                         "axes.labelcolor": "#1B2733", "xtick.color": "#44546A", "ytick.color": "#1B2733", "figure.dpi": 100,
                         "savefig.dpi": 170, "axes.titleweight": "bold", "axes.titlesize": 13, "axes.titlecolor": NAVY})


def save(fig, path):
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path
