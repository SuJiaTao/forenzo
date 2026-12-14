import logging
import secrets
import time
from concurrent.futures import Future

from PySide6.QtCore import QObject, Signal

from forenzo.core.events.constants import FEED_AUTHOR_BATCH, FEED_NOTES_PER_AUTHOR, FEED_WINDOW_S
from forenzo.core.events.outbox import build_outbox_plan
from forenzo.core.fetch.authors import start_author_event_fetch
from forenzo.core.fetch.constants import NOTE_KIND
from forenzo.core.fetch.model import AuthorEventQuery, FetchedEvent
from forenzo.core.relays.crawler.crawl import build_default_config
from forenzo.core.relays.model import RelayVerdict
from forenzo.core.shared.cancellation import CancelToken
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.model import UserRecord
from forenzo.gui.services.user_service import UserService
from forenzo.gui.stores.events import EventStore
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore

_log = logging.getLogger(__name__)


class _FetchBridge(QObject):
    finished = Signal(object)


class EventService(QObject):
    state_changed = Signal()
    events_fetched = Signal(int)
    exhausted = Signal()

    def __init__(self, relays: RelayStore, users: UserStore, user_service: UserService, events: EventStore) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._user_service = user_service
        self._user_service.users_found.connect(self._continue_after_users)
        self._events = events
        self._fetched_authors: set[PubkeyHex] = set()
        self._running = False
        self._waiting_for_users = False
        self._shutting_down = False
        self._token = CancelToken()
        self._bridge = _FetchBridge(self)
        self._bridge.finished.connect(self._finish_event_fetch)

    @property
    def is_running(self) -> bool:
        return self._running or self._waiting_for_users

    def request_more_events(self) -> None:
        if self._running or self._waiting_for_users or self._shutting_down:
            return
        available = frozenset(self._relays.select_relay_records_by_verdict(RelayVerdict.AVAILABLE))
        while authors := self._select_round_authors():
            self._fetched_authors.update(record.pubkey for record in authors)
            if plan := build_outbox_plan(authors, available):
                query = AuthorEventQuery((NOTE_KIND,), FEED_NOTES_PER_AUTHOR, int(time.time()) - FEED_WINDOW_S)
                self._running = True
                self._token = CancelToken()
                future = start_author_event_fetch(plan, query, build_default_config(), self._token)
                future.add_done_callback(self._bridge.finished.emit)
                self.state_changed.emit()
                return
        self._waiting_for_users = True
        self._user_service.request_more_users()
        self.state_changed.emit()

    def shutdown_event_service(self) -> None:
        self._shutting_down = True
        self._token.request_hard_cancel()

    def _select_round_authors(self) -> list[UserRecord]:
        candidates = [record for record in self._users.list_user_records() if record.pubkey not in self._fetched_authors]
        secrets.SystemRandom().shuffle(candidates)
        return candidates[:FEED_AUTHOR_BATCH]

    def _finish_event_fetch(self, future: Future[tuple[FetchedEvent, ...] | None]) -> None:
        self._running = False
        fetched: tuple[FetchedEvent, ...] = ()
        if (error := future.exception()) is not None:
            _log.error("event fetch failed", exc_info=error)
        elif (result := future.result()) is not None:
            fetched = result
        self.events_fetched.emit(self._events.apply_fetched_events(fetched))
        self.state_changed.emit()

    def _continue_after_users(self, found: int) -> None:
        if not self._waiting_for_users:
            return
        self._waiting_for_users = False
        if found and not self._shutting_down:
            self.request_more_events()
        else:
            self.exhausted.emit()
            self.state_changed.emit()
