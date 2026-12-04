from __future__ import annotations
import os
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = Path(os.getenv("KISANVAANI_DATA", ROOT / "data-pack"))
STRUCTURED = DATA / "structured"


def table(name: str) -> pd.DataFrame:
    path = STRUCTURED / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"Missing structured dataset: {path}")
    return pd.read_csv(path, keep_default_na=True)


def feed_json(relative: str) -> dict:
    import json
    path = DATA / relative
    with path.open(encoding="utf-8") as f:
        return json.load(f)
