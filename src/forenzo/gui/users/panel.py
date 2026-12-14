import logging
from collections.abc import Iterable
from typing import cast, override

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QScrollArea, QVBoxLayout, QWidget

from forenzo.core.relays.glyph import pick_relay_glyph
from forenzo.core.relays.model import RelayUrl
from forenzo.core.relays.summary import read_relay_name
from forenzo.core.shared.keys import PubkeyHex
from forenzo.core.shared.model import FilterQuery
from forenzo.core.shared.query import match_filter_query, parse_filter_query
from forenzo.core.users.constants import USER_FILTER_CATEGORIES
from forenzo.core.users.filter import build_unresolved_filter_fields, build_user_filter_fields
from forenzo.core.users.model import UnresolvedAuthor
from forenzo.gui.media.fetcher import MediaFetcher
from forenzo.gui.relays.relay_list.format import format_relay_label
from forenzo.gui.relays.relay_strip import RelayLabel
from forenzo.gui.services.user_service import UserService
from forenzo.gui.stores.model import StoreChange
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore
from forenzo.gui.theme.constants import CARD_SPACING, HEADER_HEIGHT, LAYOUT_GAP
from forenzo.gui.users.constants import (
    LAYOUT_DELAY_MS,
    UNRESOLVED_AUTHOR_LIMIT,
    USER_CARD_MIN_WIDTH,
    USER_COUNT_FORMAT,
    USER_FILTER_COUNT_FORMAT,
    USER_FILTER_PLACEHOLDER_TEXT,
    USER_FILTER_TOOLTIP,
)
from forenzo.gui.users.unresolved_card import UnresolvedCard
from forenzo.gui.users.user_card import UserCard
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.constants import CLEAR_BUTTON_TEXT, COLLECT_BUTTON_TEXT, FILTER_BOX_WIDTH
from forenzo.gui.widgets.header_button import HeaderButton

_log = logging.getLogger(__name__)


class UserPanel(QWidget):
    def __init__(self, relays: RelayStore, users: UserStore, service: UserService) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._users.changed.connect(self._show_user_change)
        self._service = service
        self._service.state_changed.connect(self._show_discovery_state)
        self._service.unresolved_authors_found.connect(self._show_unresolved_authors)
        self._cards: dict[PubkeyHex, UserCard] = {}
        self._unresolved_cards: dict[PubkeyHex, UnresolvedCard] = {}
        self._filter_fields: dict[PubkeyHex, dict[str, str]] = {}
        self._media_fetcher = MediaFetcher(self)
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(LAYOUT_DELAY_MS)
        self._layout_timer.timeout.connect(self._lay_out_user_cards)

        self._collect_button = HeaderButton(COLLECT_BUTTON_TEXT)
        self._collect_button.clicked.connect(self._service.request_more_users)
        self._clear_button = HeaderButton(CLEAR_BUTTON_TEXT)
        self._clear_button.clicked.connect(self._service.clear_user_records)
        self._filter_box = QLineEdit()
        self._filter_box.setPlaceholderText(USER_FILTER_PLACEHOLDER_TEXT)
        self._filter_box.setToolTip(USER_FILTER_TOOLTIP)
        self._filter_box.setClearButtonEnabled(True)
        self._filter_box.setFixedSize(FILTER_BOX_WIDTH, HEADER_HEIGHT)
        self._filter_box.textChanged.connect(self._filter_user_cards)
        self._count_label = QLabel()
        self._count_label.setTextFormat(Qt.TextFormat.PlainText)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._collect_button)
        header.addWidget(self._clear_button)
        header.addWidget(self._filter_box)
        header.addWidget(self._count_label)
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
        self._show_user_change(StoreChange(upserted=self._users.snapshot_user_keys()))

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._layout_timer.start()

    def _show_discovery_state(self) -> None:
        self._clear_button.setEnabled(not self._service.is_running)

    def _show_user_change(self, change: StoreChange[PubkeyHex]) -> None:
        if change.cleared:
            self._remove_user_cards(set(self._cards))
            self._remove_unresolved_cards(set(self._unresolved_cards))
        self._remove_user_cards(change.removed)
        self._remove_unresolved_cards(change.upserted)
        for pubkey in change.upserted:
            if (record := self._users.find_user_record(pubkey)) is None:
                continue
            self._filter_fields[pubkey] = build_user_filter_fields(record, self._find_relay_name)
            if (card := self._cards.get(pubkey)) is not None:
                card.show_user_record(record)
            else:
                self._cards[pubkey] = UserCard(record, self._media_fetcher, self._describe_relay)
        self._layout_timer.start()

    def _show_unresolved_authors(self, authors: object) -> None:
        for author in cast(tuple[UnresolvedAuthor, ...], authors):
            if author.pubkey not in self._cards and author.pubkey not in self._unresolved_cards:
                self._unresolved_cards[author.pubkey] = UnresolvedCard(author)
                self._filter_fields[author.pubkey] = build_unresolved_filter_fields(author.pubkey)
        overflow = len(self._unresolved_cards) - UNRESOLVED_AUTHOR_LIMIT
        self._remove_unresolved_cards(list(self._unresolved_cards)[: max(0, overflow)])
        self._layout_timer.start()

    def _filter_user_cards(self, _text: str) -> None:
        self._layout_timer.start()

    def _find_relay_name(self, url: RelayUrl) -> str | None:
        record = self._relays.find_relay_record(url)
        return read_relay_name(record) if record is not None else None

    def _describe_relay(self, url: RelayUrl) -> RelayLabel:
        name = self._find_relay_name(url)
        label = format_relay_label(url)
        return RelayLabel(f"{name}\n{label}" if name else label, pick_relay_glyph(name, url))

    def _lay_out_user_cards(self) -> None:
        columns = max(1, (self._scroll.viewport().width() + CARD_SPACING) // (USER_CARD_MIN_WIDTH + CARD_SPACING))
        for card in (*self._cards.values(), *self._unresolved_cards.values()):
            self._grid.removeWidget(card)
            card.hide()
        query = parse_filter_query(self._filter_box.text(), USER_FILTER_CATEGORIES)
        users = [(record.pubkey, self._cards[record.pubkey]) for record in self._users.list_user_records()]
        shown_users = self._select_matching_cards(query, users)
        shown_unresolved = self._select_matching_cards(query, self._unresolved_cards.items())
        for index, card in enumerate([*shown_users, *shown_unresolved]):
            self._grid.addWidget(card, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
            card.show()
        count_format = USER_FILTER_COUNT_FORMAT if query else USER_COUNT_FORMAT
        self._count_label.setText(
            count_format.format(
                shown_users=len(shown_users), users=len(users), shown_unresolved=len(shown_unresolved), unresolved=len(self._unresolved_cards)
            )
        )
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 1 if column < columns else 0)

    def _select_matching_cards(self, query: FilterQuery, cards: Iterable[tuple[PubkeyHex, Card]]) -> list[Card]:
        return [card for pubkey, card in cards if match_filter_query(query, self._filter_fields[pubkey])]

    def _remove_user_cards(self, pubkeys: Iterable[PubkeyHex]) -> None:
        for pubkey in pubkeys:
            if (card := self._cards.pop(pubkey, None)) is not None:
                card.deleteLater()
                del self._filter_fields[pubkey]

    def _remove_unresolved_cards(self, pubkeys: Iterable[PubkeyHex]) -> None:
        for pubkey in pubkeys:
            if (card := self._unresolved_cards.pop(pubkey, None)) is not None:
                card.deleteLater()
                del self._filter_fields[pubkey]
