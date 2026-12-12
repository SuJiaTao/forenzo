import dataclasses
import logging
from concurrent.futures import Future

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QSplitter, QVBoxLayout, QWidget

from forenzo.core.directory.crawler.url import extract_host
from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict, RelayVerdictChange
from forenzo.core.directory.refresh.model import RefreshUpdate
from forenzo.core.directory.refresh.refresh import build_default_refresh_config, start_relay_directory_refresh
from forenzo.core.directory.relay_directory import load_relay_directory
from forenzo.core.directory.store.paths import resolve_directory_database_path
from forenzo.core.directory.usability import build_default_usability_rules
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.directory.constants import (
    COLUMN_TITLES,
    FORCE_STOP_BUTTON_TEXT,
    LOGGER_NAME,
    MAIN_SPLITTER_SIZES,
    REFRESH_PLAN_BUILDERS,
    SMOKE_NODE_CAP,
    START_BUTTON_TEXT,
    START_BUTTON_WIDTH,
    STOP_BUTTON_TEXT,
    VERDICT_COLORS,
)
from forenzo.gui.directory.log_panel.panel import LogPanel
from forenzo.gui.directory.shared.constants import HEADER_HEIGHT, LAYOUT_GAP


class _RefreshBridge(QObject):
    updated = Signal(object)
    finished = Signal(object)


class DirectoryPanel(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._directory = load_relay_directory(resolve_directory_database_path(), build_default_usability_rules())
        self._token = CancelToken()
        self._items: dict[RelayUrl, QListWidgetItem] = {}
        self._bridge = _RefreshBridge(self)
        self._bridge.updated.connect(self._apply_refresh_update)
        self._bridge.finished.connect(self._finish_relay_directory_refresh)

        self._plan_box = QComboBox()
        self._plan_box.addItems(list(REFRESH_PLAN_BUILDERS))
        self._plan_box.setFixedHeight(HEADER_HEIGHT)
        self._start_button = QPushButton(START_BUTTON_TEXT)
        self._start_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._start_button.clicked.connect(self._start_relay_directory_refresh)
        self._stop_button = QPushButton(STOP_BUTTON_TEXT)
        self._stop_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._stop_button.setEnabled(False)
        self._stop_button.clicked.connect(self._stop_relay_directory_refresh)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._plan_box)
        header.addWidget(self._start_button)
        header.addWidget(self._stop_button)
        header.addStretch(1)

        self._lists = {verdict: QListWidget() for verdict in RelayVerdict}
        for verdict in RelayVerdict:
            for record in self._directory.select_relay_records_by_verdict(verdict).values():
                self._insert_relay_item(record, verdict)
        columns = QWidget()
        columns_layout = QHBoxLayout(columns)
        columns_layout.setContentsMargins(0, 0, 0, 0)
        columns_layout.setSpacing(LAYOUT_GAP)
        for verdict, relay_list in self._lists.items():
            column = QVBoxLayout()
            column.addWidget(QLabel(COLUMN_TITLES[verdict]))
            column.addWidget(relay_list, 1)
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

    def shutdown_directory_panel(self) -> None:
        self._token.request_hard_cancel()
        self._log.detach(logging.getLogger(LOGGER_NAME))

    def _start_relay_directory_refresh(self) -> None:
        self._set_refresh_controls(running=True)
        defaults = build_default_refresh_config(REFRESH_PLAN_BUILDERS[self._plan_box.currentText()]())
        config = dataclasses.replace(defaults, crawl=dataclasses.replace(defaults.crawl, node_cap=SMOKE_NODE_CAP))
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
        if (error := future.exception()) is not None:
            logging.getLogger(LOGGER_NAME).error("refresh failed", exc_info=error)
        self._set_refresh_controls(running=False)

    def _set_refresh_controls(self, *, running: bool) -> None:
        self._plan_box.setEnabled(not running)
        self._start_button.setEnabled(not running)
        self._stop_button.setEnabled(running)
        self._stop_button.setText(STOP_BUTTON_TEXT)

    def _apply_refresh_update(self, update: RefreshUpdate) -> None:
        if update.record is not None:
            self._show_relay_verdict_change(self._directory.update_relay_record(update.record))

    def _show_relay_verdict_change(self, change: RelayVerdictChange) -> None:
        if change.previous is change.current:
            return
        if (item := self._items.get(change.record.url)) is not None:
            current_list = item.listWidget()
            current_list.takeItem(current_list.row(item))
        self._insert_relay_item(change.record, change.current)

    def _insert_relay_item(self, record: RelayRecord, verdict: RelayVerdict) -> None:
        item = self._items.get(record.url)
        if item is None:
            item = QListWidgetItem(extract_host(record.url))
            item.setToolTip(record.url)
            self._items[record.url] = item
        item.setBackground(QColor(VERDICT_COLORS[verdict]))
        self._lists[verdict].insertItem(0, item)
