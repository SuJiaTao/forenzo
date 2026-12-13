from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF

from forenzo.core.identicon.model import FilledPolygon, HsvColor, IdenticonDrawing
from forenzo.core.identicon.style import IdenticonStyle
from forenzo.gui.identicon.constants import IDENTICON_BACKGROUND, IDENTICON_CACHE_SIZE, PIE_ANGLE_SCALE, SEAM_PEN_WIDTH


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_identicon_image(style: IdenticonStyle, seed: bytes, size: int, radius: float, pixel_ratio: float) -> QImage:
    return paint_identicon_drawing(style.derive_identicon_drawing(seed), size, radius, pixel_ratio)


def paint_identicon_drawing(drawing: IdenticonDrawing, size: int, radius: float, pixel_ratio: float) -> QImage:
    image = QImage(round(size * pixel_ratio), round(size * pixel_ratio), QImage.Format.Format_ARGB32_Premultiplied)
    image.setDevicePixelRatio(pixel_ratio)
    image.fill(Qt.GlobalColor.transparent)
    outline = QPainterPath()
    outline.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setClipPath(outline)
    for shape in drawing.shapes:
        color = _to_qcolor(shape.color)
        painter.setBrush(color)
        if isinstance(shape, FilledPolygon):
            painter.setPen(QPen(color, SEAM_PEN_WIDTH))
            painter.drawPolygon(QPolygonF([QPointF(x * size, y * size) for x, y in shape.points]))
        else:
            painter.setPen(Qt.PenStyle.NoPen)
            center_x, center_y, radius_px = shape.center[0] * size, shape.center[1] * size, shape.radius * size
            bounds = QRectF(center_x - radius_px, center_y - radius_px, 2 * radius_px, 2 * radius_px)
            painter.drawPie(bounds, round(shape.start_degrees * PIE_ANGLE_SCALE), round(shape.span_degrees * PIE_ANGLE_SCALE))
    painter.end()
    return image


def _to_qcolor(color: HsvColor | None) -> QColor:
    if color is None:
        return QColor(IDENTICON_BACKGROUND)
    return QColor.fromHsvF(color.hue, color.saturation, color.value)
