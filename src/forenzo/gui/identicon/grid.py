from collections.abc import Callable
from typing import cast, override

from PySide6.QtCore import QEvent, QPoint, QRect
from PySide6.QtGui import QHelpEvent, QImage, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from forenzo.gui.stores.images import current_image_store
from forenzo.gui.theme.constants import LAYOUT_GAP


class IdenticonGrid(QWidget):
    def __init__(self, size: int, read_tooltip: Callable[[int], str], render_image: Callable[[int], QImage]) -> None:
        super().__init__()
        self._size = size
        self._read_tooltip = read_tooltip
        self._render_image = render_image
        self._count = 0
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        current_image_store().changed.connect(self._apply_image_change)

    def show_grid_cells(self, count: int) -> None:
        self._count = count
        self._fit_grid_height()
        self.update()

    def _apply_image_change(self, _change: object) -> None:
        self.update()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit_grid_height()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        for index in range(self._count):
            painter.drawImage(self._find_cell_rect(index), self._render_image(index))

    @override
    def event(self, event: QEvent) -> bool:
        if event.type() != QEvent.Type.ToolTip:
            return super().event(event)
        help_event = cast(QHelpEvent, event)
        hit = next((index for index in range(self._count) if self._find_cell_rect(index).contains(help_event.pos())), None)
        QToolTip.showText(help_event.globalPos(), self._read_tooltip(hit) if hit is not None else "", self)
        return True

    def _fit_grid_height(self) -> None:
        rows = -(-self._count // self._count_grid_columns())
        self.setFixedHeight(max(0, rows * (self._size + LAYOUT_GAP) - LAYOUT_GAP))

    def _count_grid_columns(self) -> int:
        return max(1, (self.width() + LAYOUT_GAP) // (self._size + LAYOUT_GAP))

    def _find_cell_rect(self, index: int) -> QRect:
        row, column = divmod(index, self._count_grid_columns())
        step = self._size + LAYOUT_GAP
        return QRect(QPoint(column * step, row * step), QPoint(column * step + self._size - 1, row * step + self._size - 1))
