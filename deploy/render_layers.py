"""Pre-render the yearly water overlays (/layers/{year}.png) so the cloud API needs no class arrays.

Usage: python deploy/render_layers.py <interim_dir> <out_dir>
Uses the same rendering as the API (lakewatch.api.main.create_app -> _png).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from lakewatch.api.main import create_app  # noqa: E402

interim, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)


class Cfg:
    def path(self, key, create=True):
        return {"interim": interim, "processed": interim.parent / "processed", "figures": interim}[key]


app = create_app(Cfg())
route = next(r for r in app.routes if getattr(r, "path", "") == "/layers/{year}.png")
n = 0
for f in sorted((interim / "classes").glob("*.npy")):
    year = int(f.stem)
    (out / f"{year}.png").write_bytes(route.endpoint(year).body)
    n += 1
print(f"rendered {n} layers")
