"""The insight graph gallery (see docs/DOC_TO_CODE_MAP.md): 17 figures built from the L3/L4 data products. Each figure is independent:
if its data is missing it is skipped with a message, so the gallery always finishes."""
from __future__ import annotations

import json
import traceback

import numpy as np
import pandas as pd

from lakewatch.log import get_logger
from lakewatch.stats.trends import wide_water_pct
from lakewatch.viz import style
from lakewatch.viz.style import AMBER, BLUE, GREY, NAVY, RED, SLATE, TEAL

import matplotlib.pyplot as plt  # noqa: E402  (after style sets the backend)
from matplotlib.colors import TwoSlopeNorm  # noqa: E402

log = get_logger()


class Data:
    def __init__(self, cfg):
        self.cfg = cfg
        p, i = cfg.path("processed"), cfg.path("interim")
        self.p, self.i = p, i
        self.tr = pd.read_parquet(p / "lake_trends.parquet")
        self.ly = pd.read_parquet(p / "lake_year.parquet")
        self.city = pd.read_parquet(p / "city_yearly.parquet")
        self.good = json.loads((p / "study_years.json").read_text())["good_years"]
        self.wide = wide_water_pct(self.ly)
        self.tested = self.tr[self.tr["tested"]].copy()
        self.A = cfg.get("analysis")
        self.win = self.A["windows"][0]
        self.headline = float(self.A["headline_min_area_ha"])
        self.alpha = float(self.A["alpha"])
        self.meta = json.loads((i / "window.json").read_text())
        self.fig_dir = cfg.path("figures")

    def featured(self) -> pd.DataFrame:
        cfgv = self.cfg.get("figures.featured_lakes", "auto")
        t = self.tested
        if isinstance(cfgv, list) and cfgv:
            sel = t[t["name"].isin(cfgv)]
            if len(sel):
                return sel
        big = t[t["area_ha"] >= self.headline].dropna(subset=["change_pp"])
        if len(big) < 6:
            big = t.dropna(subset=["change_pp"])
        return pd.concat([big.nsmallest(3, "change_pp"), big.nlargest(3, "change_pp")]).drop_duplicates("lake_id")


def fig_barcode(d: Data):
    t = d.tested.sort_values("slope_pp_yr")
    m = d.wide.reindex(t["lake_id"]).to_numpy()
    fig, ax = plt.subplots(figsize=(11, max(5, 0.16 * len(t) + 2)))
    im = ax.imshow(m, aspect="auto", cmap="Blues", vmin=0, vmax=100, interpolation="nearest", extent=[d.wide.columns.min() - .5, d.wide.columns.max() + .5, len(t), 0])
    step = max(1, len(t) // 25)
    ax.set_yticks(np.arange(len(t))[::step] + 0.5)
    ax.set_yticklabels(t["name"].str[:28].to_numpy()[::step], fontsize=7)
    ax.set_xlabel("Year")
    ax.set_title("Lake barcode: water cover of every tested lake, every year\n(lakes sorted by trend: steepest decline at the top, strongest increase at the bottom)", loc="left")
    cb = fig.colorbar(im, ax=ax, fraction=0.025, pad=0.02)
    cb.set_label("% of lake outline holding water")
    return style.save(fig, d.fig_dir / "01_lake_barcode.png")


def fig_slope(d: Data):
    t = d.tested.dropna(subset=["early_share", "late_share"])
    e0, e1, l0, l1 = d.win
    fig, ax = plt.subplots(figsize=(7, 8))
    for _, r in t.iterrows():
        diff = (r["late_share"] - r["early_share"]) * 100
        col = RED if diff < -10 else (BLUE if diff > 10 else GREY)
        ax.plot([0, 1], [r["early_share"] * 100, r["late_share"] * 100], color=col, alpha=0.7 if col != GREY else 0.4, lw=1.6 if col != GREY else 1)
    for _, r in pd.concat([t.nsmallest(4, "change_pp"), t.nlargest(3, "change_pp")]).iterrows():
        ax.text(1.02, r["late_share"] * 100, r["name"][:22], fontsize=7, va="center")
    ax.set_xticks([0, 1]); ax.set_xticklabels([f"{e0}-{e1}", f"{l0}-{l1}"])
    ax.set_ylabel("% of lake outline holding water"); ax.set_xlim(-0.05, 1.5)
    ax.set_title("Slope chart: every lake, early vs late period\n(red = lost >10 points, blue = gained >10 points)", loc="left")
    return style.save(fig, d.fig_dir / "02_slope_chart.png")


def fig_ranked(d: Data):
    t = d.tested[(d.tested["area_ha"] >= d.headline) & (d.tested["direction"] != "none")].copy()
    if t.empty:
        t = d.tested.copy()
    t = pd.concat([t.nsmallest(10, "slope_pp_yr"), t.nlargest(10, "slope_pp_yr")]).drop_duplicates("lake_id").sort_values("slope_pp_yr")
    fig, ax = plt.subplots(figsize=(8, 0.34 * len(t) + 2))
    y = np.arange(len(t))
    cols = [RED if v < 0 else BLUE for v in t["slope_pp_yr"]]
    lo = np.where(t["boot_lo"].notna(), t["boot_lo"], t["slope_lo"])
    hi = np.where(t["boot_hi"].notna(), t["boot_hi"], t["slope_hi"])
    ax.barh(y, t["slope_pp_yr"], color=cols, alpha=0.85, height=0.7)
    ax.errorbar(t["slope_pp_yr"], y, xerr=[np.maximum(t["slope_pp_yr"] - lo, 0), np.maximum(hi - t["slope_pp_yr"], 0)], fmt="none", ecolor="#1B2733", capsize=3, lw=1)
    sigf = t["q_mk"] < d.alpha
    ax.scatter(np.where(t["slope_pp_yr"] < 0, t["slope_pp_yr"].min() * 1.35, t["slope_pp_yr"].max() * 1.35)[sigf], y[sigf.to_numpy()], marker="*", color=AMBER, s=60, zorder=3, label="significant after FDR control")
    ax.set_yticks(y); ax.set_yticklabels([f"{n[:26]} ({a:.0f} ha)" for n, a in zip(t["name"], t["area_ha"])], fontsize=8)
    ax.axvline(0, color="#1B2733", lw=1)
    ax.set_xlabel("Trend in water cover (percentage points per year) with 95% interval")
    ax.set_title(f"Ranked trends with uncertainty (lakes of {d.headline:g} ha or more)", loc="left")
    if sigf.any():
        ax.legend(loc="lower right", fontsize=8, frameon=False)
    return style.save(fig, d.fig_dir / "03_ranked_trends_ci.png")


def fig_atlas(d: Data):
    t = d.tested.sort_values("slope_pp_yr")
    n = len(t)
    cols = 10 if n > 40 else 5
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 1.6, rows * 1.25), sharex=True, sharey=True)
    axes = np.atleast_1d(axes).ravel()
    for ax, (_, r) in zip(axes, t.iterrows()):
        s = d.wide.loc[r["lake_id"]].dropna()
        ax.plot(s.index, s.values, color=RED if r["slope_pp_yr"] < 0 else BLUE, lw=1.2)
        ax.set_title(str(r["name"])[:16], fontsize=6, pad=1)
        ax.set_ylim(0, 100); ax.tick_params(labelsize=5)
    for ax in axes[n:]:
        ax.axis("off")
    fig.suptitle("Lake atlas: water cover through time for every tested lake (sorted by trend)", x=0.01, ha="left", fontsize=11, color=NAVY, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    return style.save(fig, d.fig_dir / "04_lake_atlas.png")


def fig_map(d: Data):
    import geopandas as gpd
    g = gpd.read_file(d.i / "lakes_clean.geojson").merge(d.tr[["lake_id", "slope_pp_yr", "tested", "area_ha"]], on="lake_id")
    fig, ax = plt.subplots(figsize=(8.5, 8.5))
    g[~g["tested"].astype(bool)].plot(ax=ax, color="#D9DEE3", edgecolor="none")
    t = g[g["tested"].astype(bool)]
    norm = TwoSlopeNorm(vmin=-3, vcenter=0, vmax=3)
    t.plot(ax=ax, column="slope_pp_yr", cmap="RdBu", norm=norm, edgecolor="none")
    c = t.geometry.representative_point()
    sc = ax.scatter(c.x, c.y, c=t["slope_pp_yr"], cmap="RdBu", norm=norm, s=np.clip(t["area_ha"], 5, 150) * 1.6, edgecolor="#1B2733", lw=0.4, alpha=0.9, zorder=3)
    cx, cy = d.cfg.get("study_area.city_centre")
    ax.plot(cx, cy, marker="*", color=AMBER, ms=14, mec="#1B2733", zorder=4)
    ax.set_aspect(1 / np.cos(np.radians(cy)))
    ax.set_xlabel("Longitude"); ax.set_ylabel("Latitude")
    cb = fig.colorbar(sc, ax=ax, fraction=0.035, pad=0.02); cb.set_label("Trend (points per year): red = losing, blue = gaining")
    ax.set_title("Where lakes are winning and losing water\n(circle size = lake area; star = city centre; grey = not tested)", loc="left")
    return style.save(fig, d.fig_dir / "05_trend_map.png")


def _freq_panel(d: Data, lid: int, years):
    import geopandas as gpd
    from affine import Affine
    t = Affine(*d.meta["transform"])
    lakes = gpd.read_file(d.i / "lakes_clean.geojson").set_index("lake_id")
    geom = lakes.loc[lid].geometry
    x0, y0, x1, y1 = geom.bounds
    pad = 0.004
    west, south, east, north = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    H, W = d.meta["shape"]
    c0, c1 = max(0, int((west - t.c) / t.a)), min(W, int(np.ceil((east - t.c) / t.a)))
    r0, r1 = max(0, int((north - t.f) / t.e)), min(H, int(np.ceil((south - t.f) / t.e)))
    acc, n = None, 0
    for y in years:
        p = d.i / "classes" / f"{y}.npy"
        if not p.exists():
            continue
        a = np.load(p, mmap_mode="r")[r0:r1, c0:c1]
        w = np.isin(a, [2, 3]).astype(float)
        acc = w if acc is None else acc + w
        n += 1
    ext = (t.c + c0 * t.a, t.c + c1 * t.a, t.f + r1 * t.e, t.f + r0 * t.e)
    return (acc / max(n, 1)), ext, geom


def fig_before_after(d: Data):
    f = d.featured()
    e0, e1, l0, l1 = d.win
    n = len(f)
    fig, axes = plt.subplots(2, n, figsize=(2.6 * n, 5.6), squeeze=False)
    for j, (_, r) in enumerate(f.iterrows()):
        for i, (yrs, lab) in enumerate(((range(e0, e1 + 1), f"{e0}-{e1}"), (range(l0, l1 + 1), f"{l0}-{l1}"))):
            freq, ext, geom = _freq_panel(d, int(r["lake_id"]), yrs)
            ax = axes[i, j]
            ax.imshow(freq, extent=ext, cmap="Blues", vmin=0, vmax=1, origin="upper", interpolation="nearest")
            xs, ys = [], []
            polys = geom.geoms if hasattr(geom, "geoms") else [geom]
            for pg in polys:
                x, y = pg.exterior.xy
                ax.plot(x, y, color=AMBER, lw=1.5)
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"{str(r['name'])[:20]}\n{lab}" if i == 0 else lab, fontsize=8)
    fig.suptitle("Before and after: share of years with water (darker = more years); amber = lake outline", x=0.01, ha="left", fontsize=10, color=NAVY, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    return style.save(fig, d.fig_dir / "06_before_after_panels.png")


def fig_states(d: Data):
    import plotly.graph_objects as go
    decades = [(1988, 1997), (1998, 2007), (2008, 2017), (2018, 2021)]
    decades = [(a, b) for a, b in decades if any(a <= y <= b for y in d.good)]
    labels = ["dry (<5%)", "low (5-30%)", "medium (30-60%)", "high (60%+)"]
    state = pd.DataFrame(index=d.tested["lake_id"])
    for a, b in decades:
        cols = [c for c in d.wide.columns if a <= c <= b]
        m = d.wide.reindex(state.index)[cols].mean(axis=1)
        state[f"{a}-{b}"] = pd.cut(m, [-1, 5, 30, 60, 101], labels=labels)
    counts = pd.DataFrame({c: state[c].value_counts().reindex(labels).fillna(0) for c in state.columns})
    fig, ax = plt.subplots(figsize=(8, 5))
    bottom = np.zeros(len(counts.columns))
    for lab, col in zip(labels, ["#E8EDF2", "#9CC3E6", "#4D8FCB", "#0B4696"]):
        ax.bar(counts.columns, counts.loc[lab], bottom=bottom, label=lab, color=col, edgecolor="white")
        bottom += counts.loc[lab].to_numpy()
    ax.set_ylabel("Number of lakes"); ax.legend(frameon=False, fontsize=8, ncol=2)
    ax.set_title("How lakes move between water-cover states, by decade", loc="left")
    out = style.save(fig, d.fig_dir / "07_state_changes.png")
    nodes, idx, link_s, link_t, link_v = [], {}, [], [], []
    for c in state.columns:
        for lab in labels:
            idx[(c, lab)] = len(nodes); nodes.append(f"{c}: {lab}")
    for c1, c2 in zip(state.columns[:-1], state.columns[1:]):
        pair = state[[c1, c2]].dropna().value_counts().reset_index(name="n")
        for _, r in pair.iterrows():
            link_s.append(idx[(c1, r[c1])]); link_t.append(idx[(c2, r[c2])]); link_v.append(int(r["n"]))
    sk = go.Figure(go.Sankey(node=dict(label=nodes, pad=12, thickness=14), link=dict(source=link_s, target=link_t, value=link_v)))
    sk.update_layout(title="Lake state changes between decades (number of lakes)", font_size=11)
    sk.write_html(str(d.fig_dir / "07_state_changes_sankey.html"), include_plotlyjs="cdn")
    return out


def fig_ledger(d: Data):
    files = [(k, d.p / f"ledger_{k}.csv") for k in ("valley", "custodian", "ward")]
    files = [(k, p) for k, p in files if p.exists()]
    if not files:
        raise FileNotFoundError("no ledger files (needs valley/custodian/ward columns in the lake file)")
    fig, axes = plt.subplots(1, len(files), figsize=(5.5 * len(files), 5.2), squeeze=False)
    for ax, (k, p) in zip(axes[0], files):
        df = pd.read_csv(p).head(15)
        y = np.arange(len(df))
        ax.barh(y, df["loss_ha"], color=RED, label="lost")
        ax.barh(y, df["gain_ha"], color=BLUE, label="gained")
        ax.set_yticks(y); ax.set_yticklabels(df["group"].astype(str).str[:22], fontsize=8); ax.invert_yaxis()
        ax.axvline(0, color="#1B2733", lw=0.8); ax.set_xlabel("Hectares of water cover, early vs late period")
        ax.set_title(f"Loss ledger by {k}", loc="left")
        ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    return style.save(fig, d.fig_dir / "08_loss_ledger.png")


def fig_rain(d: Data):
    from lakewatch.stats import rainfall as rm
    rain = rm.load_rainfall(d.cfg)
    t = d.tested.dropna(subset=["adj_slope"]) if "adj_slope" in d.tested.columns else pd.DataFrame()
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    ax = axes[0]
    reg = d.wide.reindex(d.tested["lake_id"]).mean(axis=0)
    if rain is not None:
        idx = [y for y in reg.index if y in rain.index]
        x, yv = rain.loc[idx].to_numpy(), reg.loc[idx].to_numpy()
        ax.scatter(x, yv, color=TEAL)
        for yy, xx, vv in zip(idx, x, yv):
            if yy in (1991, idx[0], idx[-1]):
                ax.annotate(str(yy), (xx, vv), fontsize=7, xytext=(3, 3), textcoords="offset points")
        if len(x) > 3:
            b = np.polyfit(x, yv, 1); xs = np.linspace(x.min(), x.max(), 20); ax.plot(xs, np.polyval(b, xs), color=RED)
        ax.set_xlabel("Annual rainfall (mm)")
    else:
        ax.plot(reg.index, reg.values, color=TEAL, marker="o", ms=3)
        ax.set_xlabel("Year (no rainfall file: using the regional mean as the climate proxy)")
    ax.set_ylabel("Mean water cover of tested lakes (%)")
    ax.set_title("Climate signal in water cover", loc="left")
    ax = axes[1]
    if len(t):
        ax.scatter(t["slope_pp_yr"], t["adj_slope"], c=np.where(t["adj_slope"] < 0, RED, BLUE), s=28, alpha=0.8)
        lim = np.nanmax(np.abs(t[["slope_pp_yr", "adj_slope"]].to_numpy())) * 1.1
        ax.plot([-lim, lim], [-lim, lim], color=GREY, lw=1, ls="--"); ax.axhline(0, color=GREY, lw=.6); ax.axvline(0, color=GREY, lw=.6)
        ax.set_xlabel("Raw trend (points/year)"); ax.set_ylabel(f"Climate-adjusted trend ({t['rain_adjust_source'].iloc[0]})")
    ax.set_title("Does the trend survive removing the climate signal?", loc="left")
    fig.tight_layout()
    return style.save(fig, d.fig_dir / "09_rainfall_vs_water.png")


def fig_changepoints(d: Data):
    t = d.tested[d.tested["cp_p"] < d.alpha].dropna(subset=["cp_year"])
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.hist(t["cp_year"], bins=np.arange(1988, 2023, 1) - 0.5, color=TEAL, alpha=0.8)
    for yr, lab in ((2003, "Landsat 7 scan-line failure"), (2011, "Landsat 5 imaging ends"), (2013, "Landsat 8 launch"), (2021, "Landsat 9")):
        ax.axvline(yr, color=RED, ls="--", lw=1)
        ax.text(yr + 0.15, ax.get_ylim()[1] * 0.95, lab, rotation=90, va="top", fontsize=7, color=RED)
    ax.set_xlabel("Year of the detected step change (Pettitt test, p < 0.05)"); ax.set_ylabel("Number of lakes")
    ax.set_title("When did lakes change? Steps bunched at a sensor event deserve scrutiny", loc="left")
    return style.save(fig, d.fig_dir / "10_changepoints.png")


def fig_ribbons(d: Data):
    f = d.featured()
    n = len(f)
    cols = 3
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(cols * 4, rows * 3), squeeze=False)
    for ax, (_, r) in zip(axes.ravel(), f.iterrows()):
        s = d.wide.loc[r["lake_id"]].dropna()
        x, y = s.index.to_numpy().astype(float), s.to_numpy()
        ax.scatter(x, y, s=10, color=GREY)
        xb, ym = np.median(x), np.median(y - r["slope_pp_yr"] * (x - np.median(x)))
        xs = np.linspace(x.min(), x.max(), 20)
        lo = np.where(np.isfinite(r["boot_lo"]), r["boot_lo"], r["slope_lo"]); hi = np.where(np.isfinite(r["boot_hi"]), r["boot_hi"], r["slope_hi"])
        col = RED if r["slope_pp_yr"] < 0 else BLUE
        ax.fill_between(xs, ym + lo * (xs - xb), ym + hi * (xs - xb), color=col, alpha=0.2)
        ax.plot(xs, ym + r["slope_pp_yr"] * (xs - xb), color=col, lw=2)
        ax.set_ylim(0, 100); ax.set_title(f"{str(r['name'])[:24]}\n{r['slope_pp_yr']:+.2f} pts/yr", fontsize=9)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    fig.suptitle("Trend lines with 95% uncertainty ribbons", x=0.01, ha="left", color=NAVY, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return style.save(fig, d.fig_dir / "11_uncertainty_ribbons.png")


def fig_lorenz(d: Data):
    t = d.tested.dropna(subset=["change_ha"])
    loss = (-t["change_ha"].clip(upper=0)).sort_values(ascending=False).to_numpy()
    if loss.sum() <= 0:
        raise ValueError("no lost area")
    cum = np.cumsum(loss) / loss.sum()
    x = np.arange(1, len(loss) + 1) / len(loss)
    fig, ax = plt.subplots(figsize=(6.2, 5.2))
    ax.plot(np.r_[0, x], np.r_[0, cum], color=RED, lw=2)
    ax.plot([0, 1], [0, 1], color=GREY, ls="--")
    k = max(1, int(round(0.1 * len(loss))))
    ax.scatter([k / len(loss)], [cum[k - 1]], color=NAVY, zorder=3)
    ax.annotate(f"top 10% of lakes\n= {cum[k - 1] * 100:.0f}% of lost water area", (k / len(loss), cum[k - 1]), xytext=(0.25, 0.55), arrowprops=dict(arrowstyle="->"))
    ax.set_xlabel("Share of lakes (largest losers first)"); ax.set_ylabel("Cumulative share of lost water area")
    ax.set_title("Is the loss concentrated in a few lakes?", loc="left")
    return style.save(fig, d.fig_dir / "12_lorenz_loss.png")


def fig_drivers(d: Data):
    t = d.tested.copy()
    t["log_area"] = np.log10(t["area_ha"].clip(lower=0.1))
    feats = ["log_area", "dist_centre_km"]
    X = t[feats].copy()
    for c in ("valley", "custodian"):
        if t[c].nunique() > 1:
            X = X.join(pd.get_dummies(t[c], prefix=c).astype(float))
    y = t["slope_pp_yr"]
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    try:
        from sklearn.ensemble import GradientBoostingRegressor
        from sklearn.inspection import permutation_importance
        if len(t) < 20:
            raise ImportError("too few lakes for a model")
        m = GradientBoostingRegressor(random_state=0, n_estimators=150, max_depth=2).fit(X, y)
        imp = permutation_importance(m, X, y, n_repeats=20, random_state=0)
        s = pd.Series(imp.importances_mean, index=X.columns).sort_values().tail(10)
        ax.barh(s.index, s.values, color=TEAL)
        ax.set_xlabel("Permutation importance (association with trend, not a cause)")
    except Exception:
        from scipy.stats import spearmanr
        s = pd.Series({c: spearmanr(X[c], y).statistic for c in X.columns}).dropna()
        s = s.reindex(s.abs().sort_values().index).tail(10)
        ax.barh(s.index, s.values, color=[RED if v < 0 else BLUE for v in s.values])
        ax.set_xlabel("Spearman correlation with trend (association, not a cause)")
    ax.set_title("Traits associated with water-cover trend", loc="left")
    return style.save(fig, d.fig_dir / "13_driver_associations.png")


def fig_benchmark(d: Data):
    p = d.p / "benchmark_results.csv"
    if not p.exists():
        raise FileNotFoundError("run: lakewatch benchmark")
    b = pd.read_csv(p)
    fig, ax = plt.subplots(figsize=(7.5, 4.8))
    for eng, g in b.groupby("engine"):
        ax.plot(g["years"], g["seconds"], marker="o", label=eng)
    ax.set_xlabel("Years of data (each year = one map of every pixel)"); ax.set_ylabel("Seconds")
    ax.legend(frameon=False); ax.set_title("Benchmark: same aggregation, different engines", loc="left")
    return style.save(fig, d.fig_dir / "14_benchmark.png")


def fig_quality(d: Data):
    c = d.city
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.bar(c["year"], c["valid_pct"], color=[TEAL if y in d.good else GREY for y in c["year"]])
    ax.set_ylabel("% of the window with a classification"); ax.set_xlabel("Year")
    u = d.ly[d.ly["usable"]].groupby("year")["lake_id"].nunique()
    ax2 = ax.twinx(); ax2.plot(u.index, u.values, color=RED, marker="o", ms=3); ax2.set_ylabel("Lakes with usable data", color=RED)
    ax.set_title("Data quality by year (grey bars = no usable satellite data over the study area)", loc="left")
    return style.save(fig, d.fig_dir / "15_data_quality.png")


def fig_sensitivity(d: Data):
    p = d.p / "sensitivity.csv"
    if not p.exists():
        raise FileNotFoundError("run: lakewatch sensitivity")
    s = pd.read_csv(p).set_index("variant")[["lakes_tested", "sig_decline", "sig_increase", "persistent_loss"]]
    fig, ax = plt.subplots(figsize=(7.5, 0.5 * len(s) + 1.6))
    im = ax.imshow(s.to_numpy(), cmap="Blues", aspect="auto")
    ax.set_xticks(range(s.shape[1])); ax.set_xticklabels(["tested", "decline", "increase", "persistent loss"], fontsize=9)
    ax.set_yticks(range(len(s))); ax.set_yticklabels(s.index, fontsize=9)
    for i in range(s.shape[0]):
        for j in range(s.shape[1]):
            ax.text(j, i, int(s.iloc[i, j]), ha="center", va="center", color="white" if s.iloc[i, j] > s.to_numpy().max() * 0.55 else "#1B2733")
    ax.set_title("Which findings survive different analysis choices?", loc="left")
    return style.save(fig, d.fig_dir / "16_sensitivity_matrix.png")


def fig_city(d: Data):
    c = d.city[d.city["year"].isin(d.good)]
    e0, e1, l0, l1 = d.win
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.plot(c["year"], c["tot_km2"], color=AMBER, lw=2, label="permanent + seasonal")
    ax.plot(c["year"], c["perm_km2"], color=NAVY, lw=2, label="permanent")
    for a, b in ((e0, e1), (l0, l1)):
        ax.axvspan(a, b, color=GREY, alpha=0.25)
        m = c[c["year"].between(a, b)]
        ax.hlines(m["perm_km2"].mean(), a, b, color=NAVY, ls="--"); ax.hlines(m["tot_km2"].mean(), a, b, color="#B07A12", ls="--")
    pe, pl = c[c["year"].between(e0, e1)]["perm_km2"].mean(), c[c["year"].between(l0, l1)]["perm_km2"].mean()
    ax.text(0.99, 0.97, f"permanent water: {pe:.1f} km2 ({e0}-{e1}) to {pl:.1f} km2 ({l0}-{l1}), {100 * (pl / pe - 1):+.0f}%", transform=ax.transAxes, ha="right", va="top", fontsize=9, color=NAVY)
    ax.set_ylabel("Water area in the study window (km2)"); ax.legend(frameon=False, loc="center right")
    ax.set_title("Region-wide surface water (dashed = period means)", loc="left")
    return style.save(fig, d.fig_dir / "17_region_water.png")


def timelapse(d: Data):
    from PIL import Image, ImageDraw
    import geopandas as gpd
    from affine import Affine
    t = Affine(*d.meta["transform"])
    lakes = gpd.read_file(d.i / "lakes_clean.geojson").set_index("lake_id")
    H, W = d.meta["shape"]
    made = []
    for _, r in d.featured().iterrows():
        x0, y0, x1, y1 = lakes.loc[int(r["lake_id"])].geometry.bounds
        pad = 0.004
        c0, c1 = max(0, int((x0 - pad - t.c) / t.a)), min(W, int(np.ceil((x1 + pad - t.c) / t.a)))
        r0, r1 = max(0, int((y1 + pad - t.f) / t.e)), min(H, int(np.ceil((y0 - pad - t.f) / t.e)))
        frames = []
        for y in d.good:
            a = np.load(d.i / "classes" / f"{y}.npy", mmap_mode="r")[r0:r1, c0:c1]
            rgb = np.zeros(a.shape + (3,), np.uint8)
            for k, col in style.CLASS_RGB.items():
                rgb[a == k] = col
            im = Image.fromarray(rgb).resize((a.shape[1] * 5, a.shape[0] * 5), Image.NEAREST)
            ImageDraw.Draw(im).text((6, 4), str(y), fill=(20, 20, 20))
            frames.append(im)
        path = d.fig_dir / f"timelapse_{int(r['lake_id']):03d}.gif"
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=260, loop=0)
        made.append(path.name)
    return made


POSTER_ORDER = ["rampura", "doddanekundi", "doddagubbi", "madivala", "ulsoor", "lalbagh"]


def _short(name: str) -> str:
    import re
    return re.sub(r"\s+", " ", re.sub(r"\b(kere|lake|tank)\b|\bgovt\.?", "", str(name), flags=re.I)).strip().title()


def _poster_lakes(d: Data, wanted=POSTER_ORDER) -> pd.DataFrame:
    """The lakes shown on the Lake 2026 poster (matched by name; largest outline wins). Falls back to the automatic selection."""
    rows = []
    for key in wanted:
        m = d.tested[d.tested["name"].str.lower().str.startswith(key)]
        if len(m):
            rows.append(m.sort_values("area_ha", ascending=False).iloc[0])
    return pd.DataFrame(rows) if len(rows) >= min(3, len(wanted)) else d.featured()


def fig_poster_winners(d: Data):
    """Poster chart 'Who is winning, who is losing': significant trends, lakes >= headline size, 7 decliners and 7 gainers."""
    sig = d.tested[(d.tested["p_mk"] < d.alpha) & (d.tested["area_ha"] >= d.headline)]
    t = pd.concat([sig[sig["slope_pp_yr"] < 0].nsmallest(7, "slope_pp_yr"), sig[sig["slope_pp_yr"] > 0].nlargest(7, "slope_pp_yr")]).sort_values("slope_pp_yr")
    if t.empty:
        raise ValueError("no significant lakes of the headline size")
    fig, ax = plt.subplots(figsize=(7.5, 0.42 * len(t) + 1.8))
    ax.barh([f"{_short(n)} ({a:.0f} ha)" for n, a in zip(t["name"], t["area_ha"])], t["slope_pp_yr"], color=[RED if v < 0 else BLUE for v in t["slope_pp_yr"]], height=0.72)
    ax.axvline(0, color="#1B2733", lw=1.2)
    ax.set_xlabel("Trend in water cover (points per year)")
    ax.set_title(f"Who is winning, who is losing\n(significant trends only, lakes of {d.headline:g} ha or more)", loc="left")
    return style.save(fig, d.fig_dir / "P1_winners_and_losers.png")


def fig_poster_yearly(d: Data):
    """Poster chart 'Three decline, three gain: year by year' (5-year average; faint line = single years)."""
    f = _poster_lakes(d)
    if len(f) < 6:
        auto = d.featured()
        f = auto
    f = f.head(6)
    n = len(f)
    cols = 3
    rows = int(np.ceil(n / cols))
    fig, axes = plt.subplots(rows, cols, figsize=(9, 3.2 * rows), sharex=True, sharey=True, squeeze=False)
    for k, (ax, (_, r)) in enumerate(zip(axes.ravel(), f.iterrows())):
        s = d.wide.loc[r["lake_id"]].dropna()
        col = RED if r["slope_pp_yr"] < 0 else BLUE
        ax.plot(s.index, s.values, color=col, alpha=0.3, lw=1.4)
        ax.plot(s.index, s.rolling(5, center=True, min_periods=3).mean(), color=col, lw=3)
        ax.set_title(f"{_short(r['name'])}  ({r['area_ha']:.0f} ha)", fontsize=10, loc="left")
        ax.set_ylim(0, 100)
        if k % cols == 0:
            ax.set_ylabel("% of outline with water")
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    fig.suptitle("Year by year: lakes that decline (red) and gain (blue), 5-year average", x=0.01, ha="left", color=NAVY, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    return style.save(fig, d.fig_dir / "P2_year_by_year.png")


def fig_poster_panels(d: Data):
    """Poster 'before and after' satellite panels for Rampura, Doddanekundi and Ulsoor (or the three most changed lakes)."""
    f = _poster_lakes(d, ["rampura", "doddanekundi", "ulsoor"])
    f = f.head(3)
    e0, e1, l0, l1 = d.win
    n = len(f)
    fig, axes = plt.subplots(2, n, figsize=(3.6 * n, 7.4), squeeze=False)
    for j, (_, r) in enumerate(f.iterrows()):
        for i, (yrs, lab) in enumerate(((range(e0, e1 + 1), f"{e0}-{e1}"), (range(l0, l1 + 1), f"{l0}-{l1}"))):
            freq, ext, geom = _freq_panel(d, int(r["lake_id"]), yrs)
            ax = axes[i, j]
            im = ax.imshow(freq, extent=ext, cmap="Blues", vmin=0, vmax=1, origin="upper", interpolation="nearest")
            for pg in (geom.geoms if hasattr(geom, "geoms") else [geom]):
                x, y = pg.exterior.xy
                ax.plot(x, y, color=AMBER, lw=1.8)
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"{_short(r['name'])}: {r['early_share'] * 100:.0f}% to {r['late_share'] * 100:.0f}%  ({r['area_ha']:.0f} ha)\n{lab}" if i == 0 else lab, fontsize=9, loc="left")
    cb = fig.colorbar(im, ax=axes, orientation="horizontal", fraction=0.04, pad=0.04)
    cb.set_label("share of the 10 years in which each 30 m pixel held water (amber line = lake outline)")
    fig.suptitle("Satellite evidence: before and after", x=0.01, ha="left", fontsize=12, color=NAVY, fontweight="bold")
    return style.save(fig, d.fig_dir / "P3_before_after_poster_lakes.png")


FIGS = [("barcode", fig_barcode), ("slope chart", fig_slope), ("ranked trends", fig_ranked), ("lake atlas", fig_atlas), ("trend map", fig_map),
        ("before/after", fig_before_after), ("state changes", fig_states), ("loss ledger", fig_ledger), ("rainfall", fig_rain),
        ("change points", fig_changepoints), ("uncertainty ribbons", fig_ribbons), ("Lorenz curve", fig_lorenz), ("driver associations", fig_drivers),
        ("benchmark", fig_benchmark), ("data quality", fig_quality), ("sensitivity", fig_sensitivity), ("region water", fig_city),
        ("poster: winners and losers", fig_poster_winners), ("poster: year by year", fig_poster_yearly), ("poster: before/after", fig_poster_panels)]


def run(cfg, timelapse: bool = False) -> dict:
    style.apply()
    d = Data(cfg)
    done, skipped = [], {}
    for name, fn in FIGS:
        try:
            fn(d)
            done.append(name)
        except Exception as exc:
            skipped[name] = f"{type(exc).__name__}: {exc}"
            log.warning("figure '%s' skipped: %s", name, exc)
            if cfg.get("debug"):
                traceback.print_exc()
    gifs = []
    if timelapse or cfg.get("figures.timelapse_gif"):
        try:
            gifs = globals()["timelapse"](d)
        except Exception as exc:
            skipped["timelapse"] = str(exc)
    (d.fig_dir / "figures_index.json").write_text(json.dumps({"built": done, "skipped": skipped, "gifs": gifs}, indent=2))
    log.info("gallery: %d built, %d skipped -> %s", len(done), len(skipped), d.fig_dir)
    return {"built": done, "skipped": skipped}
