from typing import override

from PySide6.QtCore import QRectF, QSizeF
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QWidget

from forenzo.gui.media.image import find_cover_source_rect
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_PADDING
from forenzo.gui.ui.constants import BANNER_HEIGHT


class BannerStrip(QWidget):
    def __init__(self, color: QColor, overlay: QWidget) -> None:
        super().__init__()
        self._color = color
        self._image: QImage | None = None
        self._overlay = overlay
        overlay.setParent(self)
        self.setFixedHeight(BANNER_HEIGHT)

    def show_banner_image(self, image: QImage) -> None:
        self._image = image
        self.update()

    def show_banner_color(self, color: QColor) -> None:
        self._color = color
        self.update()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._overlay.move(self.width() - self._overlay.width() - CARD_PADDING, self.height() - self._overlay.height() - CARD_PADDING)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        bounds = QRectF(self.rect())
        outline = QPainterPath()
        outline.addRoundedRect(bounds, CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipPath(outline)
        if self._image is None:
            painter.fillRect(bounds, self._color)
        else:
            painter.drawImage(bounds, self._image, find_cover_source_rect(QSizeF(self._image.size()), bounds.size()))
