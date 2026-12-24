from functools import partial

from PySide6.QtGui import QColor, QImage

from forenzo.gui.identicon.request import build_identicon_request
from forenzo.gui.identicon.style import IdenticonStyle
from forenzo.gui.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.gui.media.image import render_avatar_image
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH
from forenzo.gui.widgets.icon_label import IconLabel


def build_identicon_label(style: IdenticonStyle, seed: bytes, size: int, *, glyph: str | None = None) -> IconLabel:
    return IconLabel(size, partial(build_identicon_request, style, seed, glyph))


def pick_identicon_banner_color(seed: bytes) -> QColor:
    base = TRUCHET_IDENTICON_STYLE.derive_identicon_base(seed)
    return QColor.fromHsvF(base.hue, base.saturation, base.value)


def show_avatar_image(label: IconLabel, image: QImage) -> None:
    inner_size = label.width() - 2 * CARD_BORDER_WIDTH
    label.show_icon_image(render_avatar_image(image, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, label.devicePixelRatioF()))
