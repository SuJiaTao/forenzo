from collections.abc import Mapping
from typing import Final, override

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, QPersistentModelIndex, Qt
from PySide6.QtGui import QColor

from forenzo.core.directory.model import RelayRecord, RelayUrl
from forenzo.gui.directory.relay_list.format import format_relay_label, format_relay_tooltip

_ROOT_INDEX: Final = QModelIndex()


class RelayListModel(QAbstractListModel):
    def __init__(self, records: Mapping[RelayUrl, RelayRecord], color: QColor, parent: QObject | None = None, *, newest_first: bool) -> None:
        super().__init__(parent)
        self._records = records
        self._color = color
        self._newest_first = newest_first
        self._urls = self._order_relay_urls()

    @override
    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = _ROOT_INDEX) -> int:
        return 0 if parent.isValid() else len(self._urls)

    @override
    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        record = self._records.get(self._urls[index.row()]) if index.isValid() else None
        if record is None:
            return None
        match role:
            case Qt.ItemDataRole.DisplayRole:
                return format_relay_label(record.url)
            case Qt.ItemDataRole.ToolTipRole:
                return format_relay_tooltip(record)
            case Qt.ItemDataRole.BackgroundRole:
                return self._color
            case _:
                return None

    def insert_relay_url(self, url: RelayUrl) -> None:
        row = 0 if self._newest_first else len(self._urls)
        self.beginInsertRows(_ROOT_INDEX, row, row)
        self._urls.insert(row, url)
        self.endInsertRows()

    def remove_relay_url(self, url: RelayUrl) -> None:
        row = self._urls.index(url)
        self.beginRemoveRows(_ROOT_INDEX, row, row)
        del self._urls[row]
        self.endRemoveRows()

    def refresh_relay_url(self, url: RelayUrl) -> None:
        index = self.index(self._urls.index(url))
        self.dataChanged.emit(index, index)

    def reload_relay_urls(self) -> None:
        self.beginResetModel()
        self._urls = self._order_relay_urls()
        self.endResetModel()

    def _order_relay_urls(self) -> list[RelayUrl]:
        urls = list(self._records)
        return urls[::-1] if self._newest_first else urls
