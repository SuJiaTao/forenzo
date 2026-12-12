import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.core.directory.model import RelayUrl
from forenzo.core.sampler.model import EventSighting
from forenzo.gui.directory.shared.constants import LAYOUT_GAP
from forenzo.gui.events.card_frame import CardFrame
from forenzo.gui.events.constants import CARD_HEADER_LENGTH, CONTENT_ICON_NAME, JSON_ICON_NAME, JSON_INDENT, JSON_TOGGLE_SIZE, RELAY_SEPARATOR
from forenzo.gui.events.icon_switch import IconSwitch
from forenzo.gui.events.wrapping_text_view import WrappingTextView


class EventCard(QWidget):
    def __init__(self, sighting: EventSighting) -> None:
        super().__init__()
        self._raw_json = sighting.raw_json
        header = QLabel(sighting.event_id[-CARD_HEADER_LENGTH:])
        header.setTextFormat(Qt.TextFormat.PlainText)
        header.setToolTip(sighting.event_id)
        self._json_toggle = IconSwitch(load_bootstrap_icon(CONTENT_ICON_NAME), load_bootstrap_icon(JSON_ICON_NAME), JSON_TOGGLE_SIZE)
        self._json_toggle.toggled.connect(self._swap_event_text)
        self._text_view = WrappingTextView()
        self._relay_view = WrappingTextView(Qt.AlignmentFlag.AlignRight)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(CardFrame(self._text_view, header, self._json_toggle))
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
            self._text_view.setPlainText(format_event_json(self._raw_json))
        else:
            self._text_view.setFont(QFont())
            self._text_view.setPlainText(read_event_content(self._raw_json))


def format_event_json(raw_json: str) -> str:
    return json.dumps(json.loads(raw_json), indent=JSON_INDENT, ensure_ascii=False)


def read_event_content(raw_json: str) -> str:
    event: dict[str, object] = json.loads(raw_json)
    content = event.get("content")
    return content if isinstance(content, str) else ""
