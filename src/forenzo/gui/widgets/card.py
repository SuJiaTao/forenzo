from collections.abc import Callable
from typing import override

from PySide6.QtCore import QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from forenzo.gui.media.image import find_cover_source_rect
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, CARD_OBJECT_NAME, CARD_PADDING, LAYOUT_GAP
from forenzo.gui.widgets.constants import BANNER_HEIGHT, CARD_ICON_SIZE
from forenzo.gui.widgets.icon_label import IconLabel
from forenzo.gui.widgets.title_block import TitleBlock


class Card(QFrame):
    def __init__(
        self,
        build_icon: Callable[[int], IconLabel],
        title: TitleBlock,
        corner: QWidget,
        body: QWidget,
        *,
        banner_color: QColor | None = None,
        banner_action: QWidget | None = None,
        footer: QWidget | None = None,
    ) -> None:
        super().__init__()
        self.setObjectName(CARD_OBJECT_NAME)
        icon = build_icon(CARD_ICON_SIZE if banner_color is None else 2 * title.measure_title_height())
        self._icon = icon
        self._corner = corner
        self._banner_action = banner_action
        self._banner_color = banner_color
        self._banner_image: QImage | None = None
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setSpacing(LAYOUT_GAP)
        if banner_color is None:
            layout.setContentsMargins(inset, inset, inset, inset)
            header.addWidget(icon)
            header.addWidget(title, 1)
            header.addWidget(corner, 0, Qt.AlignmentFlag.AlignTop)
        else:
            layout.setContentsMargins(inset, CARD_BORDER_WIDTH + BANNER_HEIGHT + LAYOUT_GAP, inset, inset)
            for overlay in (icon, corner, banner_action):
                if overlay is not None:
                    overlay.setParent(self)
            corner.resize(corner.sizeHint())
            header.addSpacing(icon.width() + LAYOUT_GAP)
            header.addWidget(title, 1)
        layout.addLayout(header)
        for section in (body, footer):
            if section is not None:
                layout.addWidget(section)

    def show_banner_image(self, image: QImage) -> None:
        self._banner_image = image
        self.update()

    def show_banner_color(self, color: QColor) -> None:
        self._banner_color = color
        self.update()

    @property
    def icon(self) -> IconLabel:
        return self._icon

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._banner_color is None:
            return
        left = CARD_BORDER_WIDTH + CARD_PADDING
        right = self.width() - left
        banner_bottom = CARD_BORDER_WIDTH + BANNER_HEIGHT
        self._icon.move(left, banner_bottom - self._icon.height() // 2)
        self._corner.move(right - self._corner.width(), CARD_BORDER_WIDTH + CARD_PADDING)
        if self._banner_action is not None:
            self._banner_action.move(right - self._banner_action.width(), banner_bottom - CARD_PADDING - self._banner_action.height())

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        if self._banner_color is None:
            return
        inner = QRectF(self.rect()).adjusted(CARD_BORDER_WIDTH, CARD_BORDER_WIDTH, -CARD_BORDER_WIDTH, -CARD_BORDER_WIDTH)
        outline = QPainterPath()
        outline.addRoundedRect(inner, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH)
        banner = QRectF(inner.left(), inner.top(), inner.width(), BANNER_HEIGHT)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.setClipPath(outline)
        if self._banner_image is None:
            painter.fillRect(banner, self._banner_color)
        else:
            painter.drawImage(banner, self._banner_image, find_cover_source_rect(QSizeF(self._banner_image.size()), banner.size()))
