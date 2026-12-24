from collections.abc import Iterable, Mapping
from pathlib import Path

from PySide6.QtCore import QObject, Signal

from forenzo.core.relays.index import RelayIndex, clear_pending_relay_index, clear_relay_index
from forenzo.core.relays.model import RelayRecord, RelayUrl, RelayVerdict
from forenzo.gui.stores.model import StoreChange


class RelayStore(QObject):
    changed = Signal(object)

    def __init__(self, index: RelayIndex) -> None:
        super().__init__()
        self._index = index

    def find_relay_record(self, url: RelayUrl) -> RelayRecord | None:
        return self._index.find_relay_record(url)

    def find_relay_verdict(self, url: RelayUrl) -> RelayVerdict | None:
        return self._index.find_relay_verdict(url)

    def select_relay_records_by_verdict(self, verdict: RelayVerdict) -> Mapping[RelayUrl, RelayRecord]:
        return self._index.select_relay_records_by_verdict(verdict)

    def apply_relay_records(self, records: Iterable[RelayRecord]) -> None:
        upserted = frozenset(self._index.update_relay_record(record).record.url for record in records)
        if upserted:
            self.changed.emit(StoreChange(upserted=upserted))

    def clear_relay_records(self, path: Path) -> None:
        clear_relay_index(path, self._index)
        self.changed.emit(StoreChange[RelayUrl](cleared=True))

    def clear_pending_relay_records(self, path: Path) -> None:
        urls = frozenset(self._index.select_relay_records_by_verdict(RelayVerdict.PENDING))
        clear_pending_relay_index(path, self._index)
        if urls:
            self.changed.emit(StoreChange(removed=urls))
