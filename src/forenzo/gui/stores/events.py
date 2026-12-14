from collections.abc import Iterable

from PySide6.QtCore import QObject, Signal

from forenzo.core.events.index import EventIndex
from forenzo.core.fetch.model import FetchedEvent
from forenzo.core.shared.keys import EventIdHex
from forenzo.gui.stores.model import StoreChange


class EventStore(QObject):
    changed = Signal(object)

    def __init__(self, index: EventIndex) -> None:
        super().__init__()
        self._index = index

    def find_fetched_event(self, event_id: EventIdHex) -> FetchedEvent | None:
        return self._index.find_fetched_event(event_id)

    def list_event_ids(self) -> list[EventIdHex]:
        return self._index.list_event_ids()

    def apply_fetched_events(self, events: Iterable[FetchedEvent]) -> int:
        added = self._index.add_fetched_events(events)
        if added:
            self.changed.emit(StoreChange(upserted=added))
        return len(added)
