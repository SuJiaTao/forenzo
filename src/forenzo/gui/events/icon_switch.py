from typing import override

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPaintEvent, QPen
from PySide6.QtWidgets import QAbstractButton

from forenzo.gui.directory.shared.constants import BUTTON_PRESSED_COLOR, WINDOW_COLOR
from forenzo.gui.events.constants import CARD_BORDER_COLOR, CARD_BORDER_WIDTH, SWITCH_ICON_SIZE


class IconSwitch(QAbstractButton):
    def __init__(self, off_icon: QIcon, on_icon: QIcon, height: int) -> None:
        super().__init__()
        self._icons = (off_icon, on_icon)
        self.setCheckable(True)
        self.setFixedSize(2 * height, height)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        half = CARD_BORDER_WIDTH / 2
        outline = QRectF(self.rect()).adjusted(half, half, -half, -half)
        radius = outline.height() / 2
        segment_width = outline.width() / 2
        active_index = int(self.isChecked())
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(CARD_BORDER_COLOR), CARD_BORDER_WIDTH))
        painter.setBrush(QColor(WINDOW_COLOR))
        painter.drawRoundedRect(outline, radius, radius)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(BUTTON_PRESSED_COLOR))
        painter.drawRoundedRect(outline.adjusted(active_index * segment_width, 0, (active_index - 1) * segment_width, 0), radius, radius)
        for index, icon in enumerate(self._icons):
            segment = outline.adjusted(index * segment_width, 0, (index - 1) * segment_width, 0)
            target = QRectF(0, 0, SWITCH_ICON_SIZE, SWITCH_ICON_SIZE)
            target.moveCenter(segment.center())
            mode = QIcon.Mode.Normal if index == active_index else QIcon.Mode.Disabled
            icon.paint(painter, target.toRect(), Qt.AlignmentFlag.AlignCenter, mode)
