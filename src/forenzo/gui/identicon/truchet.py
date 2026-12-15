from typing import Final, override

from PySide6.QtCore import QRectF
from PySide6.QtGui import QPainter

from forenzo.core.shared.model import HsvColor
from forenzo.gui.identicon.constants import CORNER_OFFSETS, CORNER_START_DEGREES, GRID_SIZE, PIE_ANGLE_SCALE, QUARTER_DEGREES
from forenzo.gui.identicon.derive import derive_identicon_spec, get_wrapped_corners
from forenzo.gui.identicon.paint import convert_hsv_color
from forenzo.gui.identicon.style import IdenticonStyle


class TruchetIdenticonStyle(IdenticonStyle):
    @override
    def derive_identicon_base(self, seed: bytes) -> HsvColor:
        return derive_identicon_spec(seed).base

    @override
    def paint_identicon(self, painter: QPainter, seed: bytes) -> None:
        spec = derive_identicon_spec(seed)
        tile_size = 1 / GRID_SIZE
        for index, tile in enumerate(spec.tiles):
            row, column = divmod(index, GRID_SIZE)
            painter.setBrush(convert_hsv_color(tile.band))
            painter.drawRect(QRectF(column * tile_size, row * tile_size, tile_size, tile_size))
        for index, tile in enumerate(spec.tiles):
            row, column = divmod(index, GRID_SIZE)
            for corner, color in zip(get_wrapped_corners(flipped=tile.flipped), tile.discs, strict=True):
                offset_x, offset_y = CORNER_OFFSETS[corner]
                bounds = QRectF((column + offset_x - 0.5) * tile_size, (row + offset_y - 0.5) * tile_size, tile_size, tile_size)
                painter.setBrush(convert_hsv_color(color))
                painter.drawPie(bounds, round(CORNER_START_DEGREES[corner] * PIE_ANGLE_SCALE), round(QUARTER_DEGREES * PIE_ANGLE_SCALE))


TRUCHET_IDENTICON_STYLE: Final = TruchetIdenticonStyle()
