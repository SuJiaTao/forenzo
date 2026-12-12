import json
import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.core.content.format import format_event_age, format_npub, format_short_npub
from forenzo.core.content.model import EventView
from forenzo.core.content.parse import parse_event_view
from forenzo.core.directory.model import RelayUrl
from forenzo.core.sampler.model import EventSighting
from forenzo.gui.directory.shared.constants import LAYOUT_GAP
from forenzo.gui.events.card_frame import CardFrame
from forenzo.gui.events.constants import (
    CARD_BORDER_RADIUS,
    CARD_BORDER_WIDTH,
    CONTENT_ICON_NAME,
    IDENTICON_OBJECT_NAME,
    IDENTICON_SIZE,
    JSON_ICON_NAME,
    JSON_INDENT,
    JSON_TOGGLE_SIZE,
    RELAY_SEPARATOR,
    TITLE_SEPARATOR,
)
from forenzo.gui.events.icon_switch import IconSwitch
from forenzo.gui.events.wrapping_text_view import WrappingTextView
from forenzo.gui.identicon.paint import render_identicon_image


class EventCard(QWidget):
    def __init__(self, sighting: EventSighting) -> None:
        super().__init__()
        self._view = parse_event_view(sighting.raw_json)
        self._json_toggle = IconSwitch(load_bootstrap_icon(CONTENT_ICON_NAME), load_bootstrap_icon(JSON_ICON_NAME), JSON_TOGGLE_SIZE)
        self._json_toggle.toggled.connect(self._swap_event_text)
        self._text_view = WrappingTextView()
        self._relay_view = WrappingTextView(Qt.AlignmentFlag.AlignRight)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(CardFrame(self._text_view, _build_card_header(self._view, int(time.time())), self._json_toggle))
        layout.addWidget(self._relay_view)

        self._relay_urls: list[RelayUrl] = []
        self.add_relay_url(sighting.relay_url)
        self._swap_event_text()

    def add_relay_url(self, url: RelayUrl) -> None:
        if url in self._relay_urls:
            return
        self._relay_urls.append(url)
        self._relay_view.setPlainText(RELAY_SEPARATOR.join(self._relay_urls))

    def _swap_event_text(self) -> None:
        if self._json_toggle.isChecked():
            self._text_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            self._text_view.setPlainText(format_event_json(self._view.raw_json))
        else:
            self._text_view.setFont(QFont())
            self._text_view.setPlainText(self._view.content)


def _build_card_header(view: EventView, now: int) -> QWidget:
    identicon = QLabel()
    identicon.setObjectName(IDENTICON_OBJECT_NAME)
    identicon.setFixedSize(IDENTICON_SIZE, IDENTICON_SIZE)
    identicon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    inner_size = IDENTICON_SIZE - 2 * CARD_BORDER_WIDTH
    image = render_identicon_image(view.author, inner_size, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, identicon.devicePixelRatioF())
    identicon.setPixmap(QPixmap.fromImage(image))
    parts = [format_short_npub(view.author), format_event_age(view.created_at, now), view.post_type.value]
    title = QLabel(TITLE_SEPARATOR.join([*parts, view.client] if view.client else parts))
    title.setTextFormat(Qt.TextFormat.PlainText)
    title.setToolTip(f"{view.event_id}\n{format_npub(view.author)}")
    header = QWidget()
    layout = QHBoxLayout(header)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(LAYOUT_GAP)
    layout.addWidget(identicon)
    layout.addWidget(title)
    return header


def format_event_json(raw_json: str) -> str:
    return json.dumps(json.loads(raw_json), indent=JSON_INDENT, ensure_ascii=False)
