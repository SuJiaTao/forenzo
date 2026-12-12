from dataclasses import dataclass
from enum import IntEnum


class TileCorner(IntEnum):
    TOP_LEFT = 0
    TOP_RIGHT = 1
    BOTTOM_LEFT = 2
    BOTTOM_RIGHT = 3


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
