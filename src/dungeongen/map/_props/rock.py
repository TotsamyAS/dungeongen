import math
import random
import skia
from typing import List, TYPE_CHECKING

from dungeongen.graphics.shapes import Circle, Rectangle, Shape
from dungeongen.graphics.aliases import Point
from dungeongen.constants import CELL_SIZE
from dungeongen.map.enums import Layers, RockType
from dungeongen.map._props.prop import Prop, PropType
from dungeongen.graphics.rotation import Rotation
from dungeongen.map_assets import MAP_ASSETS

if TYPE_CHECKING:
    from dungeongen.map.map import Map
    from dungeongen.map.mapelement import MapElement

# Rock size ranges as fraction of grid cell
SMALL_ROCK_MIN_SIZE = 1/16
SMALL_ROCK_MAX_SIZE = 1/10
MEDIUM_ROCK_MIN_SIZE = 1/10
MEDIUM_ROCK_MAX_SIZE = 1/6

ROCK_PROP_TYPE = PropType(is_decoration=True)
ROCK_ASSET = MAP_ASSETS["rock"]

class Rock(Prop):
    """A rock prop with irregular circular shape."""
    
    def __init__(
        self,
        center: Point,
        radius: float,
        rotation: Rotation = Rotation.ROT_0,
        *,
        outline: list[Point] | None = None,
    ) -> None:
        """Initialize a rock with position and size.
        
        Args:
            center: Center position in map coordinates (center_x, center_y)
            radius: Final rock radius in drawing units (including any size variations)
            rotation: Orientation of the rock artwork
            outline: Saved local outline in drawing units, if available
        """
        # Store rock-specific properties first
        self._radius = radius
        
        # Create boundary shape centered at origin with exact radius
        boundary = Circle(0, 0, radius)
        
        # Initialize base class
        super().__init__(ROCK_PROP_TYPE, center, boundary_shape=boundary, rotation=rotation)
        
        # Generate perturbed control points in local coordinates
        self._control_points = outline if outline is not None else self._generate_control_points()
    
    def _generate_control_points(self) -> List[Point]:
        """Vary the shared silhouette while retaining the seeded generation sequence."""
        points = []
        for x, y in ROCK_ASSET["outline"]:
            radius = self._radius * math.hypot(x, y) * random.uniform(0.9, 1.1)
            angle = math.atan2(y, x) + random.uniform(-0.04, 0.04)
            points.append((radius * math.cos(angle), radius * math.sin(angle)))
        return points

    def _outline_path(self, scale: float = 1, offset_x: float = 0, offset_y: float = 0) -> skia.Path:
        path = skia.Path()
        first, *rest = self._control_points
        path.moveTo(first[0] * scale + offset_x, first[1] * scale + offset_y)
        for x, y in rest:
            path.lineTo(x * scale + offset_x, y * scale + offset_y)
        path.close()
        return path

    def _draw_content(self, canvas: skia.Canvas, bounds: Rectangle, layer: Layers = Layers.PROPS) -> None:
        if layer != Layers.PROPS:
            return

        outline = self._outline_path()
        canvas.drawPath(outline, skia.Paint(AntiAlias=True, Color=self.options.prop_light_color))
        dx, dy = ROCK_ASSET["faceOffset"]
        face = self._outline_path(ROCK_ASSET["faceScale"], dx * self._radius, dy * self._radius)
        canvas.drawPath(face, skia.Paint(AntiAlias=True, Color=self.options.prop_fill_color))
        canvas.drawPath(outline, skia.Paint(
            AntiAlias=True,
            Style=skia.Paint.kStroke_Style,
            StrokeWidth=max(1, self._radius * ROCK_ASSET["strokeRadiusRatio"]),
            Color=self.options.prop_outline_color,
            StrokeJoin=skia.Paint.kRound_Join,
        ))

    @classmethod
    def create_small(cls) -> 'Rock':
        """Create a small rock."""
        radius = random.uniform(SMALL_ROCK_MIN_SIZE, SMALL_ROCK_MAX_SIZE) * CELL_SIZE
        return cls((0, 0), radius)
        
    @classmethod
    def create_medium(cls) -> 'Rock':
        """Create a medium rock."""
        radius = random.uniform(MEDIUM_ROCK_MIN_SIZE, MEDIUM_ROCK_MAX_SIZE) * CELL_SIZE
        return cls((0, 0), radius)
        
    @classmethod
    def create_large(cls) -> 'Rock':
        """Create a large rock."""
        radius = random.uniform(MEDIUM_ROCK_MAX_SIZE, MEDIUM_ROCK_MAX_SIZE * 1.5) * CELL_SIZE
        return cls((0, 0), radius)
