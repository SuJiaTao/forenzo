from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QAbstractItemView, QTableWidget, QTableWidgetItem

from forenzo.core.directory.model import CrawlEvent, FetchStatus, NodeDiscovered, NodeFetched, NodeInfoFetched, RelayUrl
from forenzo.gui.directory.node_table.constants import COLUMN_HEADERS, COLUMN_WIDTHS, Column
from forenzo.gui.directory.shared.constants import STATUS_FILL_COLORS, STATUS_TEXT, VIA_TEXT


class NodeTable(QTableWidget):
    def __init__(self) -> None:
        super().__init__(0, len(Column))
        self.setHorizontalHeaderLabels(COLUMN_HEADERS)
        self.verticalHeader().hide()
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.setWordWrap(False)
        self.horizontalHeader().setStretchLastSection(True)
        for column, width in enumerate(COLUMN_WIDTHS):
            self.setColumnWidth(column, width)
        self._rows: dict[RelayUrl, list[QTableWidgetItem]] = {}

    def apply(self, event: CrawlEvent) -> None:
        match event:
            case NodeDiscovered():
                row = self.rowCount()
                self.insertRow(row)
                items = [QTableWidgetItem() for _ in Column]
                for column, item in zip(Column, items, strict=True):
                    self.setItem(row, column, item)
                self._rows[event.url] = items
                _set_text(items, Column.URL, event.url)
                _set_text(items, Column.DEPTH, str(event.depth))
                _set_text(items, Column.VIA, VIA_TEXT[event.via])
                _set_status(items, None)
            case NodeFetched():
                items = self._rows[event.url]
                _set_text(items, Column.EVENTS, str(event.event_count))
                _set_text(items, Column.ATTEMPTS, str(event.attempts))
                _set_text(items, Column.REASON, event.reason or "")
                _set_status(items, event.status)
            case NodeInfoFetched():
                _set_text(self._rows[event.url], Column.SOFTWARE, (event.info.software if event.info else None) or "")
            case _:
                pass


def _set_text(items: list[QTableWidgetItem], column: Column, text: str) -> None:
    items[column].setText(text)
    items[column].setToolTip(text)


def _set_status(items: list[QTableWidgetItem], status: FetchStatus | None) -> None:
    _set_text(items, Column.STATUS, STATUS_TEXT[status])
    color = QColor(STATUS_FILL_COLORS[status])
    for item in items:
        item.setBackground(color)
