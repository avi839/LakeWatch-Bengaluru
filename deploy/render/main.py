"""Render entry point for the LakeWatch API.

The image holds only what the API reads: data/processed, the pre-rendered water
overlays in data/interim/layers and the figure gallery in outputs/figures, so no
PySpark, rasterio or pipeline code is installed here.
"""
import os
from pathlib import Path

import uvicorn
from fastapi.responses import RedirectResponse

ROOT = Path(os.environ.get("LAKEWATCH_ROOT", Path(__file__).resolve().parent))
PATHS = {"processed": "data/processed", "interim": "data/interim", "figures": "outputs/figures"}

# Browsers may call the API from any origin by default (read-only, GET only).
# Set LAKEWATCH_CORS_ORIGINS="https://your-frontend.onrender.com" to restrict it.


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
    return RedirectResponse("/docs")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
