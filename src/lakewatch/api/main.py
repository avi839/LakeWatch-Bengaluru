"""REST API for the dashboard / your frontend.  Start:  python -m lakewatch serve   ->  http://127.0.0.1:8000/docs (interactive docs)."""
from __future__ import annotations

import io
import json
import os
from functools import lru_cache

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from fastapi.staticfiles import StaticFiles

LIST_COLS = ["lake_id", "name", "valley", "custodian", "ward", "lon", "lat", "area_ha", "tested", "status", "direction", "direction_fdr",
             "persistent_loss", "slope_pp_yr", "slope_lo", "slope_hi", "q_mk", "early_share", "late_share", "change_pp", "change_ha", "cp_year"]


def _records(df: pd.DataFrame):
    return json.loads(df.to_json(orient="records"))


class Store:
    """Loads the data products on first use. Restart the API after re-running the pipeline."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.p, self.i = cfg.path("processed"), cfg.path("interim")

    @property
    def trends(self) -> pd.DataFrame:
        return self._get("trends", lambda: pd.read_parquet(self.p / "lake_trends.parquet"))

    @property
    def timeseries(self) -> dict:
        return self._get("ts", lambda: json.loads((self.p / "timeseries.json").read_text()))

    def _get(self, key, fn):
        if not hasattr(self, "_c"):
            self._c = {}
        if key not in self._c:
            try:
                self._c[key] = fn()
            except FileNotFoundError:
                raise HTTPException(503, "Data products not found. Run the pipeline first: python -m lakewatch all")
        return self._c[key]

    def json_file(self, name):
        return self._get(name, lambda: json.loads((self.p / name).read_text()))

    def csv(self, name):
        return self._get(name, lambda: pd.read_csv(self.p / name))


def create_app(cfg) -> FastAPI:
    app = FastAPI(title="LakeWatch Bengaluru API", version="1.0.0",
                  description="Lake water-cover trends from 34 years of Landsat-based JRC maps, processed with PySpark.")
    # LAKEWATCH_CORS_ORIGINS="https://a.example,https://b.example" restricts browser access (default: any origin)
    origins = [o.strip() for o in os.environ.get("LAKEWATCH_CORS_ORIGINS", "*").split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins or ["*"], allow_methods=["GET"], allow_headers=["*"])
    st = Store(cfg)

    @app.get("/health")
    def health():
        return {"status": "ok", "processed_dir": str(st.p), "has_trends": (st.p / "lake_trends.parquet").exists()}

    @app.get("/summary")
    def summary():
        return st.json_file("summary.json")

    @app.get("/insights", summary="All headline insights as sentences (computed from the data) with the figure files that show them")
    def insights():
        return st.json_file("insights.json")

    @app.get("/lakes")
    def lakes(search: str | None = None, valley: str | None = None, custodian: str | None = None, direction: str | None = Query(None, description="decline | increase | none | not tested"),
              min_area_ha: float = 0.0, tested_only: bool = False, persistent_loss: bool | None = None, limit: int = Query(200, le=1000), offset: int = 0,
              sort: str = Query("lake_id", description="any column, e.g. slope_pp_yr or area_ha"), desc: bool = False):
        t = st.trends
        if search:
            t = t[t["name"].str.contains(search, case=False, na=False)]
        if valley:
            t = t[t["valley"].str.lower() == valley.lower()]
        if custodian:
            t = t[t["custodian"].str.lower() == custodian.lower()]
        if direction:
            t = t[t["direction"] == direction]
        if min_area_ha:
            t = t[t["area_ha"] >= min_area_ha]
        if tested_only:
            t = t[t["tested"]]
        if persistent_loss is not None:
            t = t[t["persistent_loss"] == persistent_loss]
        if sort in t.columns:
            t = t.sort_values(sort, ascending=not desc)
        total = len(t)
        cols = [c for c in LIST_COLS if c in t.columns]
        return {"total": total, "limit": limit, "offset": offset, "items": _records(t.iloc[offset: offset + limit][cols])}

    @app.get("/lakes.geojson")
    def lakes_geojson():
        p = st.p / "lakes_trends.geojson"
        if not p.exists():
            raise HTTPException(503, "Run: python -m lakewatch export")
        return Response(p.read_text(encoding="utf-8"), media_type="application/geo+json")

    def _lake_row(lake_id: int):
        t = st.trends
        r = t[t["lake_id"] == lake_id]
        if r.empty:
            raise HTTPException(404, f"lake {lake_id} not found")
        return r

    @app.get("/lakes/{lake_id}")
    def lake(lake_id: int):
        rec = _records(_lake_row(lake_id))[0]
        rec["timeseries"] = st.timeseries.get(str(lake_id))
        return rec

    @app.get("/lakes/{lake_id}/timeseries")
    def lake_timeseries(lake_id: int):
        _lake_row(lake_id)
        return st.timeseries.get(str(lake_id)) or {"years": [], "water_pct": [], "permanent_pct": [], "usable": []}

    for key in ("valley", "custodian", "ward"):
        def make(k):
            def ep():
                return _records(st.csv(f"ledger_{k}.csv"))
            return ep
        app.get(f"/{key}s" if key != "custodian" else "/custodians", summary=f"Loss ledger by {key}")(make(key))

    @app.get("/changepoints")
    def changepoints():
        return _records(st.csv("changepoints.csv"))

    @app.get("/windows")
    def windows():
        return _records(pd.read_parquet(st.p / "window_changes.parquet"))

    @app.get("/sensitivity")
    def sensitivity():
        return _records(st.csv("sensitivity.csv"))

    @app.get("/city/yearly")
    def city():
        c = st._get("city", lambda: pd.read_parquet(st.p / "city_yearly.parquet"))
        return _records(c)

    @app.get("/monitoring/latest")
    def monitoring():
        p = st.p / "monitoring_status.csv"
        if not p.exists():
            return {"available": False, "message": "No monitoring data yet. Run: python -m lakewatch monitor"}
        return {"available": True, "items": _records(pd.read_csv(p))}

    @app.get("/layers/info")
    def layers_info():
        return st.json_file("layers_info.json")

    @lru_cache(maxsize=64)
    def _png(year: int) -> bytes:
        pre = st.i / "layers" / f"{year}.png"  # pre-rendered copy (used by the slim cloud deploy)
        if pre.exists():
            return pre.read_bytes()
        from PIL import Image
        p = st.i / "classes" / f"{year}.npy"
        if not p.exists():
            raise FileNotFoundError(year)
        a = np.load(p)
        rgba = np.zeros(a.shape + (4,), np.uint8)
        rgba[a == 2] = (123, 179, 226, 210)
        rgba[a == 3] = (11, 70, 150, 240)
        buf = io.BytesIO()
        Image.fromarray(rgba, "RGBA").save(buf, format="PNG", optimize=True)
        return buf.getvalue()

    @app.get("/layers/{year}.png", summary="Transparent water overlay for a year (use as an image source on your map; bounds come from /layers/info)")
    def layer(year: int):
        try:
            return Response(_png(year), media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})
        except FileNotFoundError:
            raise HTTPException(404, f"no map for {year}")

    @app.get("/figures")
    def figures():
        d = cfg.path("figures")
        return {"files": sorted(p.name for p in d.iterdir() if p.suffix in (".png", ".html", ".gif"))}

    app.mount("/figures/files", StaticFiles(directory=str(cfg.path("figures"))), name="figures")
    return app
