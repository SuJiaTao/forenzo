from typing import Final

from forenzo.core.identicon.model import TileCorner

GRID_SIZE: Final = 4
PUBKEY_LENGTH: Final = 32
HUE_SLICE: Final = slice(0, 2)
HUE_RANGE: Final = 1 << 16
SHADE_BYTE: Final = 2
PATTERN_SLICE: Final = slice(4, 6)
SATURATION_MIN: Final = 0.45
SATURATION_MAX: Final = 0.85
SATURATION_LEVELS: Final = 15
VALUE_MIN: Final = 0.60
VALUE_MAX: Final = 0.90
VALUE_LEVELS: Final = 3
HUE_JITTER_BYTE: Final = 0
VALUE_JITTER_BYTE: Final = 2
HUE_JITTER: Final = 60 / 360
VALUE_JITTER: Final = 0.25
JITTERED_VALUE_MIN: Final = 0.40
JITTERED_VALUE_MAX: Final = 0.85
LUMINANCE_WEIGHTS: Final = (0.2126, 0.7152, 0.0722)
CONTRAST_LUMINANCE_THRESHOLD: Final = 0.179
DARK_TEXT_COLOR: Final = "#000000"
LIGHT_TEXT_COLOR: Final = "#ffffff"
QUARTER_DEGREES: Final = 90.0
CORNER_START_DEGREES: Final = {
    TileCorner.TOP_LEFT: -90.0,
    TileCorner.TOP_RIGHT: 180.0,
    TileCorner.BOTTOM_LEFT: 0.0,
    TileCorner.BOTTOM_RIGHT: 90.0,
}
CORNER_OFFSETS: Final = {
    TileCorner.TOP_LEFT: (0, 0),
    TileCorner.TOP_RIGHT: (1, 0),
    TileCorner.BOTTOM_LEFT: (0, 1),
    TileCorner.BOTTOM_RIGHT: (1, 1),
}
