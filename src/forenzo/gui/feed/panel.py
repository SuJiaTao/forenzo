from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from forenzo.core.events.format import format_short_npub
from forenzo.core.shared.keys import EventIdHex
from forenzo.core.users.profile import read_display_name
from forenzo.gui.feed.constants import FEED_CARD_WIDTH, FEED_EXHAUSTED_FORMAT, FEED_SEARCHING_FORMAT, FEED_STATUS_FORMAT
from forenzo.gui.feed.feed_card import FeedCard
from forenzo.gui.relays.relay_strip import describe_relay_url
from forenzo.gui.services.feed_service import FeedService
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.stores.users import UserStore
from forenzo.gui.theme.constants import HEADER_HEIGHT, LAYOUT_GAP
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.card_pager import CardPager


class FeedPanel(QWidget):
    def __init__(self, relays: RelayStore, users: UserStore, feed: FeedService) -> None:
        super().__init__()
        self._relays = relays
        self._users = users
        self._feed = feed
        self._feed.state_changed.connect(self._show_feed_state)
        self._status_label = QLabel()
        self._status_label.setTextFormat(Qt.TextFormat.PlainText)
        self._status_label.setFixedHeight(HEADER_HEIGHT)
        self._pager = CardPager[EventIdHex](
            self._build_feed_card,
            FEED_CARD_WIDTH,
            max_columns=1,
            card_alignment=Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignHCenter,
            extendable=True,
        )
        self._pager.end_reached.connect(self._feed.reveal_more_events)
        self._pager.page_changed.connect(self._feed.show_feed_page)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._status_label)
        header.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(self._pager, 1)
        self._show_feed_state()

    def _show_feed_state(self) -> None:
        revealed = self._feed.revealed_event_ids
        self._pager.show_page_keys(revealed)
        status_format = FEED_SEARCHING_FORMAT if self._feed.is_searching else FEED_EXHAUSTED_FORMAT if self._feed.is_exhausted else FEED_STATUS_FORMAT
        self._status_label.setText(status_format.format(shown=len(revealed)))

    def _build_feed_card(self, event_id: EventIdHex) -> Card:
        event = self._feed.find_revealed_event(event_id)
        record = self._users.find_user_record(event.author)
        name = read_display_name(record.profile_json) if record is not None else format_short_npub(event.author)
        return FeedCard(event, name, partial(describe_relay_url, self._relays))
