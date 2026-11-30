# API guide (for your frontend)

Start: `python -m lakewatch serve` then open http://127.0.0.1:8000/docs (interactive). CORS is open for GET requests so a dev server on another port (for example Vite on 5173) can call it. Restart the API after re-running the pipeline.

| Endpoint | Returns |
|---|---|
| `GET /health` | status |
| `GET /summary` | headline numbers (same as `summary.json`) |
| `GET /insights` | every headline insight as a sentence (`title`, `text`, `figures[]`, `data`) |
| `GET /lakes` | `{total, items[]}`. Filters: `search`, `valley`, `custodian`, `direction` (decline / increase / none / not tested), `min_area_ha`, `tested_only`, `persistent_loss`, `sort`, `desc`, `limit` (max 1000), `offset` |
| `GET /lakes/{id}` | one lake with all trend fields and its `timeseries` |
| `GET /lakes/{id}/timeseries` | `{years[], water_pct[], permanent_pct[], usable[]}` |
| `GET /lakes.geojson` | all lake polygons with trend properties (colour by `slope_pp_yr`) |
| `GET /valleys`, `/custodians`, `/wards` | loss ledgers |
| `GET /changepoints`, `/windows`, `/sensitivity`, `/city/yearly` | tables |
| `GET /layers/info` | `bounds {west,south,east,north}`, `years[]`, class legend |
| `GET /layers/{year}.png` | transparent water overlay for the whole window (seasonal light blue, permanent dark blue) |
| `GET /monitoring/latest` | latest satellite status per lake once `monitor` has run |
| `GET /figures`, `/figures/files/{name}` | the gallery images |

## Map overlay example (MapLibre GL JS)
```js
const info = await (await fetch("http://127.0.0.1:8000/layers/info")).json();
const b = info.bounds;
map.addSource("water", { type: "image", url: "http://127.0.0.1:8000/layers/1990.png",
  coordinates: [[b.west, b.north], [b.east, b.north], [b.east, b.south], [b.west, b.south]] });
map.addLayer({ id: "water", type: "raster", source: "water", paint: { "raster-opacity": 0.9 } });
// time slider: map.getSource("water").updateImage({ url: ".../layers/" + year + ".png" });
```
Colour lakes: load `/lakes.geojson` as a GeoJSON source and use a data-driven fill colour on `slope_pp_yr`. Show `slope_lo` and `slope_hi` next to every slope, and `rain_adjust_source` when you show climate-adjusted trends.
