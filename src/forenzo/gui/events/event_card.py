import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from forenzo.core.directory.model import RelayUrl
from forenzo.core.sampler.model import EventSighting
from forenzo.gui.directory.shared.constants import LAYOUT_GAP
from forenzo.gui.events.constants import CARD_HEADER_LENGTH, CARD_OBJECT_NAME, CARD_PADDING, JSON_INDENT, RELAY_SEPARATOR


class EventCard(QWidget):
    def __init__(self, sighting: EventSighting) -> None:
        super().__init__()
        header = QLabel(sighting.event_id[-CARD_HEADER_LENGTH:])
        header.setToolTip(sighting.event_id)
        body = QLabel(format_event_json(sighting.raw_json))
        body.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        body.setWordWrap(True)
        body.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._relay_label = QLabel()
        self._relay_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._relay_label.setWordWrap(True)
        for label in (header, body, self._relay_label):
            label.setTextFormat(Qt.TextFormat.PlainText)

        frame = QFrame()
        frame.setObjectName(CARD_OBJECT_NAME)
        frame_layout = QVBoxLayout(frame)
        frame_layout.setContentsMargins(CARD_PADDING, CARD_PADDING, CARD_PADDING, CARD_PADDING)
        frame_layout.addWidget(header)
        frame_layout.addWidget(body)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(frame)
        layout.addWidget(self._relay_label)

        self._relay_urls: list[RelayUrl] = []
        self.add_relay_url(sighting.relay_url)

    def add_relay_url(self, url: RelayUrl) -> None:
        if url in self._relay_urls:
            return
        self._relay_urls.append(url)
        self._relay_label.setText(RELAY_SEPARATOR.join(self._relay_urls))


def format_event_json(raw_json: str) -> str:
    return json.dumps(json.loads(raw_json), indent=JSON_INDENT, ensure_ascii=False)
