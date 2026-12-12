import dataclasses
import logging
from concurrent.futures import Future

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QSplitter, QVBoxLayout, QWidget

from forenzo.core.directory.crawler.url import extract_host
from forenzo.core.directory.model import RelayRecord, RelayUrl, RelayVerdict
from forenzo.core.directory.refresh.model import RefreshUpdate
from forenzo.core.directory.refresh.refresh import build_default_refresh_config, start_relay_directory_refresh
from forenzo.core.directory.usability import build_default_usability_rules, classify_relay_usability
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.directory.constants import (
    COLUMN_TITLES,
    LOGGER_NAME,
    MAIN_SPLITTER_SIZES,
    REFRESH_PLAN_BUILDERS,
    SMOKE_NODE_CAP,
    START_BUTTON_TEXT,
    START_BUTTON_WIDTH,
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
        self._rules = build_default_usability_rules()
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
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._plan_box)
        header.addWidget(self._start_button)
        header.addStretch(1)

        self._lists = {verdict: QListWidget() for verdict in RelayVerdict}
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
        self._start_button.setEnabled(False)
        self._plan_box.setEnabled(False)
        defaults = build_default_refresh_config(REFRESH_PLAN_BUILDERS[self._plan_box.currentText()]())
        config = dataclasses.replace(defaults, crawl=dataclasses.replace(defaults.crawl, node_cap=SMOKE_NODE_CAP))
        self._token = CancelToken()
        future = start_relay_directory_refresh(config, self._bridge.updated.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)

    def _finish_relay_directory_refresh(self, future: Future[None]) -> None:
        if (error := future.exception()) is not None:
            logging.getLogger(LOGGER_NAME).error("refresh failed", exc_info=error)
        self._start_button.setEnabled(True)
        self._plan_box.setEnabled(True)

    def _apply_refresh_update(self, update: RefreshUpdate) -> None:
        if update.record is not None:
            self._place_relay_record(update.record)

    def _place_relay_record(self, record: RelayRecord) -> None:
        target = self._lists[classify_relay_usability(record, self._rules)]
        item = self._items.get(record.url)
        if item is None:
            item = QListWidgetItem(extract_host(record.url))
            item.setToolTip(record.url)
            self._items[record.url] = item
        elif (current := item.listWidget()) is not target:
            current.takeItem(current.row(item))
        else:
            return
        item.setBackground(QColor(VERDICT_COLORS[classify_relay_usability(record, self._rules)]))
        target.addItem(item)
