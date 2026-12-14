from enum import Enum, auto


class TextTone(Enum):
    DARK = auto()
    LIGHT = auto()


type FilterQuery = dict[str, list[str]]
