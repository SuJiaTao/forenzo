from functools import lru_cache

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath

from forenzo.core.identicon.constants import GRID_SIZE
from forenzo.core.identicon.derive import derive_identicon_spec, get_wrapped_corners
from forenzo.core.identicon.model import HsvColor, IdenticonSpec, TileCorner
from forenzo.gui.identicon.constants import CORNER_OFFSETS, CORNER_START_ANGLES, IDENTICON_BACKGROUND, IDENTICON_CACHE_SIZE, QUARTER_SPAN


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_identicon_image(pubkey: bytes, size: int, radius: float, pixel_ratio: float) -> QImage:
    return paint_identicon(derive_identicon_spec(pubkey), size, radius, pixel_ratio)


def paint_identicon(spec: IdenticonSpec, size: int, radius: float, pixel_ratio: float) -> QImage:
    image = QImage(round(size * pixel_ratio), round(size * pixel_ratio), QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(pixel_ratio)
    image.fill(Qt.GlobalColor.transparent)
    tile_size = size / GRID_SIZE
    outline = QPainterPath()
    outline.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    for index, tile in enumerate(spec.tiles):
        row, column = divmod(index, GRID_SIZE)
        cell = QRectF(column * tile_size, row * tile_size, tile_size, tile_size)
        painter.setClipPath(outline)
        painter.setClipRect(cell, Qt.ClipOperation.IntersectClip)
        painter.fillRect(cell, _to_qcolor(tile.band))
        for corner, color in zip(get_wrapped_corners(flipped=tile.flipped), tile.discs, strict=True):
            painter.setBrush(_to_qcolor(color))
            painter.drawPie(_find_corner_square(cell, corner), CORNER_START_ANGLES[corner], QUARTER_SPAN)
    painter.end()
    return image


def _find_corner_square(cell: QRectF, corner: TileCorner) -> QRectF:
    offset_x, offset_y = CORNER_OFFSETS[corner]
    side = cell.width()
    return QRectF(cell.left() + offset_x * side - side / 2, cell.top() + offset_y * side - side / 2, side, side)


def _to_qcolor(color: HsvColor | None) -> QColor:
    if color is None:
        return QColor(IDENTICON_BACKGROUND)
    return QColor.fromHsvF(color.hue, color.saturation, color.value)
