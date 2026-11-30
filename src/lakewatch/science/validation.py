"""Independent validation helper: draw a stratified sample of lakes and dates for manual checking, then score the filled sheet."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from lakewatch.log import get_logger

log = get_logger()


def make_sample(cfg) -> pd.DataFrame:
    """Stratified by lake size (3 classes) and trend direction. For each sampled lake two dates are drawn (one early, one late)."""
    processed = cfg.path("processed")
    tr = pd.read_parquet(processed / "lake_trends.parquet")
    ly = pd.read_parquet(processed / "lake_year.parquet")
    t = tr[tr["tested"]].copy()
    n = int(cfg.get("validation.sample_size"))
    rng = np.random.default_rng(int(cfg.get("validation.seed")))
    t["size_class"] = pd.cut(t["area_ha"], [0, 10, 40, 1e9], labels=["<10 ha", "10-40 ha", ">40 ha"])
    strata = t.groupby(["size_class", "direction"], observed=True)
    per = max(1, int(np.ceil(n / max(1, strata.ngroups))))
    picked = pd.concat([g.sample(min(len(g), per), random_state=int(rng.integers(1e9))) for _, g in strata]).head(n)
    w = cfg.get("analysis.windows")[0]
    rows = []
    for _, r in picked.iterrows():
        u = ly[(ly["lake_id"] == r["lake_id"]) & ly["usable"]]
        for label, a, b in (("early", w[0], w[1]), ("late", w[2], w[3])):
            ys = u[u["year"].between(a, b)]["year"].to_numpy()
            if len(ys) == 0:
                continue
            y = int(rng.choice(ys))
            row = u[u["year"] == y].iloc[0]
            rows.append({"lake_id": int(r["lake_id"]), "name": r["name"], "lat": r["lat"], "lon": r["lon"], "area_ha": round(r["area_ha"], 1),
                         "period": label, "year": y, "jrc_water_pct": round(float(row["water_share"]) * 100, 1),
                         "visual_water_pct": "", "image_source": "", "notes": ""})
    out = pd.DataFrame(rows)
    p = processed / "validation_sample.csv"
    out.to_csv(p, index=False)
    log.info("validation sample: %d lakes, %d rows -> %s\nFill the column visual_water_pct (0-100: share of the lake outline that is water in a high-resolution image of that year), then run: lakewatch validation-score", picked["lake_id"].nunique(), len(out), p)
    return out


def score(cfg) -> dict:
    p = cfg.path("processed") / "validation_sample.csv"
    df = pd.read_csv(p)
    df["visual_water_pct"] = pd.to_numeric(df["visual_water_pct"], errors="coerce")
    d = df.dropna(subset=["visual_water_pct"])
    if len(d) < 5:
        raise ValueError("Fill at least 5 rows of visual_water_pct first.")
    err = d["jrc_water_pct"] - d["visual_water_pct"]
    rng = np.random.default_rng(0)
    boots = [float(np.abs(rng.choice(err.to_numpy(), len(err))).mean()) for _ in range(1000)]
    agree = ((d["jrc_water_pct"] >= 50) == (d["visual_water_pct"] >= 50)).mean()
    res = {"n": int(len(d)), "mae_points": round(float(err.abs().mean()), 2), "mae_ci95": [round(float(np.percentile(boots, 2.5)), 2), round(float(np.percentile(boots, 97.5)), 2)],
           "rmse_points": round(float(np.sqrt((err ** 2).mean())), 2), "bias_points": round(float(err.mean()), 2),
           "correlation": round(float(np.corrcoef(d["jrc_water_pct"], d["visual_water_pct"])[0, 1]), 3), "agreement_at_50pct": round(float(agree), 3)}
    (cfg.path("processed") / "validation_scores.json").write_text(json.dumps(res, indent=2))
    log.info("validation: %s", res)
    return res
