"""Embarko entry point for the LakeWatch API (slim cloud copy, built by deploy/build_api.ps1).

The bundle holds only what the API reads: data/processed, pre-rendered water layers in
data/interim/layers and outputs/figures. No PySpark, rasterio or pipeline code.
"""
import os
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent
PATHS = {"processed": "data/processed", "interim": "data/interim", "figures": "outputs/figures"}

# Browsers may call the API only from the LakeWatch website (and local dev).
os.environ.setdefault("LAKEWATCH_CORS_ORIGINS", "https://lakewatch-bengaluru.embarko.app,http://localhost:5173")


class Cfg:
    root = ROOT

    def path(self, key: str, create: bool = True) -> Path:
        p = ROOT / PATHS[key]
        if create:
            p.mkdir(parents=True, exist_ok=True)
        return p


from lakewatch.api.main import create_app  # noqa: E402

app = create_app(Cfg())


@app.get("/", include_in_schema=False)
def root():
    """The API has no home page of its own: send visitors to the interactive docs."""
    from fastapi.responses import RedirectResponse
    return RedirectResponse("/docs")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ["PORT"]))
