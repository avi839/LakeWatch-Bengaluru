"""Small logging helpers: console output, timing blocks and a JSON run-log writer."""
from __future__ import annotations

import json
import logging
import time
from contextlib import contextmanager
from pathlib import Path

_FMT = "%(asctime)s  %(levelname)-7s %(message)s"


def get_logger(name: str = "lakewatch") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter(_FMT, "%H:%M:%S"))
        logger.addHandler(h)
        logger.setLevel(logging.INFO)
        logger.propagate = False
    return logger


@contextmanager
def timed(label: str, logger: logging.Logger | None = None):
    log = logger or get_logger()
    t0 = time.perf_counter()
    log.info("%s ...", label)
    info: dict = {}
    yield info
    info["seconds"] = round(time.perf_counter() - t0, 2)
    log.info("%s done in %.1f s", label, info["seconds"])


def write_runlog(logs_dir: Path, name: str, payload: dict) -> Path:
    logs_dir.mkdir(parents=True, exist_ok=True)
    path = logs_dir / f"{name}.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, default=str)
    return path
