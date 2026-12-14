import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.core.events.format import format_event_age, format_event_json, format_npub, format_short_npub
from forenzo.core.events.model import EventView
from forenzo.core.events.parse import parse_event_view
from forenzo.core.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.core.relays.model import RelayUrl
from forenzo.core.sampler.model import Sighting
from forenzo.gui.events.card_frame import CardFrame
from forenzo.gui.identicon.label import build_identicon_label
from forenzo.gui.theme.constants import LAYOUT_GAP
from forenzo.gui.widgets.constants import CONTENT_ICON_NAME, IDENTICON_SIZE, JSON_ICON_NAME, JSON_TOGGLE_SIZE, RELAY_SEPARATOR, TITLE_SEPARATOR
from forenzo.gui.widgets.icon_switch import IconSwitch
from forenzo.gui.widgets.wrapping_text_view import WrappingTextView


class EventCard(QWidget):
    def __init__(self, sighting: Sighting) -> None:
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
    parts = [format_short_npub(view.author), format_event_age(view.created_at, now), view.post_type.value]
    title = QLabel(TITLE_SEPARATOR.join([*parts, view.client] if view.client else parts))
    title.setTextFormat(Qt.TextFormat.PlainText)
    title.setToolTip(f"{view.event_id}\n{format_npub(view.author)}")
    header = QWidget()
    layout = QHBoxLayout(header)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(LAYOUT_GAP)
    layout.addWidget(build_identicon_label(TRUCHET_IDENTICON_STYLE, bytes.fromhex(view.author), IDENTICON_SIZE))
    layout.addWidget(title)
    return header
