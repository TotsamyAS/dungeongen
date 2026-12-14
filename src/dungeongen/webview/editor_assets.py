"""Drawing the built-in PixiJS catalog in the dungeon editor and export."""

from functools import lru_cache

import skia

from dungeongen.constants import CELL_SIZE
from dungeongen.map_assets import EDITOR_ASSETS, EDITOR_ASSET_DIR


@lru_cache(maxsize=len(EDITOR_ASSETS))
def _asset_image(asset_id: str) -> skia.Image:
    data = (EDITOR_ASSET_DIR / f"{asset_id.removeprefix('map-')}.png").read_bytes()
    image = skia.Image.MakeFromEncoded(data)
    if image is None:
        raise ValueError(f"Invalid built-in asset {asset_id}")
    return image


def draw_editor_assets(canvas: skia.Canvas, project: dict, transform: skia.Matrix) -> None:
    structure = project["structure"]
    min_x, min_y, _, _ = structure["mapBounds"]
    for item in structure.get("objects", []):
        asset_id = item["type"]
        if asset_id not in EDITOR_ASSETS:
            continue
        asset = EDITOR_ASSETS[asset_id]
        rotation = item["rotation"]
        cols = max(cell[0] for cell in item["cells"]) - item["x"] + 1
        rows = max(cell[1] for cell in item["cells"]) - item["y"] + 1
        local_cols, local_rows = (rows, cols) if rotation % 2 else (cols, rows)
        scale = min(1, local_cols / asset["width"], local_rows / asset["height"])
        width, height = asset["width"] * CELL_SIZE * scale, asset["height"] * CELL_SIZE * scale
        canvas.save()
        canvas.concat(transform)
        canvas.translate(
            (item["x"] - min_x + cols / 2) * CELL_SIZE,
            (item["y"] - min_y + rows / 2) * CELL_SIZE,
        )
        canvas.rotate(rotation * 90)
        canvas.drawImageRect(_asset_image(asset_id), skia.Rect.MakeXYWH(-width / 2, -height / 2, width, height))
        canvas.restore()
