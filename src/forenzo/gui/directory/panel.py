import logging
from concurrent.futures import Future
from typing import override

from PySide6.QtCore import QObject, QSortFilterProxyModel, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QResizeEvent
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QListView, QMessageBox, QPushButton, QSplitter, QVBoxLayout, QWidget

from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict, RelayVerdictChange
from forenzo.core.directory.refresh.model import RefreshUpdate
from forenzo.core.directory.refresh.refresh import start_relay_directory_refresh
from forenzo.core.directory.relay_directory import clear_relay_directory, load_relay_directory
from forenzo.core.directory.store.lease import RelayStoreBusyError
from forenzo.core.directory.store.paths import resolve_directory_database_path
from forenzo.core.directory.usability import build_default_usability_rules
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.directory.constants import (
    CLEAR_BUTTON_TEXT,
    CLEAR_DIALOG_TEXT,
    CLEAR_DIALOG_TITLE,
    COLUMN_TITLES,
    FILTER_BOX_WIDTH,
    FILTER_PLACEHOLDER_TEXT,
    FORCE_STOP_BUTTON_TEXT,
    LOG_MAX_HEIGHT_FRACTION,
    LOGGER_NAME,
    MAIN_SPLITTER_SIZES,
    OLDEST_FIRST_VERDICTS,
    REFRESH_CONFIG_BUILDERS,
    START_BUTTON_TEXT,
    START_BUTTON_WIDTH,
    STOP_BUTTON_TEXT,
    UPDATE_FLUSH_INTERVAL_MS,
    VERDICT_COLORS,
)
from forenzo.gui.directory.log_panel.panel import LogPanel
from forenzo.gui.directory.relay_list.model import RelayListModel
from forenzo.gui.directory.relay_list.title import RelayListTitle
from forenzo.gui.directory.shared.constants import HEADER_HEIGHT, LAYOUT_GAP
from forenzo.gui.directory.shared.flat_combo_box import FlatComboBox


class _RefreshBridge(QObject):
    updated = Signal(object)
    finished = Signal(object)


class DirectoryPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._directory = load_relay_directory(resolve_directory_database_path(), build_default_usability_rules())
        self._token = CancelToken()
        self._pending_records: dict[RelayUrl, RelayRecord] = {}
        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(UPDATE_FLUSH_INTERVAL_MS)
        self._flush_timer.timeout.connect(self._flush_relay_records)
        self._bridge = _RefreshBridge(self)
        self._bridge.updated.connect(self._apply_refresh_update)
        self._bridge.finished.connect(self._finish_relay_directory_refresh)

        self._plan_box = FlatComboBox()
        self._plan_box.addItems(list(REFRESH_CONFIG_BUILDERS))
        self._plan_box.setFixedHeight(HEADER_HEIGHT)
        popup = self._plan_box.view().window()
        popup.setWindowFlags(popup.windowFlags() | Qt.WindowType.FramelessWindowHint | Qt.WindowType.NoDropShadowWindowHint)
        popup.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._start_button = QPushButton(START_BUTTON_TEXT)
        self._start_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._start_button.clicked.connect(self._start_relay_directory_refresh)
        self._stop_button = QPushButton(STOP_BUTTON_TEXT)
        self._stop_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._stop_button.setEnabled(False)
        self._stop_button.clicked.connect(self._stop_relay_directory_refresh)
        self._clear_button = QPushButton(CLEAR_BUTTON_TEXT)
        self._clear_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._clear_button.clicked.connect(self._clear_relay_directory)
        self._filter_box = QLineEdit()
        self._filter_box.setPlaceholderText(FILTER_PLACEHOLDER_TEXT)
        self._filter_box.setClearButtonEnabled(True)
        self._filter_box.setFixedSize(FILTER_BOX_WIDTH, HEADER_HEIGHT)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._plan_box)
        header.addWidget(self._start_button)
        header.addWidget(self._stop_button)
        header.addWidget(self._clear_button)
        header.addStretch(1)
        header.addWidget(self._filter_box)

        self._models = {
            verdict: RelayListModel(
                self._directory.select_relay_records_by_verdict(verdict),
                QColor(VERDICT_COLORS[verdict]),
                self,
                newest_first=verdict not in OLDEST_FIRST_VERDICTS,
            )
            for verdict in RelayVerdict
        }
        columns = QWidget()
        columns_layout = QHBoxLayout(columns)
        columns_layout.setContentsMargins(0, 0, 0, 0)
        columns_layout.setSpacing(LAYOUT_GAP)
        for verdict, model in self._models.items():
            proxy = QSortFilterProxyModel(self)
            proxy.setSourceModel(model)
            proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            self._filter_box.textChanged.connect(proxy.setFilterFixedString)
            view = QListView()
            view.setUniformItemSizes(True)
            view.setModel(proxy)
            column = QVBoxLayout()
            column.addWidget(RelayListTitle(COLUMN_TITLES[verdict], model))
            column.addWidget(view, 1)
            columns_layout.addLayout(column, 1)

        self._log = LogPanel()
        self._log.attach(logging.getLogger(LOGGER_NAME))
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(columns)
        split.addWidget(self._log)
        split.setSizes(list(MAIN_SPLITTER_SIZES))
        split.setHandleWidth(LAYOUT_GAP)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(split, 1)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        self._log.setMaximumHeight(int(self.window().height() * LOG_MAX_HEIGHT_FRACTION))
        super().resizeEvent(event)

    def shutdown_directory_panel(self) -> None:
        self._token.request_hard_cancel()
        self._log.detach(logging.getLogger(LOGGER_NAME))

    def _start_relay_directory_refresh(self) -> None:
        self._set_refresh_controls(running=True)
        config = REFRESH_CONFIG_BUILDERS[self._plan_box.currentText()]()
        self._token = CancelToken()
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
        if (error := future.exception()) is not None:
            logging.getLogger(LOGGER_NAME).error("refresh failed", exc_info=error)
        self._set_refresh_controls(running=False)

    def _clear_relay_directory(self) -> None:
        if QMessageBox.question(self, CLEAR_DIALOG_TITLE, CLEAR_DIALOG_TEXT) != QMessageBox.StandardButton.Yes:
            return
        try:
            clear_relay_directory(resolve_directory_database_path(), self._directory)
        except RelayStoreBusyError:
            logging.getLogger(LOGGER_NAME).warning("relay directory is busy, stop the refresh first")
            return
        for model in self._models.values():
            model.reload_relay_urls()

    def _set_refresh_controls(self, *, running: bool) -> None:
        self._plan_box.setEnabled(not running)
        self._start_button.setEnabled(not running)
        self._clear_button.setEnabled(not running)
        self._stop_button.setEnabled(running)
        self._stop_button.setText(STOP_BUTTON_TEXT)

    def _apply_refresh_update(self, update: RefreshUpdate) -> None:
        if update.record is None:
            return
        self._pending_records[update.record.url] = update.record
        if not self._flush_timer.isActive():
            self._flush_timer.start()

    def _flush_relay_records(self) -> None:
        records, self._pending_records = self._pending_records, {}
        for record in records.values():
            self._show_relay_verdict_change(self._directory.update_relay_record(record))

    def _show_relay_verdict_change(self, change: RelayVerdictChange) -> None:
        if change.previous is change.current:
            self._models[change.current].refresh_relay_url(change.record.url)
            return
        if change.previous is not None:
            self._models[change.previous].remove_relay_url(change.record.url)
        self._models[change.current].insert_relay_url(change.record.url)
