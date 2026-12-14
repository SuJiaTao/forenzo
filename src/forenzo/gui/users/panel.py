import logging
from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from forenzo.core.relays.glyph import pick_relay_glyph
from forenzo.core.relays.model import RelayUrl
from forenzo.core.relays.summary import read_relay_name
from forenzo.core.shared.keys import PubkeyHex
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
from forenzo.gui.theme.constants import HEADER_HEIGHT, LAYOUT_GAP
from forenzo.gui.users.constants import (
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
from forenzo.gui.widgets.card_pager import CardPager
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
        self._unresolved_authors: dict[PubkeyHex, UnresolvedAuthor] = {}
        self._filter_fields: dict[PubkeyHex, dict[str, str]] = {}
        self._media_fetcher = MediaFetcher(self)
        self._pager = CardPager[PubkeyHex](self._build_user_card, USER_CARD_MIN_WIDTH)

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

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(self._pager, 1)
        self._show_user_change(StoreChange(upserted=self._users.snapshot_user_keys()))

    def _show_discovery_state(self) -> None:
        self._clear_button.setEnabled(not self._service.is_running)

    def _show_user_change(self, change: StoreChange[PubkeyHex]) -> None:
        if change.cleared:
            self._unresolved_authors.clear()
            self._filter_fields.clear()
        for pubkey in change.removed:
            self._filter_fields.pop(pubkey, None)
        for pubkey in change.upserted:
            if (record := self._users.find_user_record(pubkey)) is None:
                continue
            self._unresolved_authors.pop(pubkey, None)
            self._filter_fields[pubkey] = build_user_filter_fields(record, self._find_relay_name)
            card = self._pager.find_page_card(pubkey)
            if isinstance(card, UserCard):
                card.show_user_record(record)
            elif card is not None:
                self._pager.forget_page_cards((pubkey,))
        self._show_user_keys()

    def _show_unresolved_authors(self, authors: object) -> None:
        for author in cast(tuple[UnresolvedAuthor, ...], authors):
            if self._users.find_user_record(author.pubkey) is None and author.pubkey not in self._unresolved_authors:
                self._unresolved_authors[author.pubkey] = author
                self._filter_fields[author.pubkey] = build_unresolved_filter_fields(author.pubkey)
        overflow = len(self._unresolved_authors) - UNRESOLVED_AUTHOR_LIMIT
        for pubkey in list(self._unresolved_authors)[: max(0, overflow)]:
            del self._unresolved_authors[pubkey]
            del self._filter_fields[pubkey]
        self._show_user_keys()

    def _filter_user_cards(self, _text: str) -> None:
        self._show_user_keys(reset=True)

    def _build_user_card(self, pubkey: PubkeyHex) -> Card:
        if (record := self._users.find_user_record(pubkey)) is not None:
            return UserCard(record, self._media_fetcher, self._describe_relay)
        return UnresolvedCard(self._unresolved_authors[pubkey])

    def _find_relay_name(self, url: RelayUrl) -> str | None:
        record = self._relays.find_relay_record(url)
        return read_relay_name(record) if record is not None else None

    def _describe_relay(self, url: RelayUrl) -> RelayLabel:
        name = self._find_relay_name(url)
        label = format_relay_label(url)
        return RelayLabel(f"{name}\n{label}" if name else label, pick_relay_glyph(name, url))

    def _show_user_keys(self, *, reset: bool = False) -> None:
        query = parse_filter_query(self._filter_box.text(), USER_FILTER_CATEGORIES)
        users = [record.pubkey for record in self._users.list_user_records()]
        shown_users = [pubkey for pubkey in users if match_filter_query(query, self._filter_fields[pubkey])]
        shown_unresolved = [pubkey for pubkey in self._unresolved_authors if match_filter_query(query, self._filter_fields[pubkey])]
        self._pager.show_page_keys([*shown_users, *shown_unresolved], reset=reset)
        count_format = USER_FILTER_COUNT_FORMAT if query else USER_COUNT_FORMAT
        self._count_label.setText(
            count_format.format(
                shown_users=len(shown_users), users=len(users), shown_unresolved=len(shown_unresolved), unresolved=len(self._unresolved_authors)
            )
        )
