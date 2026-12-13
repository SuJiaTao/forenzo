from typing import override

from PySide6.QtCore import QRectF, QSizeF
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPaintEvent, QPen, QRegion, QResizeEvent
from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.gui.media.image import find_cover_source_rect
from forenzo.gui.shared.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, CARD_OVERLAY_GAP, CARD_PADDING
from forenzo.gui.theme.current import current_theme
from forenzo.gui.users.constants import BANNER_HEIGHT


class BannerFrame(QWidget):
    def __init__(self, body: QWidget, avatar: QWidget, title: QWidget, action: QWidget, corner: QWidget, banner_color: QColor) -> None:
        super().__init__()
        self._avatar = avatar
        self._title = title
        self._action = action
        self._corner = corner
        self._banner_color = banner_color
        self._banner_image: QImage | None = None
        for overlay in (avatar, title, action, corner):
            overlay.setParent(self)
        corner.resize(corner.sizeHint())
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setContentsMargins(inset, BANNER_HEIGHT + avatar.height() // 2 + CARD_PADDING, inset, corner.height() + CARD_PADDING)
        layout.addWidget(body)

    def show_banner_image(self, image: QImage) -> None:
        self._banner_image = image
        self.update()

    def show_banner_color(self, color: QColor) -> None:
        self._banner_color = color
        self.update()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        indent = CARD_BORDER_RADIUS + CARD_PADDING
        self._avatar.move(indent, BANNER_HEIGHT - self._avatar.height() // 2)
        title_left = indent + self._avatar.width() + CARD_PADDING
        self._title.setGeometry(title_left, 0, max(0, self.width() - title_left - indent - self._action.width() - CARD_PADDING), BANNER_HEIGHT)
        self._action.move(self.width() - indent - self._action.width(), (BANNER_HEIGHT - self._action.height()) // 2)
        self._corner.move(self.width() - indent - self._corner.width(), self.height() - self._corner.height())

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        half = CARD_BORDER_WIDTH / 2
        border = QRectF(self.rect()).adjusted(half, half, -half, -self._corner.height() / 2)
        outline = QPainterPath()
        outline.addRoundedRect(border, CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipPath(outline)
        banner = QRectF(border.left(), border.top(), border.width(), BANNER_HEIGHT)
        if self._banner_image is None:
            painter.fillRect(banner, self._banner_color)
        else:
            painter.drawImage(banner, self._banner_image, find_cover_source_rect(QSizeF(self._banner_image.size()), banner.size()))
        painter.setClipRegion(QRegion(self.rect()).subtracted(QRegion(self._corner.geometry().adjusted(-CARD_OVERLAY_GAP, 0, CARD_OVERLAY_GAP, 0))))
        painter.setPen(QPen(QColor(current_theme().card_border), CARD_BORDER_WIDTH))
        painter.drawPath(outline)
