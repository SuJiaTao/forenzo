from typing import override

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtWidgets import QLayout, QLayoutItem, QWidget


class FlowLayout(QLayout):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[QLayoutItem] = []

    @override
    def addItem(self, arg__1: QLayoutItem) -> None:
        self._items.append(arg__1)

    @override
    def count(self) -> int:
        return len(self._items)

    @override
    def itemAt(self, index: int) -> QLayoutItem | None:
        return self._items[index] if 0 <= index < len(self._items) else None

    @override
    def takeAt(self, index: int) -> QLayoutItem | None:
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    @override
    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation.Horizontal

    @override
    def hasHeightForWidth(self) -> bool:
        return True

    @override
    def heightForWidth(self, arg__1: int) -> int:
        return self._arrange_flow_items(QRect(0, 0, arg__1, 0), apply=False)

    @override
    def setGeometry(self, arg__1: QRect) -> None:
        super().setGeometry(arg__1)
        self._arrange_flow_items(arg__1, apply=True)

    @override
    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        return size.grownBy(self.contentsMargins())

    @override
    def sizeHint(self) -> QSize:
        width = sum(item.sizeHint().width() for item in self._items) + self.spacing() * max(len(self._items) - 1, 0)
        height = max((item.sizeHint().height() for item in self._items), default=0)
        return QSize(width, height).grownBy(self.contentsMargins())

    def _arrange_flow_items(self, rect: QRect, *, apply: bool) -> int:
        margins = self.contentsMargins()
        area = rect.marginsRemoved(margins)
        y = area.y()
        for row in self._group_flow_rows(area.width()):
            row_height = max(item.sizeHint().height() for item in row)
            if apply:
                self._place_flow_row(row, area, y, row_height)
            y += row_height + self.spacing()
        return max(y - self.spacing(), area.y()) - rect.y() + margins.bottom()

    def _group_flow_rows(self, width: int) -> list[list[QLayoutItem]]:
        rows: list[list[QLayoutItem]] = []
        row_width = 0
        for item in self._items:
            item_width = item.sizeHint().width()
            if rows and row_width + self.spacing() + item_width <= width:
                rows[-1].append(item)
                row_width += self.spacing() + item_width
            else:
                rows.append([item])
                row_width = item_width
        return rows

    def _place_flow_row(self, row: list[QLayoutItem], area: QRect, y: int, height: int) -> None:
        extra = area.width() - sum(item.sizeHint().width() for item in row) - self.spacing() * (len(row) - 1)
        share, remainder = divmod(max(extra, 0), len(row))
        x = area.x()
        for index, item in enumerate(row):
            width = item.sizeHint().width() + share + (1 if index < remainder else 0)
            item.setGeometry(QRect(x, y, width, height))
            x += width + self.spacing()
