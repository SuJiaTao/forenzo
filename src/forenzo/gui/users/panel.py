import logging
import secrets
import time
from collections.abc import Iterable
from concurrent.futures import Future
from typing import override

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QScrollArea, QVBoxLayout, QWidget

from forenzo.core.directory.glyph import pick_relay_glyph
from forenzo.core.directory.model import RelayTrait, RelayUrl, RelayVerdict
from forenzo.core.directory.relay_directory import RelayDirectory
from forenzo.core.directory.summary import read_relay_name
from forenzo.core.directory.usability import collect_relay_traits
from forenzo.core.sampler.constants import MAX_FOLLOWUP_RELAYS
from forenzo.core.sampler.model import Sighting
from forenzo.core.sampler.sample import build_default_sampler_config, start_relay_sampling
from forenzo.core.sampler.strategies import build_user_sample_strategy
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.directory.relay_list.format import format_relay_label
from forenzo.gui.media.fetcher import MediaFetcher
from forenzo.gui.stores.model import StoreChange
from forenzo.gui.stores.users import UserStore
from forenzo.gui.theme.constants import CARD_SPACING, LAYOUT_GAP
from forenzo.gui.ui.constants import CLEAR_BUTTON_TEXT, COLLECT_BUTTON_TEXT
from forenzo.gui.ui.header_button import HeaderButton
from forenzo.gui.ui.relay_strip import RelayLabel
from forenzo.gui.users.constants import LAYOUT_DELAY_MS, USER_CARD_MIN_WIDTH
from forenzo.gui.users.user_card import UserCard

_log = logging.getLogger(__name__)


class _SamplerBridge(QObject):
    sighted = Signal(object)
    finished = Signal(object)


class UserPanel(QWidget):
    def __init__(self, directory: RelayDirectory, users: UserStore) -> None:
        super().__init__()
        self._directory = directory
        self._token = CancelToken()
        self._users = users
        self._users.changed.connect(self._show_user_change)
        self._cards: dict[str, UserCard] = {}
        self._media_fetcher = MediaFetcher(self)
        self._bridge = _SamplerBridge(self)
        self._bridge.sighted.connect(self._show_user_sighting)
        self._bridge.finished.connect(self._finish_user_sampling)
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(LAYOUT_DELAY_MS)
        self._layout_timer.timeout.connect(self._lay_out_user_cards)

        self._collect_button = HeaderButton(COLLECT_BUTTON_TEXT)
        self._collect_button.clicked.connect(self._start_user_sampling)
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

    def shutdown_user_panel(self) -> None:
        self._token.request_hard_cancel()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._layout_timer.start()

    def _start_user_sampling(self) -> None:
        available = self._directory.select_relay_records_by_verdict(RelayVerdict.AVAILABLE)
        urls = list(available)
        indexers = [url for url, record in available.items() if RelayTrait.INDEXER in collect_relay_traits(record)]
        for shuffled in (urls, indexers):
            secrets.SystemRandom().shuffle(shuffled)
        self._set_sampling_controls(running=True)
        self._token = CancelToken()
        config = build_default_sampler_config()
        strategy = build_user_sample_strategy(config.crawl, tuple(indexers[:MAX_FOLLOWUP_RELAYS]))
        future = start_relay_sampling(urls, config, strategy, self._users.snapshot_user_keys(), self._bridge.sighted.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)

    def _finish_user_sampling(self, future: Future[None]) -> None:
        if (error := future.exception()) is not None:
            _log.error("user sampling failed", exc_info=error)
        self._set_sampling_controls(running=False)

    def _set_sampling_controls(self, *, running: bool) -> None:
        self._collect_button.setEnabled(not running)
        self._clear_button.setEnabled(not running)

    def _show_user_sighting(self, sighting: Sighting) -> None:
        self._users.apply_user_sightings((sighting,), time.time())

    def _show_user_change(self, change: StoreChange[str]) -> None:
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
        record = self._directory.find_relay_record(url)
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

    def _remove_user_cards(self, pubkeys: Iterable[str]) -> None:
        for pubkey in pubkeys:
            if (card := self._cards.pop(pubkey, None)) is not None:
                card.deleteLater()
