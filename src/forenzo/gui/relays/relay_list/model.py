from typing import Final, override

from PySide6.QtCore import QAbstractListModel, QModelIndex, QObject, QPersistentModelIndex, Qt

from forenzo.core.relays.glyph import pick_relay_glyph
from forenzo.core.relays.model import RelayUrl, RelayVerdict
from forenzo.core.relays.summary import read_relay_name
from forenzo.gui.relays.constants import OLDEST_FIRST_VERDICTS
from forenzo.gui.relays.relay_icon import build_relay_icon_request
from forenzo.gui.relays.relay_list.constants import (
    FILTER_TEXT_SEPARATOR,
    RELAY_FILTER_ROLE,
    RELAY_ICON_SIZE,
    RELAY_PROCESSING_ROLE,
)
from forenzo.gui.relays.relay_list.format import format_relay_label
from forenzo.gui.stores.images import current_image_store
from forenzo.gui.stores.model import StoreChange
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS

_ROOT_INDEX: Final = QModelIndex()


class RelayListModel(QAbstractListModel):
    def __init__(self, relays: RelayStore, pixel_ratio: float, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._relays = relays
        self._relays.changed.connect(self._apply_relay_change)
        current_image_store().changed.connect(self._apply_image_change)
        self._pixel_ratio = pixel_ratio
        self._urls = self._order_relay_urls()
        self._processing: set[RelayUrl] = set()

    @property
    def has_processing_relays(self) -> bool:
        return bool(self._processing)

    @override
    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = _ROOT_INDEX) -> int:
        return 0 if parent.isValid() else sum(len(urls) for urls in self._urls.values())

    @override
    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
        if not index.isValid():
            return None
        verdict, url = self.locate_relay_row(index.row())
        record = self._relays.select_relay_records_by_verdict(verdict).get(url)
        if record is None:
            return None
        if role == RELAY_FILTER_ROLE:
            return FILTER_TEXT_SEPARATOR.join(filter(None, (read_relay_name(record), format_relay_label(record.url))))
        if role == RELAY_PROCESSING_ROLE:
            return url in self._processing
        match role:
            case Qt.ItemDataRole.DisplayRole:
                return read_relay_name(record) or format_relay_label(record.url)
            case Qt.ItemDataRole.DecorationRole:
                glyph = pick_relay_glyph(read_relay_name(record), url)
                request = build_relay_icon_request(
                    verdict, url, glyph, RELAY_ICON_SIZE, CARD_BORDER_RADIUS, self._pixel_ratio, processing=url in self._processing
                )
                return current_image_store().request_image(request)
            case _:
                return None

    def mark_relay_processing(self, url: RelayUrl) -> None:
        self._processing.add(url)
        self._refresh_relay_row(url)

    def unmark_relay_processing(self, url: RelayUrl) -> None:
        self._processing.discard(url)
        self._refresh_relay_row(url)

    def _apply_image_change(self, _change: object) -> None:
        if rows := self.rowCount():
            self.dataChanged.emit(self.index(0), self.index(rows - 1), [Qt.ItemDataRole.DecorationRole])

    def clear_relay_processing(self) -> None:
        urls, self._processing = self._processing, set()
        for url in urls:
            self._refresh_relay_row(url)

    def count_relay_urls(self, verdict: RelayVerdict) -> int:
        return len(self._urls[verdict])

    def _insert_relay_url(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        position = len(self._urls[verdict]) if verdict in OLDEST_FIRST_VERDICTS else 0
        row = self._find_verdict_offset(verdict) + position
        self.beginInsertRows(_ROOT_INDEX, row, row)
        self._urls[verdict].insert(position, url)
        self.endInsertRows()

    def _remove_relay_url(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        position = self._urls[verdict].index(url)
        row = self._find_verdict_offset(verdict) + position
        self.beginRemoveRows(_ROOT_INDEX, row, row)
        del self._urls[verdict][position]
        self.endRemoveRows()

    def _refresh_relay_url(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        index = self.index(self._find_verdict_offset(verdict) + self._urls[verdict].index(url))
        self.dataChanged.emit(index, index)

    def _apply_relay_change(self, change: StoreChange[RelayUrl]) -> None:
        if change.cleared or change.removed:
            self._reload_relay_urls()
            return
        for url in change.upserted:
            current = self._relays.find_relay_verdict(url)
            previous = self._find_relay_verdict(url)
            if current is None:
                continue
            if previous is current:
                self._refresh_relay_url(current, url)
                continue
            if previous is not None:
                self._remove_relay_url(previous, url)
            self._insert_relay_url(current, url)

    def _find_relay_verdict(self, url: RelayUrl) -> RelayVerdict | None:
        return next((verdict for verdict, urls in self._urls.items() if url in urls), None)

    def _refresh_relay_row(self, url: RelayUrl) -> None:
        for verdict, urls in self._urls.items():
            if url in urls:
                self._refresh_relay_url(verdict, url)
                return

    def _reload_relay_urls(self) -> None:
        self.beginResetModel()
        self._urls = self._order_relay_urls()
        self.endResetModel()

    def _order_relay_urls(self) -> dict[RelayVerdict, list[RelayUrl]]:
        ordered: dict[RelayVerdict, list[RelayUrl]] = {}
        for verdict in RelayVerdict:
            urls = list(self._relays.select_relay_records_by_verdict(verdict))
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
