from dataclasses import dataclass
from enum import Enum, IntEnum, auto


class TileCorner(IntEnum):
    TOP_LEFT = 0
    TOP_RIGHT = 1
    BOTTOM_LEFT = 2
    BOTTOM_RIGHT = 3


class TextTone(Enum):
    DARK = auto()
    LIGHT = auto()


@dataclass(frozen=True, slots=True)
class HsvColor:
    hue: float
    saturation: float
    value: float


@dataclass(frozen=True, slots=True)
class IdenticonTile:
    flipped: bool
    band: HsvColor | None
    discs: tuple[HsvColor | None, HsvColor | None]


@dataclass(frozen=True, slots=True)
class IdenticonSpec:
    base: HsvColor
    tiles: tuple[IdenticonTile, ...]


@dataclass(frozen=True, slots=True)
class FilledPolygon:
    points: tuple[tuple[float, float], ...]
    color: HsvColor | None


@dataclass(frozen=True, slots=True)
class FilledPie:
    center: tuple[float, float]
    radius: float
    start_degrees: float
    span_degrees: float
    color: HsvColor | None


type IdenticonShape = FilledPolygon | FilledPie


@dataclass(frozen=True, slots=True)
class IdenticonDrawing:
    base: HsvColor
    shapes: tuple[IdenticonShape, ...]
