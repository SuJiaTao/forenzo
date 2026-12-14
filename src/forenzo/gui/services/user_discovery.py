import logging
import secrets
import time
from concurrent.futures import Future

from PySide6.QtCore import QObject, Signal

from forenzo.core.relays.model import RelayTrait, RelayVerdict
from forenzo.core.relays.usability import collect_relay_traits
from forenzo.core.sampler.constants import MAX_FOLLOWUP_RELAYS
from forenzo.core.sampler.model import Sighting
from forenzo.core.sampler.sample import build_default_sampler_config, start_relay_sampling
from forenzo.core.sampler.strategies import build_user_sample_strategy
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore

_log = logging.getLogger(__name__)


class _SamplerBridge(QObject):
    sighted = Signal(object)
    finished = Signal(object)


class UserDiscovery(QObject):
    state_changed = Signal()

    def __init__(self, relays: RelayStore, users: UserStore) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._token = CancelToken()
        self._running = False
        self._bridge = _SamplerBridge(self)
        self._bridge.sighted.connect(self._apply_user_sighting)
        self._bridge.finished.connect(self._finish_user_discovery)

    @property
    def is_running(self) -> bool:
        return self._running

    def start_user_discovery(self) -> None:
        available = self._relays.select_relay_records_by_verdict(RelayVerdict.AVAILABLE)
        urls = list(available)
        indexers = [url for url, record in available.items() if RelayTrait.INDEXER in collect_relay_traits(record)]
        for shuffled in (urls, indexers):
            secrets.SystemRandom().shuffle(shuffled)
        self._running = True
        self._token = CancelToken()
        config = build_default_sampler_config()
        strategy = build_user_sample_strategy(config.crawl, tuple(indexers[:MAX_FOLLOWUP_RELAYS]))
        future = start_relay_sampling(urls, config, strategy, self._users.snapshot_user_keys(), self._bridge.sighted.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)
        self.state_changed.emit()

    def shutdown_user_discovery(self) -> None:
        self._token.request_hard_cancel()

    def _apply_user_sighting(self, sighting: Sighting) -> None:
        self._users.apply_user_sightings((sighting,), time.time())

    def _finish_user_discovery(self, future: Future[None]) -> None:
        if (error := future.exception()) is not None:
            _log.error("user sampling failed", exc_info=error)
        self._running = False
        self.state_changed.emit()
