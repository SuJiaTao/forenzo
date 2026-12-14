import time
from functools import partial
from typing import override

from PySide6.QtCore import QSize

from forenzo.core.events.format import format_event_age, format_event_json, format_npub
from forenzo.core.events.parse import parse_event_view
from forenzo.core.fetch.model import FetchedEvent
from forenzo.core.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.gui.feed.constants import FEED_CARD_WIDTH
from forenzo.gui.identicon.label import build_identicon_label
from forenzo.gui.relays.relay_strip import RelayDescriber, RelayStrip
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.constants import TITLE_SEPARATOR
from forenzo.gui.widgets.json_switch_view import JsonSwitchView
from forenzo.gui.widgets.title_block import TitleBlock
from forenzo.gui.widgets.wrapping_text_view import WrappingTextView


class FeedCard(Card):
    def __init__(self, event: FetchedEvent, name: str, describe_relay: RelayDescriber) -> None:
        view = parse_event_view(event.raw_json)
        parts = [format_event_age(view.created_at, int(time.time())), view.post_type.value]
        title = TitleBlock()
        title.show_title_text(name, TITLE_SEPARATOR.join([*parts, view.client] if view.client else parts))
        title.setToolTip(f"{view.event_id}\n{format_npub(view.author)}")
        text_view = WrappingTextView()
        text_view.setPlainText(view.content)
        body = JsonSwitchView(text_view)
        body.show_json_text(format_event_json(event.raw_json))
        relay_strip = RelayStrip(describe_relay)
        relay_strip.show_relay_urls([event.relay_url])
        build_avatar = partial(build_identicon_label, TRUCHET_IDENTICON_STYLE, bytes.fromhex(view.author))
        super().__init__(build_avatar, title, body.json_toggle, body, footer=relay_strip)

    @override
    def sizeHint(self) -> QSize:
        return QSize(FEED_CARD_WIDTH, super().sizeHint().height())
