from typing import override

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPaintEvent, QPen, QRegion, QResizeEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.gui.shared.constants import CARD_BORDER_COLOR, CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, CARD_OVERLAY_GAP, CARD_PADDING
from forenzo.gui.users.constants import BANNER_HEIGHT


class BannerFrame(QWidget):
    def __init__(self, body: QWidget, avatar: QWidget, title: QWidget, corner: QWidget, banner_color: QColor) -> None:
        super().__init__()
        self._avatar = avatar
        self._title = title
        self._corner = corner
        self._banner_color = banner_color
        for overlay in (avatar, title, corner):
            overlay.setParent(self)
        corner.resize(corner.sizeHint())
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setContentsMargins(inset, BANNER_HEIGHT + avatar.height() // 2 + CARD_PADDING, inset, corner.height() + CARD_PADDING)
        layout.addWidget(body)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        indent = CARD_BORDER_RADIUS + CARD_PADDING
        self._avatar.move(indent, BANNER_HEIGHT - self._avatar.height() // 2)
        title_left = indent + self._avatar.width() + CARD_PADDING
        self._title.setGeometry(title_left, 0, max(0, self.width() - title_left - indent), BANNER_HEIGHT)
        self._corner.move(self.width() - indent - self._corner.width(), self.height() - self._corner.height())

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        half = CARD_BORDER_WIDTH / 2
        border = QRectF(self.rect()).adjusted(half, half, -half, -self._corner.height() / 2)
        outline = QPainterPath()
        outline.addRoundedRect(border, CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipPath(outline)
        painter.fillRect(QRectF(border.left(), border.top(), border.width(), BANNER_HEIGHT), self._banner_color)
        painter.setClipRegion(QRegion(self.rect()).subtracted(QRegion(self._corner.geometry().adjusted(-CARD_OVERLAY_GAP, 0, CARD_OVERLAY_GAP, 0))))
        painter.setPen(QPen(QColor(CARD_BORDER_COLOR), CARD_BORDER_WIDTH))
        painter.drawPath(outline)
