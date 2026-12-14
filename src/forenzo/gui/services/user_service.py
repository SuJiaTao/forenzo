import logging
import secrets
import sqlite3
import time
from concurrent.futures import Future
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from forenzo.core.fetch.model import Sighting
from forenzo.core.fetch.sample import build_default_sampler_config
from forenzo.core.relays.model import RelayTrait, RelayVerdict
from forenzo.core.relays.usability import collect_relay_traits
from forenzo.core.shared.cancellation import CancelToken
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.constants import HYDRATION_INDEXERS, USER_BASE
from forenzo.core.users.discovery import start_user_discovery
from forenzo.core.users.model import UnresolvedAuthor
from forenzo.core.users.persistence.database import open_user_database
from forenzo.core.users.plans import select_sample_relay_urls
from forenzo.gui.services.constants import USER_BASE_RETRY_MS
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore

_log = logging.getLogger(__name__)


class _SamplerBridge(QObject):
    sighted = Signal(object)
    finished = Signal(object)


class UserService(QObject):
    state_changed = Signal()
    users_found = Signal(int)
    unresolved_authors_found = Signal(object)

    def __init__(self, relays: RelayStore, users: UserStore, database_path: Path) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._database_path = database_path
        self._started_at = 0.0
        self._token = CancelToken()
        self._running = False
        self._shutting_down = False
        self._known_keys: frozenset[PubkeyHex] = frozenset()
        self._bridge = _SamplerBridge(self)
        self._bridge.sighted.connect(self._apply_user_sighting)
        self._bridge.finished.connect(self._finish_user_discovery)
        self._retry_timer = QTimer(self)
        self._retry_timer.setSingleShot(True)
        self._retry_timer.setInterval(USER_BASE_RETRY_MS)
        self._retry_timer.timeout.connect(self._fill_user_base)

    @property
    def is_running(self) -> bool:
        return self._running

    def request_more_users(self) -> None:
        if self._running:
            return
        available = self._relays.select_relay_records_by_verdict(RelayVerdict.AVAILABLE)
        indexers = [url for url, record in available.items() if RelayTrait.INDEXER in collect_relay_traits(record)]
        secrets.SystemRandom().shuffle(indexers)
        config = build_default_sampler_config()
        urls = select_sample_relay_urls(available, config.max_relays)
        self._running = True
        self._token = CancelToken()
        self._started_at = time.time()
        self._known_keys = self._users.snapshot_user_keys()
        future = start_user_discovery(urls, tuple(indexers[:HYDRATION_INDEXERS]), config, self._known_keys, self._bridge.sighted.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)
        self.state_changed.emit()

    def start_user_service(self) -> None:
        self._fill_user_base()

    def shutdown_user_service(self) -> None:
        self._shutting_down = True
        self._retry_timer.stop()
        self._token.request_hard_cancel()

    def clear_user_records(self) -> None:
        with open_user_database(self._database_path) as database:
            database.delete_user_records()
        self._users.clear_user_records()
        self._fill_user_base()

    def _apply_user_sighting(self, sighting: Sighting) -> None:
        self._users.apply_user_sightings((sighting,), time.time())

    def _finish_user_discovery(self, future: Future[tuple[UnresolvedAuthor, ...] | None]) -> None:
        if (error := future.exception()) is not None:
            _log.error("user sampling failed", exc_info=error)
        elif (unresolved := future.result()) is not None:
            self.unresolved_authors_found.emit(unresolved)
        self._running = False
        self._save_user_records()
        found = len(self._users.snapshot_user_keys() - self._known_keys)
        self.users_found.emit(found)
        self.state_changed.emit()
        if found:
            self._fill_user_base()
        else:
            self._retry_timer.start()

    def _fill_user_base(self) -> None:
        if not self._shutting_down and len(self._users.snapshot_user_keys()) < USER_BASE:
            self.request_more_users()

    def _save_user_records(self) -> None:
        records = [record for record in self._users.list_users_by_last_seen() if record.last_seen >= self._started_at]
        try:
            with open_user_database(self._database_path) as database:
                database.save_user_records(records)
        except sqlite3.Error:
            _log.exception("saving %d users failed", len(records))
