from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QPolygonF

from forenzo.core.identicon.model import FilledPolygon, HsvColor, IdenticonDrawing
from forenzo.core.identicon.style import IdenticonStyle
from forenzo.gui.identicon.constants import IDENTICON_CACHE_SIZE, PIE_ANGLE_SCALE, SUPERSAMPLE_FACTOR
from forenzo.gui.theme.current import current_theme


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_identicon_image(style: IdenticonStyle, seed: bytes, size: int, radius: float, pixel_ratio: float) -> QImage:
    return paint_identicon_drawing(style.derive_identicon_drawing(seed), size, radius, pixel_ratio)


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_outlined_identicon_image(
    style: IdenticonStyle, seed: bytes, size: int, radius: float, pixel_ratio: float, outline: tuple[str, int]
) -> QImage:
    image = render_identicon_image(style, seed, size, radius, pixel_ratio).copy()
    color, width = outline
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(QPen(QColor(color), width))
    inset = width / 2
    painter.drawRoundedRect(QRectF(inset, inset, size - width, size - width), radius - inset, radius - inset)
    painter.end()
    return image


def paint_identicon_drawing(drawing: IdenticonDrawing, size: int, radius: float, pixel_ratio: float) -> QImage:
    pixels = round(size * pixel_ratio)
    scale = pixels * SUPERSAMPLE_FACTOR
    sample = QImage(scale, scale, QImage.Format.Format_ARGB32_Premultiplied)
    sample.fill(Qt.GlobalColor.transparent)
    outline = QPainterPath()
    outline.addRoundedRect(QRectF(0, 0, scale, scale), radius * scale / size, radius * scale / size)
    painter = QPainter(sample)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setClipPath(outline)
    for shape in drawing.shapes:
        painter.setBrush(_to_qcolor(shape.color))
        if isinstance(shape, FilledPolygon):
            painter.drawPolygon(QPolygonF([QPointF(x * scale, y * scale) for x, y in shape.points]))
        else:
            center_x, center_y, radius_px = shape.center[0] * scale, shape.center[1] * scale, shape.radius * scale
            bounds = QRectF(center_x - radius_px, center_y - radius_px, 2 * radius_px, 2 * radius_px)
            painter.drawPie(bounds, round(shape.start_degrees * PIE_ANGLE_SCALE), round(shape.span_degrees * PIE_ANGLE_SCALE))
    painter.end()
    image = sample.scaled(pixels, pixels, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    image.setDevicePixelRatio(pixel_ratio)
    return image


def _to_qcolor(color: HsvColor | None) -> QColor:
    if color is None:
        return QColor(current_theme().identicon_background)
    return QColor.fromHsvF(color.hue, color.saturation, color.value)
