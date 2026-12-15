from collections.abc import Callable
from functools import lru_cache

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFontDatabase, QImage, QPainter, QPainterPath, QPen

from forenzo.core.shared.contrast import pick_contrast_text_tone
from forenzo.core.shared.model import HsvColor, TextTone
from forenzo.gui.identicon.constants import GLYPH_SIZE_FRACTION, IDENTICON_CACHE_SIZE, SUPERSAMPLE_FACTOR
from forenzo.gui.identicon.style import IdenticonStyle
from forenzo.gui.theme.current import current_theme


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_identicon_image(style: IdenticonStyle, seed: bytes, size: int, radius: float, pixel_ratio: float) -> QImage:
    return _paint_identicon_image(lambda painter: style.paint_identicon(painter, seed), size, radius, pixel_ratio)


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
    return _paint_glyph_on_image(base, glyph, style.derive_identicon_base(seed), size)


@lru_cache(maxsize=IDENTICON_CACHE_SIZE)
def render_glyph_tile_image(color: HsvColor, glyph: str | None, size: int, radius: float, pixel_ratio: float) -> QImage:
    base = _paint_identicon_image(lambda painter: painter.fillRect(QRectF(0, 0, 1, 1), convert_hsv_color(color)), size, radius, pixel_ratio)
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


def convert_hsv_color(color: HsvColor | None) -> QColor:
    if color is None:
        return QColor(current_theme().identicon_background)
    return QColor.fromHsvF(color.hue, color.saturation, color.value)


def _paint_identicon_image(paint: Callable[[QPainter], None], size: int, radius: float, pixel_ratio: float) -> QImage:
    pixels = round(size * pixel_ratio)
    scale = pixels * SUPERSAMPLE_FACTOR
    sample = QImage(scale, scale, QImage.Format.Format_ARGB32_Premultiplied)
    sample.fill(Qt.GlobalColor.transparent)
    outline = QPainterPath()
    outline.addRoundedRect(QRectF(0, 0, scale, scale), radius * scale / size, radius * scale / size)
    painter = QPainter(sample)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setClipPath(outline)
    painter.scale(scale, scale)
    paint(painter)
    painter.end()
    image = sample.scaled(pixels, pixels, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
    image.setDevicePixelRatio(pixel_ratio)
    return image
