import logging
from functools import partial

from PySide6.QtCore import QModelIndex, QSize, QSortFilterProxyModel, Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QListView, QMessageBox, QScrollArea, QSplitter, QVBoxLayout, QWidget

from forenzo.core.relays.model import RelayUrl, RelayVerdict
from forenzo.core.relays.service.model import ServiceStatus
from forenzo.core.relays.service.settings import load_refresh_settings, save_refresh_settings
from forenzo.core.settings.database import resolve_settings_database_path
from forenzo.gui.relays.constants import (
    CLEAR_ALL_BUTTON_TEXT,
    CLEAR_DIALOG_TEXT,
    CLEAR_DIALOG_TITLE,
    CLEAR_PENDING_BUTTON_TEXT,
    FILTER_PLACEHOLDER_TEXT,
    FORCE_STOP_BUTTON_TEXT,
    GROWTH_STATE_TITLES,
    PAUSE_BUTTON_TEXT,
    PAUSED_STATUS_TEXT,
    PAUSING_STATUS_TEXT,
    QUEUED_BUTTON_FORMAT,
    RESUME_BUTTON_TEXT,
    SERVICE_ACTIVITY_TITLES,
    SERVICE_STATUS_FORMAT,
    SETTINGS_BUTTON_TEXT,
    STARTING_STATUS_TEXT,
)
from forenzo.gui.relays.model import ClearScope
from forenzo.gui.relays.relay_card import RelayCard
from forenzo.gui.relays.relay_list.constants import RELAY_FILTER_ROLE, RELAY_ICON_SIZE, RELAY_ITEM_SPACING, SWEEP_FRAME_MS
from forenzo.gui.relays.relay_list.delegate import RelayItemDelegate
from forenzo.gui.relays.relay_list.model import RelayListModel
from forenzo.gui.relays.relay_list.title import RelayListTitle
from forenzo.gui.relays.settings_dialog import RefreshSettingsDialog
from forenzo.gui.services.relay_service import RelayServiceController
from forenzo.gui.stores.model import StoreChange
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.theme.constants import HEADER_HEIGHT, LAYOUT_GAP
from forenzo.gui.widgets.constants import FILTER_BOX_WIDTH
from forenzo.gui.widgets.header_button import HeaderButton

_log = logging.getLogger(__name__)


class RelayPanel(QWidget):
    def __init__(self, relays: RelayStore, service: RelayServiceController) -> None:
        super().__init__()
        self._relays = relays
        self._service = service
        self._service.state_changed.connect(self._show_service_state)
        self._service.status_reported.connect(self._show_service_status)
        self._service.relay_started.connect(self._mark_relay_processing)
        self._service.relay_fetched.connect(self._unmark_relay_processing)

        self._pause_button = HeaderButton(PAUSE_BUTTON_TEXT)
        self._pause_button.clicked.connect(self._service.toggle_relay_service_pause)
        self._settings_button = HeaderButton(SETTINGS_BUTTON_TEXT)
        self._settings_button.clicked.connect(self._edit_refresh_settings)
        self._clear_pending_button = HeaderButton(CLEAR_PENDING_BUTTON_TEXT)
        self._clear_pending_button.clicked.connect(partial(self._request_relay_index_clear, ClearScope.PENDING))
        self._clear_all_button = HeaderButton(CLEAR_ALL_BUTTON_TEXT)
        self._clear_all_button.clicked.connect(partial(self._request_relay_index_clear, ClearScope.ALL))
        self._filter_box = QLineEdit()
        self._filter_box.setPlaceholderText(FILTER_PLACEHOLDER_TEXT)
        self._filter_box.setClearButtonEnabled(True)
        self._filter_box.setFixedSize(FILTER_BOX_WIDTH, HEADER_HEIGHT)
        self._status_label = QLabel(STARTING_STATUS_TEXT)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._pause_button)
        header.addWidget(self._settings_button)
        header.addWidget(self._clear_pending_button)
        header.addWidget(self._clear_all_button)
        header.addWidget(self._status_label)
        header.addStretch(1)
        header.addWidget(self._filter_box)

        self._model = RelayListModel(self._relays, self.devicePixelRatioF(), self)
        self._relays.changed.connect(self._show_relay_change)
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

    def _request_relay_index_clear(self, scope: ClearScope) -> None:
        if scope is ClearScope.ALL and QMessageBox.question(self, CLEAR_DIALOG_TITLE, CLEAR_DIALOG_TEXT) != QMessageBox.StandardButton.Yes:
            return
        self._service.request_relay_index_clear(scope)

    def _show_clear_buttons(self) -> None:
        queued = self._service.queued_clear
        for button, scope, text in (
            (self._clear_pending_button, ClearScope.PENDING, CLEAR_PENDING_BUTTON_TEXT),
            (self._clear_all_button, ClearScope.ALL, CLEAR_ALL_BUTTON_TEXT),
        ):
            button.setText(QUEUED_BUTTON_FORMAT.format(text=text) if queued is scope else text)
            button.setEnabled(queued is None or (scope is ClearScope.ALL and queued is ClearScope.PENDING))

    def _edit_refresh_settings(self) -> None:
        path = resolve_settings_database_path()
        dialog = RefreshSettingsDialog(load_refresh_settings(path), self)
        if dialog.exec():
            save_refresh_settings(path, dialog.read_refresh_settings())

    def _show_service_state(self) -> None:
        running, stopping = self._service.is_running, self._service.is_stopping
        if not running:
            self._model.clear_relay_processing()
            self._update_sweep_timer()
        self._pause_button.setText(FORCE_STOP_BUTTON_TEXT if stopping else PAUSE_BUTTON_TEXT if running else RESUME_BUTTON_TEXT)
        self._status_label.setText(PAUSING_STATUS_TEXT if stopping else STARTING_STATUS_TEXT if running else PAUSED_STATUS_TEXT)
        self._show_clear_buttons()

    def _show_service_status(self, status: ServiceStatus) -> None:
        self._status_label.setText(
            SERVICE_STATUS_FORMAT.format(
                state=GROWTH_STATE_TITLES[status.state],
                activity=SERVICE_ACTIVITY_TITLES[status.activity],
                available=status.available,
                pending=status.pending,
                known=status.known,
            )
        )

    def _mark_relay_processing(self, url: RelayUrl) -> None:
        self._model.mark_relay_processing(url)
        self._update_sweep_timer()

    def _unmark_relay_processing(self, url: RelayUrl) -> None:
        self._model.unmark_relay_processing(url)
        self._update_sweep_timer()

    def _update_sweep_timer(self) -> None:
        if self._model.has_processing_relays != self._sweep_timer.isActive():
            self._sweep_timer.start() if self._model.has_processing_relays else self._sweep_timer.stop()

    def _show_relay_change(self, change: StoreChange[RelayUrl]) -> None:
        if change.cleared or change.removed:
            self._selected_url = None
            self._detail.setWidget(QWidget())
        elif (url := self._selected_url) is not None and url in change.upserted and (verdict := self._relays.find_relay_verdict(url)) is not None:
            self._show_relay_card(verdict, url)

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
        page_layout.addWidget(RelayCard(self._relays.select_relay_records_by_verdict(verdict)[url], verdict))
        page_layout.addStretch(1)
        self._detail.setWidget(page)
