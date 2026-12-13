from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from forenzo.gui.identicon.paint import render_identicon_image
from forenzo.gui.media.image import render_avatar_image
from forenzo.gui.shared.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, IDENTICON_OBJECT_NAME


def build_identicon_label(pubkey: bytes, size: int) -> QLabel:
    identicon = QLabel()
    identicon.setObjectName(IDENTICON_OBJECT_NAME)
    identicon.setFixedSize(size, size)
    identicon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    inner_size = size - 2 * CARD_BORDER_WIDTH
    image = render_identicon_image(pubkey, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, identicon.devicePixelRatioF())
    identicon.setPixmap(QPixmap.fromImage(image))
    return identicon


def show_avatar_image(label: QLabel, image: QImage) -> None:
    inner_size = label.width() - 2 * CARD_BORDER_WIDTH
    label.setPixmap(QPixmap.fromImage(render_avatar_image(image, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, label.devicePixelRatioF())))
