import logging
from typing import override

from PySide6.QtCore import Qt
from PySide6.QtGui import QCloseEvent, QResizeEvent
from PySide6.QtWidgets import QMainWindow, QSplitter, QTabWidget

from forenzo.core.logs.constants import DISPLAYED_LOGGER_NAMES
from forenzo.core.relays.index import load_relay_index
from forenzo.core.relays.persistence.paths import resolve_relay_database_path
from forenzo.core.relays.usability import build_default_usability_rules
from forenzo.core.users.index import load_user_index
from forenzo.core.users.persistence.paths import resolve_user_database_path
from forenzo.gui.app.constants import (
    EVENTS_TAB_TITLE,
    LOG_MAX_HEIGHT_FRACTION,
    MAIN_SPLITTER_SIZES,
    RELAYS_TAB_TITLE,
    USERS_TAB_TITLE,
    WINDOW_SCREEN_FRACTION,
    WINDOW_TITLE,
)
from forenzo.gui.app.log_panel.panel import LogPanel
from forenzo.gui.events.panel import EventPanel
from forenzo.gui.relays.panel import RelayPanel
from forenzo.gui.services.relay_service import RelayServiceController
from forenzo.gui.services.user_service import UserService
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore
from forenzo.gui.theme.constants import LAYOUT_GAP
from forenzo.gui.users.panel import UserPanel


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        available = self.screen().availableGeometry()
        self.resize(int(available.width() * WINDOW_SCREEN_FRACTION), int(available.height() * WINDOW_SCREEN_FRACTION))
        self.move(available.center() - self.rect().center())
        relays = RelayStore(load_relay_index(resolve_relay_database_path(), build_default_usability_rules()))
        user_database_path = resolve_user_database_path()
        users = UserStore(load_user_index(user_database_path))
        self._relay_service = RelayServiceController(relays)
        self._user_service = UserService(relays, users, user_database_path)
        self._panel = RelayPanel(relays, self._relay_service)
        self._events = EventPanel(relays)
        self._users = UserPanel(relays, users, self._user_service)
        tabs = QTabWidget()
        tabs.addTab(self._panel, RELAYS_TAB_TITLE)
        tabs.addTab(self._users, USERS_TAB_TITLE)
        tabs.addTab(self._events, EVENTS_TAB_TITLE)
        self._log = LogPanel()
        for name in DISPLAYED_LOGGER_NAMES:
            self._log.attach(logging.getLogger(name))
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(tabs)
        split.addWidget(self._log)
        split.setSizes(list(MAIN_SPLITTER_SIZES))
        split.setHandleWidth(LAYOUT_GAP)
        split.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        self.setCentralWidget(split)
        self._relay_service.start_relay_service()
        self._user_service.start_user_service()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        self._log.setMaximumHeight(int(self.height() * LOG_MAX_HEIGHT_FRACTION))
        super().resizeEvent(event)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        self._relay_service.shutdown_relay_service()
        self._events.shutdown_event_panel()
        self._user_service.shutdown_user_service()
        for name in DISPLAYED_LOGGER_NAMES:
            self._log.detach(logging.getLogger(name))
        super().closeEvent(event)
