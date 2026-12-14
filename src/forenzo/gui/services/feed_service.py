from PySide6.QtCore import QObject, Signal

from forenzo.core.events.parse import parse_event_view
from forenzo.core.fetch.model import FetchedEvent
from forenzo.core.shared.keys import EventIdHex
from forenzo.gui.services.constants import FEED_BUFFER_MIN, FEED_REVEAL_COUNT
from forenzo.gui.services.event_service import EventService
from forenzo.gui.stores.events import EventStore


class FeedService(QObject):
    state_changed = Signal()

    def __init__(self, events: EventStore, event_service: EventService) -> None:
        super().__init__()
        self._events = events
        self._event_service = event_service
        self._revealed: dict[EventIdHex, FetchedEvent] = {}
        self._reveal_requested = True
        self._exhausted = False
        self._events.changed.connect(self._show_stored_events)
        self._event_service.events_fetched.connect(self._top_up_event_buffer)
        self._event_service.exhausted.connect(self._mark_feed_exhausted)
        self._event_service.state_changed.connect(self.state_changed)

    @property
    def revealed_event_ids(self) -> list[EventIdHex]:
        return list(self._revealed)

    @property
    def is_searching(self) -> bool:
        return self._event_service.is_running

    @property
    def is_exhausted(self) -> bool:
        return self._exhausted

    def find_revealed_event(self, event_id: EventIdHex) -> FetchedEvent:
        return self._revealed[event_id]

    def start_feed_service(self) -> None:
        self._top_up_event_buffer()

    def reveal_more_events(self) -> None:
        if not (buffered := self._list_buffered_events()):
            self._reveal_requested = True
            self._top_up_event_buffer()
            return
        self._reveal_requested = False
        for event in buffered[:FEED_REVEAL_COUNT]:
            self._revealed[event.event_id] = event
        self.state_changed.emit()
        self._top_up_event_buffer()

    def _list_buffered_events(self) -> list[FetchedEvent]:
        events = [
            event
            for event_id in self._events.list_event_ids()
            if event_id not in self._revealed and (event := self._events.find_fetched_event(event_id))
        ]
        return sorted(events, key=lambda event: parse_event_view(event.raw_json).created_at, reverse=True)

    def _show_stored_events(self, _change: object) -> None:
        if self._reveal_requested:
            self.reveal_more_events()

    def _top_up_event_buffer(self, _fetched: int = 0) -> None:
        if len(self._list_buffered_events()) < FEED_BUFFER_MIN:
            self._exhausted = False
            self._event_service.request_more_events()

    def _mark_feed_exhausted(self) -> None:
        self._exhausted = True
        self.state_changed.emit()
