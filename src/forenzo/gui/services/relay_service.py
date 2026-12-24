import logging
from concurrent.futures import Future

from PySide6.QtCore import QObject, QTimer, Signal

from forenzo.core.relays.model import NodeFetched, NodeStarted, RelayRecord, RelayUrl
from forenzo.core.relays.persistence.lease import RelayDatabaseBusyError
from forenzo.core.relays.persistence.paths import resolve_relay_database_path
from forenzo.core.relays.service.model import RefreshUpdate, ServiceStatus
from forenzo.core.relays.service.runner import start_relay_service
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.relays.model import ClearScope
from forenzo.gui.services.constants import UPDATE_FLUSH_INTERVAL_MS
from forenzo.gui.stores.relays import RelayStore

_log = logging.getLogger(__name__)


class _RefreshBridge(QObject):
    updated = Signal(object)
    status = Signal(object)
    finished = Signal(object)


class RelayServiceController(QObject):
    state_changed = Signal()
    status_reported = Signal(object)
    relay_started = Signal(object)
    relay_fetched = Signal(object)

    def __init__(self, relays: RelayStore) -> None:
        super().__init__()
        self._relays = relays
        self._token = CancelToken()
        self._running = False
        self._paused = False
        self._queued_clear: ClearScope | None = None
        self._pending_records: dict[RelayUrl, RelayRecord] = {}
        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(UPDATE_FLUSH_INTERVAL_MS)
        self._flush_timer.timeout.connect(self._flush_relay_records)
        self._bridge = _RefreshBridge(self)
        self._bridge.updated.connect(self._apply_refresh_update)
        self._bridge.status.connect(self._report_service_status)
        self._bridge.finished.connect(self._finish_relay_service)

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def is_stopping(self) -> bool:
        return self._running and self._token.is_soft_cancel_requested

    @property
    def queued_clear(self) -> ClearScope | None:
        return self._queued_clear

    def start_relay_service(self) -> None:
        self._running = True
        self._token = CancelToken()
        future = start_relay_service(self._bridge.updated.emit, self._bridge.status.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)
        self.state_changed.emit()

    def toggle_relay_service_pause(self) -> None:
        if not self._running:
            self._paused = False
            self.start_relay_service()
            return
        self._paused = True
        self._stop_relay_service()

    def request_relay_index_clear(self, scope: ClearScope) -> None:
        if not self._running:
            self._run_relay_index_clear(scope)
            return
        self._queued_clear = ClearScope.ALL if ClearScope.ALL in (scope, self._queued_clear) else scope
        _log.info("%s queued until the relay service stops", self._queued_clear.value)
        if not self._token.is_soft_cancel_requested:
            self._stop_relay_service()
        self.state_changed.emit()

    def shutdown_relay_service(self) -> None:
        self._paused = True
        self._token.request_hard_cancel()

    def _stop_relay_service(self) -> None:
        if self._token.is_soft_cancel_requested:
            self._token.request_hard_cancel()
            return
        self._token.request_soft_cancel()
        self.state_changed.emit()

    def _finish_relay_service(self, future: Future[None]) -> None:
        self._flush_timer.stop()
        self._flush_relay_records()
        if (error := future.exception()) is not None:
            _log.error("relay service failed", exc_info=error)
            self._paused = True
        self._running = False
        if (scope := self._queued_clear) is not None:
            self._queued_clear = None
            self._run_relay_index_clear(scope)
        self.state_changed.emit()
        if not self._paused:
            self.start_relay_service()

    def _run_relay_index_clear(self, scope: ClearScope) -> None:
        path = resolve_relay_database_path()
        try:
            if scope is ClearScope.ALL:
                self._relays.clear_relay_records(path)
            else:
                self._relays.clear_pending_relay_records(path)
        except RelayDatabaseBusyError:
            _log.warning("relay directory is busy, %s skipped", scope.value)

    def _report_service_status(self, status: ServiceStatus) -> None:
        if not self._token.is_soft_cancel_requested:
            self.status_reported.emit(status)

    def _apply_refresh_update(self, update: RefreshUpdate) -> None:
        if update.record is not None:
            self._pending_records[update.record.url] = update.record
            if not self._flush_timer.isActive():
                self._flush_timer.start()
        match update.event:
            case NodeStarted():
                self.relay_started.emit(update.event.url)
            case NodeFetched():
                self._flush_relay_records()
                self.relay_fetched.emit(update.event.url)
            case _:
                pass

    def _flush_relay_records(self) -> None:
        records, self._pending_records = self._pending_records, {}
        self._relays.apply_relay_records(records.values())
