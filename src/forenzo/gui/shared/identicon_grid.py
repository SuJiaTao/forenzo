from collections.abc import Callable
from typing import cast, override

from PySide6.QtCore import QEvent, QPoint, QRect
from PySide6.QtGui import QHelpEvent, QImage, QPainter, QPaintEvent, QResizeEvent
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget

from forenzo.gui.shared.constants import LAYOUT_GAP


class IdenticonGrid(QWidget):
    def __init__(self, size: int, read_tooltip: Callable[[int], str]) -> None:
        super().__init__()
        self._size = size
        self._read_tooltip = read_tooltip
        self._images: list[QImage] = []
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)

    def show_grid_images(self, images: list[QImage]) -> None:
        self._images = images
        self._fit_grid_height()
        self.update()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit_grid_height()

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        for index, image in enumerate(self._images):
            painter.drawImage(self._find_cell_rect(index), image)

    @override
    def event(self, event: QEvent) -> bool:
        if event.type() != QEvent.Type.ToolTip:
            return super().event(event)
        help_event = cast(QHelpEvent, event)
        hit = next((index for index in range(len(self._images)) if self._find_cell_rect(index).contains(help_event.pos())), None)
        QToolTip.showText(help_event.globalPos(), self._read_tooltip(hit) if hit is not None else "", self)
        return True

    def _fit_grid_height(self) -> None:
        rows = -(-len(self._images) // self._count_grid_columns())
        self.setFixedHeight(max(0, rows * (self._size + LAYOUT_GAP) - LAYOUT_GAP))

    def _count_grid_columns(self) -> int:
        return max(1, (self.width() + LAYOUT_GAP) // (self._size + LAYOUT_GAP))

    def _find_cell_rect(self, index: int) -> QRect:
        row, column = divmod(index, self._count_grid_columns())
        step = self._size + LAYOUT_GAP
        return QRect(QPoint(column * step, row * step), QPoint(column * step + self._size - 1, row * step + self._size - 1))
