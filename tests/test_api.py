from fastapi.testclient import TestClient

from lakewatch.api.main import create_app


def test_api_endpoints(demo_cfg):
    c = TestClient(create_app(demo_cfg))
    assert c.get("/health").json()["status"] == "ok"
    s = c.get("/summary").json()
    assert s["lakes_trend_tested"] > 0
    lakes = c.get("/lakes", params={"tested_only": True, "limit": 5}).json()
    assert lakes["total"] == s["lakes_trend_tested"] and len(lakes["items"]) == 5
    one = c.get(f"/lakes/{lakes['items'][0]['lake_id']}").json()
    assert "timeseries" in one and "slope_pp_yr" in one
    assert c.get("/lakes/99999").status_code == 404
    assert c.get("/layers/info").json()["bounds"]["west"] < c.get("/layers/info").json()["bounds"]["east"]
    png = c.get("/layers/2000.png")
    assert png.status_code == 200 and png.content[:4] == b"\x89PNG"
    assert c.get("/layers/1900.png").status_code == 404
    assert c.get("/lakes.geojson").json()["type"] == "FeatureCollection"
    assert c.get("/monitoring/latest").json()["available"] is False
