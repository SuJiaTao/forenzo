from typing import override

from PySide6.QtCore import QRectF
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPen, QRegion, QResizeEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.gui.shared.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, CARD_OVERLAY_GAP, CARD_PADDING
from forenzo.gui.theme.current import current_theme


class CardFrame(QWidget):
    def __init__(self, body: QWidget, header: QWidget, corner: QWidget) -> None:
        super().__init__()
        self._header = header
        self._corner = corner
        for overlay in (header, corner):
            overlay.setParent(self)
            overlay.resize(overlay.sizeHint())
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setContentsMargins(inset, header.height() + CARD_PADDING, inset, corner.height() + CARD_PADDING)
        layout.addWidget(body)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        indent = CARD_BORDER_RADIUS + CARD_PADDING
        self._header.move(indent, 0)
        self._corner.move(self.width() - indent - self._corner.width(), self.height() - self._corner.height())

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        clip = QRegion(self.rect())
        for overlay in (self._header, self._corner):
            clip = clip.subtracted(QRegion(overlay.geometry().adjusted(-CARD_OVERLAY_GAP, 0, CARD_OVERLAY_GAP, 0)))
        half = CARD_BORDER_WIDTH / 2
        border = QRectF(self.rect()).adjusted(half, self._header.height() / 2, -half, -self._corner.height() / 2)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setClipRegion(clip)
        painter.setPen(QPen(QColor(current_theme().card_border), CARD_BORDER_WIDTH))
        painter.drawRoundedRect(border, CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
