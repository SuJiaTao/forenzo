import time
from functools import partial
from typing import override

from PySide6.QtCore import QSize

from forenzo.core.events.format import format_event_age, format_event_json, format_npub
from forenzo.core.events.parse import parse_event_view
from forenzo.core.fetch.model import FetchedEvent
from forenzo.gui.feed.constants import FEED_CARD_WIDTH
from forenzo.gui.identicon.label import build_identicon_label, show_avatar_image
from forenzo.gui.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.gui.media.constants import MEDIA_PICTURE_INDEX
from forenzo.gui.media.fetcher import build_media_image_key
from forenzo.gui.relays.relay_strip import RelayDescriber, RelayStrip
from forenzo.gui.stores.images import ImageKey, current_image_store
from forenzo.gui.stores.model import StoreChange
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
        self._picture_key = build_media_image_key(event.author, MEDIA_PICTURE_INDEX)
        self._show_stored_avatar()
        current_image_store().changed.connect(self._apply_image_change)

    @override
    def sizeHint(self) -> QSize:
        return QSize(FEED_CARD_WIDTH, super().sizeHint().height())

    def _apply_image_change(self, change: StoreChange[ImageKey]) -> None:
        if self._picture_key in change.upserted:
            self._show_stored_avatar()

    def _show_stored_avatar(self) -> None:
        if (picture := current_image_store().find_image(self._picture_key)) is not None:
            show_avatar_image(self.icon, picture)
