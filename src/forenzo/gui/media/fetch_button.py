from typing import override

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPaintEvent
from PySide6.QtWidgets import QAbstractButton

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.core.media.model import MediaFetchStatus
from forenzo.gui.media.constants import (
    FETCH_ICON_NAME,
    FETCH_TOOLTIP,
    FETCHING_ICON_NAME,
    FETCHING_TOOLTIP,
    MEDIA_BUTTON_SIZE,
    MEDIA_ICON_SIZE,
    MEDIA_STATUS_ICONS,
    MEDIA_STATUS_TOOLTIP,
)
from forenzo.gui.theme.current import current_theme


class MediaFetchButton(QAbstractButton):
    def __init__(self) -> None:
        super().__init__()
        self._icon = load_bootstrap_icon(FETCH_ICON_NAME)
        self.setFixedSize(MEDIA_BUTTON_SIZE, MEDIA_BUTTON_SIZE)
        self.setToolTip(FETCH_TOOLTIP)

    def show_media_fetching(self) -> None:
        self.setEnabled(False)
        self._icon = load_bootstrap_icon(FETCHING_ICON_NAME)
        self.setToolTip(FETCHING_TOOLTIP)
        self.update()

    def show_media_fetch_status(self, status: MediaFetchStatus, detail: str) -> None:
        if status is MediaFetchStatus.OK:
            self.hide()
            return
        self._icon = load_bootstrap_icon(MEDIA_STATUS_ICONS[status])
        self.setToolTip(MEDIA_STATUS_TOOLTIP.format(status=status.value, detail=detail))
        self.update()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(current_theme().media_disc))
        painter.drawEllipse(QRectF(self.rect()))
        target = QRectF(0, 0, MEDIA_ICON_SIZE, MEDIA_ICON_SIZE)
        target.moveCenter(QRectF(self.rect()).center())
        self._icon.paint(painter, target.toRect(), Qt.AlignmentFlag.AlignCenter, QIcon.Mode.Normal)
