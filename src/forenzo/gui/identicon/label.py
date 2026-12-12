from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from forenzo.gui.identicon.paint import render_identicon_image
from forenzo.gui.media.image import render_avatar_image
from forenzo.gui.shared.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, IDENTICON_OBJECT_NAME, IDENTICON_SIZE


def build_identicon_label(pubkey: bytes) -> QLabel:
    identicon = QLabel()
    identicon.setObjectName(IDENTICON_OBJECT_NAME)
    identicon.setFixedSize(IDENTICON_SIZE, IDENTICON_SIZE)
    identicon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    inner_size = IDENTICON_SIZE - 2 * CARD_BORDER_WIDTH
    image = render_identicon_image(pubkey, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, identicon.devicePixelRatioF())
    identicon.setPixmap(QPixmap.fromImage(image))
    return identicon


def show_avatar_image(label: QLabel, image: QImage) -> None:
    inner_size = IDENTICON_SIZE - 2 * CARD_BORDER_WIDTH
    label.setPixmap(QPixmap.fromImage(render_avatar_image(image, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, label.devicePixelRatioF())))
