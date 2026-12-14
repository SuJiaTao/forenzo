import logging
from collections.abc import Iterable
from typing import override

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from forenzo.core.relays.glyph import pick_relay_glyph
from forenzo.core.relays.model import RelayUrl
from forenzo.core.relays.summary import read_relay_name
from forenzo.core.shared.keys import PubkeyHex
from forenzo.gui.media.fetcher import MediaFetcher
from forenzo.gui.relays.relay_list.format import format_relay_label
from forenzo.gui.relays.relay_strip import RelayLabel
from forenzo.gui.services.user_discovery import UserDiscovery
from forenzo.gui.stores.model import StoreChange
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore
from forenzo.gui.theme.constants import CARD_SPACING, LAYOUT_GAP
from forenzo.gui.users.constants import LAYOUT_DELAY_MS, USER_CARD_MIN_WIDTH
from forenzo.gui.users.user_card import UserCard
from forenzo.gui.widgets.constants import CLEAR_BUTTON_TEXT, COLLECT_BUTTON_TEXT
from forenzo.gui.widgets.header_button import HeaderButton

_log = logging.getLogger(__name__)


class UserPanel(QWidget):
    def __init__(self, relays: RelayStore, users: UserStore, discovery: UserDiscovery) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._users.changed.connect(self._show_user_change)
        self._discovery = discovery
        self._discovery.state_changed.connect(self._show_discovery_state)
        self._cards: dict[PubkeyHex, UserCard] = {}
        self._media_fetcher = MediaFetcher(self)
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(LAYOUT_DELAY_MS)
        self._layout_timer.timeout.connect(self._lay_out_user_cards)

        self._collect_button = HeaderButton(COLLECT_BUTTON_TEXT)
        self._collect_button.clicked.connect(self._discovery.start_user_discovery)
        self._clear_button = HeaderButton(CLEAR_BUTTON_TEXT)
        self._clear_button.clicked.connect(self._clear_user_cards)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._collect_button)
        header.addWidget(self._clear_button)
        header.addStretch(1)

        cards = QWidget()
        cards_layout = QVBoxLayout(cards)
        cards_layout.setContentsMargins(0, 0, 0, 0)
        self._grid = QGridLayout()
        self._grid.setSpacing(CARD_SPACING)
        cards_layout.addLayout(self._grid)
        cards_layout.addStretch(1)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(cards)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(self._scroll, 1)

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._layout_timer.start()

    def _show_discovery_state(self) -> None:
        running = self._discovery.is_running
        self._collect_button.setEnabled(not running)
        self._clear_button.setEnabled(not running)

    def _show_user_change(self, change: StoreChange[PubkeyHex]) -> None:
        if change.cleared:
            self._remove_user_cards(set(self._cards))
        self._remove_user_cards(change.removed)
        for pubkey in change.upserted:
            if (record := self._users.find_user_record(pubkey)) is None:
                continue
            if (card := self._cards.get(pubkey)) is not None:
                card.show_user_record(record)
            else:
                self._cards[pubkey] = UserCard(record, self._media_fetcher, self._describe_relay)
        self._layout_timer.start()

    def _describe_relay(self, url: RelayUrl) -> RelayLabel:
        record = self._relays.find_relay_record(url)
        name = read_relay_name(record) if record is not None else None
        label = format_relay_label(url)
        return RelayLabel(f"{name}\n{label}" if name else label, pick_relay_glyph(name, url))

    def _lay_out_user_cards(self) -> None:
        columns = max(1, (self._scroll.viewport().width() + CARD_SPACING) // (USER_CARD_MIN_WIDTH + CARD_SPACING))
        for card in self._cards.values():
            self._grid.removeWidget(card)
        for index, record in enumerate(self._users.list_users_by_last_seen()):
            self._grid.addWidget(self._cards[record.pubkey], index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 1 if column < columns else 0)

    def _clear_user_cards(self) -> None:
        self._users.clear_user_records()

    def _remove_user_cards(self, pubkeys: Iterable[PubkeyHex]) -> None:
        for pubkey in pubkeys:
            if (card := self._cards.pop(pubkey, None)) is not None:
                card.deleteLater()
