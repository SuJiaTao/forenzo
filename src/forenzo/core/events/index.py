from collections.abc import Iterable

from forenzo.core.fetch.model import FetchedEvent
from forenzo.core.shared.keys import EventIdHex


class EventIndex:
    def __init__(self) -> None:
        self._events: dict[EventIdHex, FetchedEvent] = {}

    def find_fetched_event(self, event_id: EventIdHex) -> FetchedEvent | None:
        return self._events.get(event_id)

    def list_event_ids(self) -> list[EventIdHex]:
        return list(self._events)

    def add_fetched_events(self, events: Iterable[FetchedEvent]) -> frozenset[EventIdHex]:
        added: set[EventIdHex] = set()
        for event in events:
            if event.event_id not in self._events:
                self._events[event.event_id] = event
                added.add(event.event_id)
        return frozenset(added)
