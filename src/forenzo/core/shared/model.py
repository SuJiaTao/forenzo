from dataclasses import dataclass
from enum import Enum, auto


class TextTone(Enum):
    DARK = auto()
    LIGHT = auto()


@dataclass(frozen=True, slots=True)
class HsvColor:
    hue: float
    saturation: float
    value: float


type FilterQuery = dict[str, list[str]]
