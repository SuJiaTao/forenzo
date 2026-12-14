from collections.abc import Callable
from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPixmap
from PySide6.QtWidgets import QLabel

from forenzo.core.identicon.style import IdenticonStyle
from forenzo.core.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.gui.identicon.paint import render_glyph_identicon_image
from forenzo.gui.media.image import render_avatar_image
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, IDENTICON_OBJECT_NAME


def build_identicon_label(style: IdenticonStyle, seed: bytes, size: int, *, glyph: str | None = None) -> QLabel:
    return build_icon_label(size, partial(render_glyph_identicon_image, style, seed, glyph))


def pick_identicon_banner_color(seed: bytes) -> QColor:
    base = TRUCHET_IDENTICON_STYLE.derive_identicon_drawing(seed).base
    return QColor.fromHsvF(base.hue, base.saturation, base.value)


def build_icon_label(size: int, render_image: Callable[[int, float, float], QImage]) -> QLabel:
    identicon = QLabel()
    identicon.setObjectName(IDENTICON_OBJECT_NAME)
    identicon.setFixedSize(size, size)
    identicon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    inner_size = size - 2 * CARD_BORDER_WIDTH
    identicon.setPixmap(QPixmap.fromImage(render_image(inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, identicon.devicePixelRatioF())))
    return identicon


def show_avatar_image(label: QLabel, image: QImage) -> None:
    inner_size = label.width() - 2 * CARD_BORDER_WIDTH
    label.setPixmap(QPixmap.fromImage(render_avatar_image(image, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, label.devicePixelRatioF())))
