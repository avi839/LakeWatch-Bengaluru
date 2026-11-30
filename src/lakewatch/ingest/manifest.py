"""Input manifest: where every raw file came from, its size and SHA-256 (data provenance)."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def manifest_path(cfg) -> Path:
    return cfg.path("raw_jrc").parent / "manifest.json"


def load_manifest(cfg) -> dict:
    p = manifest_path(cfg)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"dataset": "JRC Global Surface Water, yearly classification", "files": {}}


def record(cfg, key: str, **fields) -> None:
    m = load_manifest(cfg)
    m["files"][key] = {**fields, "recorded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    manifest_path(cfg).write_text(json.dumps(m, indent=2), encoding="utf-8")
