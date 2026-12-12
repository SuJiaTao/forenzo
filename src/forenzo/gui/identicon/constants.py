from typing import Final

from forenzo.core.identicon.model import TileCorner

IDENTICON_BACKGROUND: Final = "#f0f0f0"
IDENTICON_CACHE_SIZE: Final = 4096
QUARTER_SPAN: Final = 90 * 16
CORNER_START_ANGLES: Final = {
    TileCorner.TOP_LEFT: -90 * 16,
    TileCorner.TOP_RIGHT: 180 * 16,
    TileCorner.BOTTOM_LEFT: 0,
    TileCorner.BOTTOM_RIGHT: 90 * 16,
}
CORNER_OFFSETS: Final = {
    TileCorner.TOP_LEFT: (0, 0),
    TileCorner.TOP_RIGHT: (1, 0),
    TileCorner.BOTTOM_LEFT: (0, 1),
    TileCorner.BOTTOM_RIGHT: (1, 1),
}
