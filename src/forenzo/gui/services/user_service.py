import logging
import secrets
import time
from concurrent.futures import Future

from PySide6.QtCore import QObject, Signal

from forenzo.core.relays.model import RelayTrait, RelayVerdict
from forenzo.core.relays.usability import collect_relay_traits
from forenzo.core.sampler.model import Sighting
from forenzo.core.sampler.sample import build_default_sampler_config
from forenzo.core.shared.cancellation import CancelToken
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.users.constants import HYDRATION_INDEXERS
from forenzo.core.users.discovery import start_user_discovery
from forenzo.core.users.model import UnresolvedAuthor
from forenzo.core.users.plans import select_sample_relay_urls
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

    def __init__(self, relays: RelayStore, users: UserStore) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._token = CancelToken()
        self._running = False
        self._known_keys: frozenset[PubkeyHex] = frozenset()
        self._bridge = _SamplerBridge(self)
        self._bridge.sighted.connect(self._apply_user_sighting)
        self._bridge.finished.connect(self._finish_user_discovery)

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
        self._known_keys = self._users.snapshot_user_keys()
        future = start_user_discovery(urls, tuple(indexers[:HYDRATION_INDEXERS]), config, self._known_keys, self._bridge.sighted.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)
        self.state_changed.emit()

    def shutdown_user_service(self) -> None:
        self._token.request_hard_cancel()

    def _apply_user_sighting(self, sighting: Sighting) -> None:
        self._users.apply_user_sightings((sighting,), time.time())

    def _finish_user_discovery(self, future: Future[tuple[UnresolvedAuthor, ...] | None]) -> None:
        if (error := future.exception()) is not None:
            _log.error("user sampling failed", exc_info=error)
        elif (unresolved := future.result()) is not None:
            self.unresolved_authors_found.emit(unresolved)
        self._running = False
        self.users_found.emit(len(self._users.snapshot_user_keys() - self._known_keys))
        self.state_changed.emit()
