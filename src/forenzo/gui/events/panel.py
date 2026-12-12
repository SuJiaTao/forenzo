import logging
import secrets
from concurrent.futures import Future

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QScrollArea, QVBoxLayout, QWidget

from forenzo.core.directory.model import RelayVerdict
from forenzo.core.directory.relay_directory import RelayDirectory
from forenzo.core.sampler.model import Sighting
from forenzo.core.sampler.sample import build_default_sampler_config, start_relay_sampling
from forenzo.core.sampler.strategies import build_event_sample_strategy
from forenzo.core.shared.cancellation import CancelToken
from forenzo.gui.events.constants import CARD_SPACING, CLEAR_BUTTON_TEXT, COLLECT_BUTTON_TEXT
from forenzo.gui.events.event_card import EventCard
from forenzo.gui.shared.constants import HEADER_HEIGHT, LAYOUT_GAP, START_BUTTON_WIDTH

_log = logging.getLogger(__name__)


class _SamplerBridge(QObject):
    sighted = Signal(object)
    finished = Signal(object)


class EventPanel(QWidget):
    def __init__(self, directory: RelayDirectory) -> None:
        super().__init__()
        self._directory = directory
        self._token = CancelToken()
        self._cards: dict[str, EventCard] = {}
        self._bridge = _SamplerBridge(self)
        self._bridge.sighted.connect(self._show_event_sighting)
        self._bridge.finished.connect(self._finish_event_sampling)

        self._collect_button = QPushButton(COLLECT_BUTTON_TEXT)
        self._collect_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._collect_button.clicked.connect(self._start_event_sampling)
        self._clear_button = QPushButton(CLEAR_BUTTON_TEXT)
        self._clear_button.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
        self._clear_button.clicked.connect(self._clear_event_cards)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(self._collect_button)
        header.addWidget(self._clear_button)
        header.addStretch(1)

        cards = QWidget()
        self._card_layout = QVBoxLayout(cards)
        self._card_layout.setContentsMargins(0, 0, 0, 0)
        self._card_layout.setSpacing(CARD_SPACING)
        self._card_layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(cards)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        layout.addWidget(scroll, 1)

    def shutdown_event_panel(self) -> None:
        self._token.request_hard_cancel()

    def _start_event_sampling(self) -> None:
        urls = list(self._directory.select_relay_records_by_verdict(RelayVerdict.AVAILABLE))
        secrets.SystemRandom().shuffle(urls)
        self._set_sampling_controls(running=True)
        self._token = CancelToken()
        config = build_default_sampler_config()
        future = start_relay_sampling(urls, config, build_event_sample_strategy(config.crawl), frozenset(), self._bridge.sighted.emit, self._token)
        future.add_done_callback(self._bridge.finished.emit)

    def _finish_event_sampling(self, future: Future[None]) -> None:
        if (error := future.exception()) is not None:
            _log.error("event sampling failed", exc_info=error)
        self._set_sampling_controls(running=False)

    def _set_sampling_controls(self, *, running: bool) -> None:
        self._collect_button.setEnabled(not running)
        self._clear_button.setEnabled(not running)

    def _show_event_sighting(self, sighting: Sighting) -> None:
        if (card := self._cards.get(sighting.key)) is not None:
            card.add_relay_url(sighting.relay_url)
            return
        card = EventCard(sighting)
        self._cards[sighting.key] = card
        self._card_layout.insertWidget(0, card)

    def _clear_event_cards(self) -> None:
        for card in self._cards.values():
            card.deleteLater()
        self._cards.clear()
