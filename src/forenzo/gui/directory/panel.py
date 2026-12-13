import logging
from concurrent.futures import Future
from functools import partial

from PySide6.QtCore import QModelIndex, QObject, QSize, QSortFilterProxyModel, Qt, QTimer, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLineEdit, QListView, QMessageBox, QScrollArea, QSplitter, QVBoxLayout, QWidget

from forenzo.core.directory.model import NodeFetched, NodeStarted, RelayRecord, RelayUrl, RelayVerdict, RelayVerdictChange
from forenzo.core.directory.refresh.model import RefreshUpdate
from forenzo.core.directory.refresh.refresh import start_relay_directory_refresh
from forenzo.core.directory.refresh.service import start_relay_service
from forenzo.core.directory.refresh.settings import load_refresh_settings, save_refresh_settings
from forenzo.core.directory.relay_directory import RelayDirectory, clear_pending_relay_directory, clear_relay_directory
from forenzo.core.directory.store.lease import RelayStoreBusyError
from forenzo.core.directory.store.paths import resolve_directory_database_path
from forenzo.core.settings.store import resolve_settings_database_path
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.directory.constants import (
    AUTO_MODE_TEXT,
    CLEAR_ALL_BUTTON_TEXT,
    CLEAR_DIALOG_TEXT,
    CLEAR_DIALOG_TITLE,
    CLEAR_PENDING_BUTTON_TEXT,
    FILTER_BOX_WIDTH,
    FILTER_PLACEHOLDER_TEXT,
    FORCE_STOP_BUTTON_TEXT,
    QUEUED_BUTTON_FORMAT,
    REFRESH_CONFIG_BUILDERS,
    SETTINGS_BUTTON_TEXT,
    START_BUTTON_TEXT,
    STOP_BUTTON_TEXT,
    UPDATE_FLUSH_INTERVAL_MS,
)
from forenzo.gui.directory.model import ClearScope
from forenzo.gui.directory.relay_card import RelayCard
from forenzo.gui.directory.relay_list.constants import RELAY_FILTER_ROLE, RELAY_ICON_SIZE, RELAY_ITEM_SPACING, SWEEP_FRAME_MS
from forenzo.gui.directory.relay_list.delegate import RelayItemDelegate
from forenzo.gui.directory.relay_list.model import RelayListModel
from forenzo.gui.directory.relay_list.title import RelayListTitle
from forenzo.gui.directory.settings_dialog import RefreshSettingsDialog
from forenzo.gui.theme.constants import HEADER_HEIGHT, LAYOUT_GAP
from forenzo.gui.ui.flat_combo_box import FlatComboBox
from forenzo.gui.ui.header_button import HeaderButton

_log = logging.getLogger(__name__)


class _RefreshBridge(QObject):
    updated = Signal(object)
    finished = Signal(object)


class DirectoryPanel(QWidget):
    def __init__(self, directory: RelayDirectory) -> None:
        super().__init__()
        self._directory = directory
        self._token = CancelToken()
        self._refresh_running = False
        self._queued_clear: ClearScope | None = None
        self._pending_records: dict[RelayUrl, RelayRecord] = {}
        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(UPDATE_FLUSH_INTERVAL_MS)
        self._flush_timer.timeout.connect(self._flush_relay_records)
        self._bridge = _RefreshBridge(self)
        self._bridge.updated.connect(self._apply_refresh_update)
        self._bridge.finished.connect(self._finish_relay_directory_refresh)

        self._plan_box = FlatComboBox()
        self._plan_box.addItems([AUTO_MODE_TEXT, *REFRESH_CONFIG_BUILDERS])
        self._plan_box.setFixedHeight(HEADER_HEIGHT)
        popup = self._plan_box.view().window()
        popup.setWindowFlags(popup.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._start_button = HeaderButton(START_BUTTON_TEXT)
        self._start_button.clicked.connect(self._start_relay_directory_refresh)
        self._stop_button = HeaderButton(STOP_BUTTON_TEXT)
        self._stop_button.setEnabled(False)
        self._stop_button.clicked.connect(self._stop_relay_directory_refresh)
        self._settings_button = HeaderButton(SETTINGS_BUTTON_TEXT)
        self._settings_button.clicked.connect(self._edit_refresh_settings)
        self._clear_pending_button = HeaderButton(CLEAR_PENDING_BUTTON_TEXT)
        self._clear_pending_button.clicked.connect(partial(self._request_relay_directory_clear, ClearScope.PENDING))
        self._clear_all_button = HeaderButton(CLEAR_ALL_BUTTON_TEXT)
        self._clear_all_button.clicked.connect(partial(self._request_relay_directory_clear, ClearScope.ALL))
        self._filter_box = QLineEdit()
        self._filter_box.setPlaceholderText(FILTER_PLACEHOLDER_TEXT)
        self._filter_box.setClearButtonEnabled(True)
        self._filter_box.setFixedSize(FILTER_BOX_WIDTH, HEADER_HEIGHT)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._plan_box)
        header.addWidget(self._start_button)
        header.addWidget(self._stop_button)
        header.addWidget(self._settings_button)
        header.addWidget(self._clear_pending_button)
        header.addWidget(self._clear_all_button)
        header.addStretch(1)
        header.addWidget(self._filter_box)

        self._model = RelayListModel(self._directory, self.devicePixelRatioF(), self)
        self._proxy = QSortFilterProxyModel(self)
        self._proxy.setSourceModel(self._model)
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy.setFilterRole(RELAY_FILTER_ROLE)
        self._filter_box.textChanged.connect(self._proxy.setFilterFixedString)
        view = QListView()
        view.setUniformItemSizes(True)
        view.setSpacing(RELAY_ITEM_SPACING)
        view.setIconSize(QSize(RELAY_ICON_SIZE, RELAY_ICON_SIZE))
        view.setItemDelegate(RelayItemDelegate(view))
        view.setModel(self._proxy)
        self._sweep_timer = QTimer(self)
        self._sweep_timer.setInterval(SWEEP_FRAME_MS)
        self._sweep_timer.timeout.connect(view.viewport().update)
        view.selectionModel().currentChanged.connect(self._select_relay_row)
        self._selected_url: RelayUrl | None = None
        self._detail = QScrollArea()
        self._detail.setWidgetResizable(True)
        self._detail.setFrameShape(QFrame.Shape.NoFrame)
        relay_list = QWidget()
        list_layout = QVBoxLayout(relay_list)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(LAYOUT_GAP)
        list_layout.addWidget(RelayListTitle(self._model))
        list_layout.addWidget(view, 1)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setHandleWidth(LAYOUT_GAP)
        split.addWidget(relay_list)
        split.addWidget(self._detail)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(split, 1)

    def shutdown_directory_panel(self) -> None:
        self._token.request_hard_cancel()

    def _start_relay_directory_refresh(self) -> None:
        self._set_refresh_controls(running=True)
        self._token = CancelToken()
        mode = self._plan_box.currentText()
        if mode == AUTO_MODE_TEXT:
            future = start_relay_service(self._bridge.updated.emit, self._token)
        else:
            config = REFRESH_CONFIG_BUILDERS[mode](load_refresh_settings(resolve_settings_database_path()))
            future = start_relay_directory_refresh(config, self._bridge.updated.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)

    def _stop_relay_directory_refresh(self) -> None:
        if self._token.is_soft_cancel_requested:
            self._token.request_hard_cancel()
            return
        self._token.request_soft_cancel()
        self._stop_button.setText(FORCE_STOP_BUTTON_TEXT)

    def _finish_relay_directory_refresh(self, future: Future[None]) -> None:
        self._flush_timer.stop()
        self._flush_relay_records()
        self._model.clear_relay_processing()
        self._sweep_timer.stop()
        if (error := future.exception()) is not None:
            _log.error("refresh failed", exc_info=error)
        self._set_refresh_controls(running=False)
        if (scope := self._queued_clear) is not None:
            self._queued_clear = None
            self._run_relay_directory_clear(scope)
        self._show_clear_buttons()

    def _request_relay_directory_clear(self, scope: ClearScope) -> None:
        if scope is ClearScope.ALL and QMessageBox.question(self, CLEAR_DIALOG_TITLE, CLEAR_DIALOG_TEXT) != QMessageBox.StandardButton.Yes:
            return
        if not self._refresh_running:
            self._run_relay_directory_clear(scope)
            return
        self._queued_clear = ClearScope.ALL if ClearScope.ALL in (scope, self._queued_clear) else scope
        _log.info("%s queued until the refresh stops", self._queued_clear.value)
        if not self._token.is_soft_cancel_requested:
            self._stop_relay_directory_refresh()
        self._show_clear_buttons()

    def _run_relay_directory_clear(self, scope: ClearScope) -> None:
        path = resolve_directory_database_path()
        try:
            if scope is ClearScope.ALL:
                clear_relay_directory(path, self._directory)
            else:
                clear_pending_relay_directory(path, self._directory)
        except RelayStoreBusyError:
            _log.warning("relay directory is busy, %s skipped", scope.value)
            return
        self._model.reload_relay_urls()
        self._selected_url = None
        self._detail.setWidget(QWidget())

    def _show_clear_buttons(self) -> None:
        for button, scope, text in (
            (self._clear_pending_button, ClearScope.PENDING, CLEAR_PENDING_BUTTON_TEXT),
            (self._clear_all_button, ClearScope.ALL, CLEAR_ALL_BUTTON_TEXT),
        ):
            button.setText(QUEUED_BUTTON_FORMAT.format(text=text) if self._queued_clear is scope else text)
            button.setEnabled(self._queued_clear is None or (scope is ClearScope.ALL and self._queued_clear is ClearScope.PENDING))

    def _edit_refresh_settings(self) -> None:
        path = resolve_settings_database_path()
        dialog = RefreshSettingsDialog(load_refresh_settings(path), self)
        if dialog.exec():
            save_refresh_settings(path, dialog.read_refresh_settings())

    def _set_refresh_controls(self, *, running: bool) -> None:
        self._refresh_running = running
        self._plan_box.setEnabled(not running)
        self._start_button.setEnabled(not running)
        self._stop_button.setEnabled(running)
        self._stop_button.setText(STOP_BUTTON_TEXT)

    def _apply_refresh_update(self, update: RefreshUpdate) -> None:
        if update.record is not None:
            self._pending_records[update.record.url] = update.record
            if not self._flush_timer.isActive():
                self._flush_timer.start()
        match update.event:
            case NodeStarted():
                self._model.mark_relay_processing(update.event.url)
            case NodeFetched():
                self._flush_relay_records()
                self._model.unmark_relay_processing(update.event.url)
            case _:
                pass
        if self._model.has_processing_relays != self._sweep_timer.isActive():
            self._sweep_timer.start() if self._model.has_processing_relays else self._sweep_timer.stop()

    def _flush_relay_records(self) -> None:
        records, self._pending_records = self._pending_records, {}
        for record in records.values():
            self._show_relay_verdict_change(self._directory.update_relay_record(record))

    def _show_relay_verdict_change(self, change: RelayVerdictChange) -> None:
        url = change.record.url
        if change.previous is change.current:
            self._model.refresh_relay_url(change.current, url)
        else:
            if change.previous is not None:
                self._model.remove_relay_url(change.previous, url)
            self._model.insert_relay_url(change.current, url)
        if url == self._selected_url:
            self._show_relay_card(change.current, url)

    def _select_relay_row(self, current: QModelIndex) -> None:
        if not current.isValid():
            return
        verdict, url = self._model.locate_relay_row(self._proxy.mapToSource(current).row())
        self._selected_url = url
        self._show_relay_card(verdict, url)

    def _show_relay_card(self, verdict: RelayVerdict, url: RelayUrl) -> None:
        page = QWidget()
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(RelayCard(self._directory.select_relay_records_by_verdict(verdict)[url], verdict))
        page_layout.addStretch(1)
        self._detail.setWidget(page)
