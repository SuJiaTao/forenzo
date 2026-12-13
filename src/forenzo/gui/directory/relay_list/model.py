from typing import Final, override

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, QPersistentModelIndex, Qt

from forenzo.core.directory.glyph import pick_relay_glyph
from forenzo.core.directory.model import RelayUrl, RelayVerdict
from forenzo.core.directory.relay_directory import RelayDirectory
from forenzo.core.directory.summary import read_relay_name
from forenzo.core.identicon.lattice import LATTICE_IDENTICON_STYLE
from forenzo.gui.directory.constants import OLDEST_FIRST_VERDICTS
from forenzo.gui.directory.relay_list.constants import FILTER_TEXT_SEPARATOR, RELAY_FILTER_ROLE, RELAY_ICON_SIZE
from forenzo.gui.directory.relay_list.format import format_relay_label
from forenzo.gui.identicon.paint import render_glyph_identicon_image
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH
from forenzo.gui.theme.current import current_theme

_ROOT_INDEX: Final = QModelIndex()


class RelayListModel(QAbstractListModel):
    def __init__(self, directory: RelayDirectory, pixel_ratio: float, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._directory = directory
        self._pixel_ratio = pixel_ratio
        self._urls = self._order_relay_urls()

    @override
    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = _ROOT_INDEX) -> int:
        return 0 if parent.isValid() else sum(len(urls) for urls in self._urls.values())

    @override
    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if not index.isValid():
            return None
        verdict, url = self.locate_relay_row(index.row())
        record = self._directory.select_relay_records_by_verdict(verdict).get(url)
        if record is None:
            return None
        if role == RELAY_FILTER_ROLE:
            return FILTER_TEXT_SEPARATOR.join(filter(None, (read_relay_name(record), format_relay_label(record.url))))
        match role:
            case Qt.ItemDataRole.DisplayRole:
                return read_relay_name(record) or format_relay_label(record.url)
            case Qt.ItemDataRole.DecorationRole:
                return render_glyph_identicon_image(
                    LATTICE_IDENTICON_STYLE,
                    url.encode(),
                    pick_relay_glyph(read_relay_name(record), url),
                    RELAY_ICON_SIZE,
                    CARD_BORDER_RADIUS,
                    self._pixel_ratio,
                    (current_theme().card_border, CARD_BORDER_WIDTH),
                )
            case _:
                return None

    def count_relay_urls(self, verdict: RelayVerdict) -> int:
        return len(self._urls[verdict])

    def insert_relay_url(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        position = len(self._urls[verdict]) if verdict in OLDEST_FIRST_VERDICTS else 0
        row = self._find_verdict_offset(verdict) + position
        self.beginInsertRows(_ROOT_INDEX, row, row)
        self._urls[verdict].insert(position, url)
        self.endInsertRows()

    def remove_relay_url(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        position = self._urls[verdict].index(url)
        row = self._find_verdict_offset(verdict) + position
        self.beginRemoveRows(_ROOT_INDEX, row, row)
        del self._urls[verdict][position]
        self.endRemoveRows()

    def refresh_relay_url(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        index = self.index(self._find_verdict_offset(verdict) + self._urls[verdict].index(url))
        self.dataChanged.emit(index, index)

    def reload_relay_urls(self) -> None:
        self.beginResetModel()
        self._urls = self._order_relay_urls()
        self.endResetModel()

    def _order_relay_urls(self) -> dict[RelayVerdict, list[RelayUrl]]:
        ordered: dict[RelayVerdict, list[RelayUrl]] = {}
        for verdict in RelayVerdict:
            urls = list(self._directory.select_relay_records_by_verdict(verdict))
            ordered[verdict] = urls if verdict in OLDEST_FIRST_VERDICTS else urls[::-1]
        return ordered

    def _find_verdict_offset(self, verdict: RelayVerdict) -> int:
        offset = 0
        for current, urls in self._urls.items():
            if current is verdict:
                return offset
            offset += len(urls)
        return offset

    def locate_relay_row(self, row: int) -> tuple[RelayVerdict, RelayUrl]:
        for verdict, urls in self._urls.items():
            if row < len(urls):
                return verdict, urls[row]
            row -= len(urls)
        raise IndexError(row)
