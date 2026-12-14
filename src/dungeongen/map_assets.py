"""Vector assets shared by the map editors."""

import json
from math import ceil
from pathlib import Path


DATA_DIR = Path(__file__).with_name("data")
EDITOR_ASSET_DIR = DATA_DIR / "editor-assets"
EDITOR_ASSET_MAX_VARIANTS = 10
MAP_ASSETS = json.loads((DATA_DIR / "map-assets.json").read_text(encoding="utf-8"))
_editor_manifest = EDITOR_ASSET_DIR / "manifest.json"
EDITOR_ASSETS = json.loads(_editor_manifest.read_text(encoding="utf-8")) if _editor_manifest.is_file() else {}


def editor_asset_dimensions(asset_id: str, variant: int = 0) -> dict:
    asset = EDITOR_ASSETS[asset_id]
    variants = asset.get("variants", [])
    return variants[variant % len(variants)] if variants else asset


def editor_asset_size(asset_id: str, rotation: int = 0, variant: int = 0) -> tuple[int, int]:
    size = editor_asset_dimensions(asset_id, variant)
    width, height = ceil(size["width"]), ceil(size["height"])
    return (height, width) if rotation % 2 else (width, height)
