from typing import override

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPaintEvent, QPolygonF
from PySide6.QtWidgets import QComboBox

from forenzo.gui.shared.constants import (
    COMBO_ARROW_HEIGHT,
    COMBO_ARROW_WIDTH,
    COMBO_DROP_DOWN_WIDTH,
)
from forenzo.gui.theme.current import current_theme


class FlatComboBox(QComboBox):
    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        theme = current_theme()
        painter.setBrush(QColor(theme.outline_hover if self.isEnabled() and self.underMouse() else theme.outline))
        center = QPointF(self.width() - COMBO_DROP_DOWN_WIDTH / 2, self.height() / 2)
        painter.drawPolygon(
            QPolygonF(
                [
                    center + QPointF(-COMBO_ARROW_WIDTH, -COMBO_ARROW_HEIGHT / 2),
                    center + QPointF(COMBO_ARROW_WIDTH, -COMBO_ARROW_HEIGHT / 2),
                    center + QPointF(0, COMBO_ARROW_HEIGHT / 2),
                ]
            )
        )
        painter.end()
