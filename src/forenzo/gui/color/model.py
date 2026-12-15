from dataclasses import dataclass
from enum import Enum, auto

type Rgb = tuple[float, float, float]
type Matrix = tuple[Rgb, Rgb, Rgb]


class TextTone(Enum):
    DARK = auto()
    LIGHT = auto()


@dataclass(frozen=True, slots=True)
class HsvColor:
    hue: float
    saturation: float
    value: float


@dataclass(frozen=True, slots=True)
class Oklch:
    lightness: float
    chroma: float
    hue: float
