"""Vector assets shared by the map editors."""

import json
from math import ceil
from pathlib import Path


DATA_DIR = Path(__file__).with_name("data")
EDITOR_ASSET_DIR = DATA_DIR / "editor-assets"
MAP_ASSETS = json.loads((DATA_DIR / "map-assets.json").read_text(encoding="utf-8"))
_editor_manifest = EDITOR_ASSET_DIR / "manifest.json"
EDITOR_ASSETS = json.loads(_editor_manifest.read_text(encoding="utf-8")) if _editor_manifest.is_file() else {}


def editor_asset_size(asset_id: str, rotation: int = 0) -> tuple[int, int]:
    asset = EDITOR_ASSETS[asset_id]
    width, height = ceil(asset["width"]), ceil(asset["height"])
    return (height, width) if rotation % 2 else (width, height)
