from typing import override

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen, QResizeEvent
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.gui.shared.constants import CARD_BORDER_COLOR, CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, CARD_PADDING
from forenzo.gui.users.constants import BANNER_HEIGHT


class BannerFrame(QWidget):
    def __init__(self, body: QWidget, avatar: QWidget, title: QLabel, banner_color: QColor) -> None:
        super().__init__()
        self._avatar = avatar
        self._title = title
        self._banner_color = banner_color
        for overlay in (avatar, title):
            overlay.setParent(self)
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setContentsMargins(inset, BANNER_HEIGHT + avatar.height() // 2 + CARD_PADDING, inset, inset)
        layout.addWidget(body)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        indent = CARD_BORDER_RADIUS + CARD_PADDING
        self._avatar.move(indent, BANNER_HEIGHT - self._avatar.height() // 2)
        title_left = indent + self._avatar.width() + CARD_PADDING
        self._title.setGeometry(title_left, 0, max(0, self.width() - title_left - indent), BANNER_HEIGHT)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        half = CARD_BORDER_WIDTH / 2
        border = QRectF(self.rect()).adjusted(half, half, -half, -half)
        outline = QPainterPath()
        outline.addRoundedRect(border, CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipPath(outline)
        painter.fillRect(QRectF(border.left(), border.top(), border.width(), BANNER_HEIGHT), self._banner_color)
        painter.setClipping(False)
        painter.setPen(QPen(QColor(CARD_BORDER_COLOR), CARD_BORDER_WIDTH))
        painter.drawPath(outline)
