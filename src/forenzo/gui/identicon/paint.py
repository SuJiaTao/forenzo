from functools import lru_cache

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFontDatabase, QImage, QPainter, QPainterPath, QPen, QPolygonF

from forenzo.core.identicon.model import FilledPolygon, HsvColor, IdenticonDrawing
from forenzo.core.identicon.style import IdenticonStyle
from forenzo.core.shared.contrast import pick_contrast_text_tone
from forenzo.core.shared.model import TextTone
from forenzo.gui.identicon.constants import GLYPH_SIZE_FRACTION, IDENTICON_CACHE_SIZE, PIE_ANGLE_SCALE, SUPERSAMPLE_FACTOR
from forenzo.gui.theme.current import current_theme


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def _derive_identicon_drawing(style: IdenticonStyle, seed: bytes) -> IdenticonDrawing:
    return style.derive_identicon_drawing(seed)


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_identicon_image(style: IdenticonStyle, seed: bytes, size: int, radius: float, pixel_ratio: float) -> QImage:
    return paint_identicon_drawing(_derive_identicon_drawing(style, seed), size, radius, pixel_ratio)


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


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_glyph_identicon_image(
    style: IdenticonStyle, seed: bytes, glyph: str | None, size: int, radius: float, pixel_ratio: float, outline: tuple[str, int] | None = None
) -> QImage:
    if outline is None:
        base = render_identicon_image(style, seed, size, radius, pixel_ratio)
    else:
        base = render_outlined_identicon_image(style, seed, size, radius, pixel_ratio, outline)
    if glyph is None:
        return base
    return _paint_glyph_on_image(base, glyph, _derive_identicon_drawing(style, seed).base, size)


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_glyph_tile_image(
    color: HsvColor, glyph: str | None, size: int, radius: float, pixel_ratio: float, square: tuple[tuple[float, float], ...]
) -> QImage:
    base = paint_identicon_drawing(IdenticonDrawing(color, (FilledPolygon(square, color),)), size, radius, pixel_ratio)
    return base if glyph is None else _paint_glyph_on_image(base, glyph, color, size)


def parse_hsv_color(text: str) -> HsvColor:
    color = QColor(text)
    return HsvColor(max(color.hsvHueF(), 0.0), color.hsvSaturationF(), color.valueF())


def _paint_glyph_on_image(base: QImage, glyph: str, background: HsvColor, size: int) -> QImage:
    image = base.copy()
    theme = current_theme()
    tone = pick_contrast_text_tone(background)
    font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    font.setBold(True)
    font.setPixelSize(max(1, round(size * GLYPH_SIZE_FRACTION)))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setFont(font)
    painter.setPen(QColor(theme.text_dark if tone is TextTone.DARK else theme.text_light))
    painter.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, glyph)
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
