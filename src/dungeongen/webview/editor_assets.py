"""Drawing the built-in PixiJS catalog in the dungeon editor and export."""

from functools import lru_cache
from xml.etree import ElementTree

import skia

from dungeongen.constants import CELL_SIZE
from dungeongen.map_assets import EDITOR_ASSETS, EDITOR_ASSET_DIR, editor_asset_dimensions


@lru_cache(maxsize=len(EDITOR_ASSETS))
def _asset_image(asset_id: str) -> skia.Image:
    data = (EDITOR_ASSET_DIR / f"{asset_id.removeprefix('map-')}.png").read_bytes()
    image = skia.Image.MakeFromEncoded(data)
    if image is None:
        raise ValueError(f"Invalid built-in asset {asset_id}")
    return image


def _vector_path(data: str) -> skia.Path:
    path = skia.Path()
    tokens = iter(data.split())
    commands = {"M": (2, path.moveTo), "L": (2, path.lineTo), "C": (6, path.cubicTo), "Z": (0, path.close)}
    for command in tokens:
        count, draw = commands[command]
        draw(*(float(next(tokens)) for _ in range(count)))
    return path


@lru_cache(maxsize=96)
def _asset_svg(asset_id: str, variant: int) -> str:
    filename = f"{asset_id.removeprefix('map-')}-{variant}.svg"
    return (EDITOR_ASSET_DIR / filename).read_text(encoding="utf-8")


@lru_cache(maxsize=96)
def _asset_picture(asset_id: str, variant: int) -> skia.Picture:
    # The catalog exporter emits only matrix groups and explicitly styled paths.
    svg = ElementTree.fromstring(_asset_svg(asset_id, variant))
    x, y, width, height = map(float, svg.attrib["viewBox"].split())
    recorder = skia.PictureRecorder()
    canvas = recorder.beginRecording(skia.Rect.MakeWH(width, height))
    canvas.translate(-x, -y)
    caps = {"butt": skia.Paint.kButt_Cap, "round": skia.Paint.kRound_Cap, "square": skia.Paint.kSquare_Cap}
    joins = {"miter": skia.Paint.kMiter_Join, "round": skia.Paint.kRound_Join, "bevel": skia.Paint.kBevel_Join}
    for group in svg:
        a, b, c, d, tx, ty = map(float, group.attrib["transform"][7:-1].split())
        matrix = skia.Matrix()
        matrix.setAll(a, c, tx, b, d, ty, 0, 0, 1)
        canvas.save()
        canvas.concat(matrix)
        for element in group:
            attributes = element.attrib
            path = _vector_path(attributes["d"])
            if attributes.get("fill-rule") == "evenodd":
                path.setFillType(skia.PathFillType.kEvenOdd)
            stroke = "stroke" in attributes
            mode = "stroke" if stroke else "fill"
            color = int(attributes[mode][1:], 16) | (round(255 * float(attributes[f"{mode}-opacity"])) << 24)
            if stroke:
                paint = skia.Paint(
                    AntiAlias=True, Color=color, Style=skia.Paint.kStroke_Style,
                    StrokeWidth=float(attributes["stroke-width"]),
                    StrokeCap=caps[attributes["stroke-linecap"]],
                    StrokeJoin=joins[attributes["stroke-linejoin"]],
                    StrokeMiter=float(attributes["stroke-miterlimit"]),
                )
            else:
                paint = skia.Paint(AntiAlias=True, Color=color)
            canvas.drawPath(path, paint)
        canvas.restore()
    return recorder.finishRecordingAsPicture()


def _placements(project: dict):
    structure = project["structure"]
    min_x, min_y, _, _ = structure["mapBounds"]
    for item in structure.get("objects", []):
        asset_id = item["type"]
        if asset_id not in EDITOR_ASSETS:
            continue
        asset = EDITOR_ASSETS[asset_id]
        variant = item.get("variant", 0)
        size = editor_asset_dimensions(asset_id, variant)
        rotation = item["rotation"]
        cols = max(cell[0] for cell in item["cells"]) - item["x"] + 1
        rows = max(cell[1] for cell in item["cells"]) - item["y"] + 1
        local_cols, local_rows = (rows, cols) if rotation % 2 else (cols, rows)
        scale = min(1, local_cols / size["width"], local_rows / size["height"])
        width, height = size["width"] * CELL_SIZE * scale, size["height"] * CELL_SIZE * scale
        x = (item["x"] - min_x + cols / 2) * CELL_SIZE
        y = (item["y"] - min_y + rows / 2) * CELL_SIZE
        variant_count = len(asset.get("variants", []))
        yield asset_id, variant % variant_count if variant_count else None, x, y, rotation * 90, width, height, scale


def draw_editor_assets(
    canvas: skia.Canvas, project: dict, transform: skia.Matrix, *, raster_only: bool = False
) -> None:
    for asset_id, variant, x, y, rotation, width, height, scale in _placements(project):
        if raster_only and variant is not None:
            continue
        canvas.save()
        canvas.concat(transform)
        canvas.translate(x, y)
        canvas.rotate(rotation)
        if variant is not None:
            canvas.translate(-width / 2, -height / 2)
            canvas.scale(scale, scale)
            canvas.drawPicture(_asset_picture(asset_id, variant))
        else:
            canvas.drawImageRect(_asset_image(asset_id), skia.Rect.MakeXYWH(-width / 2, -height / 2, width, height))
        canvas.restore()


def editor_assets_svg(project: dict, grid_size: int, padding: int) -> str:
    definitions = {}
    instances = []
    for asset_id, variant, x, y, rotation, width, height, scale in _placements(project):
        if variant is None:
            continue
        element_id = f"editor-asset-{asset_id}-{variant}"
        if element_id not in definitions:
            definitions[element_id] = f'<g id="{element_id}">{_asset_svg(asset_id, variant)}</g>'
        transform = f"translate({x} {y}) rotate({rotation}) translate({-width / 2} {-height / 2}) scale({scale})"
        instances.append(f'<use xlink:href="#{element_id}" transform="{transform}"/>')
    if not instances:
        return ""
    transform = f"translate({padding} {padding}) scale({grid_size / CELL_SIZE})"
    return f'<defs>{"".join(definitions.values())}</defs><g transform="{transform}">{"".join(instances)}</g>'
