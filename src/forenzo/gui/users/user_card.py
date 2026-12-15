import time
from functools import partial
from typing import cast

from PySide6.QtGui import QColor

from forenzo.core.events.format import format_event_age, format_event_json, format_npub, format_short_npub
from forenzo.core.events.parse import parse_event_view
from forenzo.core.users.model import UserRecord
from forenzo.core.users.profile import is_bridged_profile, read_display_name, read_profile_media_urls, read_profile_summary
from forenzo.core.users.relay_lists import read_relay_list_urls
from forenzo.gui.identicon.label import build_identicon_label, pick_identicon_banner_color, show_avatar_image
from forenzo.gui.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.gui.media.constants import MEDIA_BANNER_INDEX, MEDIA_PICTURE_INDEX
from forenzo.gui.media.fetch_button import MediaFetchButton
from forenzo.gui.media.fetcher import MediaFetcher, MediaImageResults, build_media_image_key
from forenzo.gui.media.image import pick_worst_media_result, read_image_pixels
from forenzo.gui.media.palette import pick_dominant_color
from forenzo.gui.relays.relay_strip import RelayDescriber, RelayStrip
from forenzo.gui.stores.images import current_image_store
from forenzo.gui.users.constants import BRIDGED_LABEL, JSON_BLOCK_SEPARATOR
from forenzo.gui.users.profile_view import ProfileFieldsView
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.constants import TITLE_SEPARATOR
from forenzo.gui.widgets.json_switch_view import JsonSwitchView
from forenzo.gui.widgets.title_block import TitleBlock


class UserCard(Card):
    def __init__(self, record: UserRecord, fetcher: MediaFetcher, describe_relay: RelayDescriber) -> None:
        pubkey = bytes.fromhex(record.pubkey)
        title = TitleBlock()
        title.setToolTip(format_npub(record.pubkey))
        media_button = MediaFetchButton()
        fields_view = ProfileFieldsView(describe_relay)
        body = JsonSwitchView(fields_view)
        relay_strip = RelayStrip(describe_relay)
        banner_color = pick_identicon_banner_color(pubkey)
        build_avatar = partial(build_identicon_label, TRUCHET_IDENTICON_STYLE, pubkey)
        super().__init__(build_avatar, title, body.json_toggle, body, banner_color=banner_color, banner_action=media_button, footer=relay_strip)
        self._pubkey = record.pubkey
        self._fetcher = fetcher
        self._avatar = self.icon
        self._title = title
        self._media_button = media_button
        self._media_button.clicked.connect(self._request_media_images)
        self._profile_json = record.profile_json
        self._fields_view = fields_view
        self._body = body
        self._relay_strip = relay_strip
        self.show_user_record(record)
        self._show_stored_media_images()

    def show_user_record(self, record: UserRecord) -> None:
        view = parse_event_view(record.profile_json)
        parts = [format_short_npub(view.author), format_event_age(view.created_at, int(time.time()))]
        if view.client:
            parts.append(view.client)
        if is_bridged_profile(view.tags):
            parts.append(BRIDGED_LABEL)
        self._title.show_title_text(read_display_name(record.profile_json), TITLE_SEPARATOR.join(parts))
        self._profile_json = record.profile_json
        self._fields_view.show_profile_summary(read_profile_summary(record.profile_json), read_relay_list_urls(record.relay_list_jsons))
        self._body.show_json_text(
            JSON_BLOCK_SEPARATOR.join(format_event_json(raw) for raw in (record.profile_json, *record.relay_list_jsons.values()))
        )
        self._relay_strip.show_relay_urls(record.relay_urls)
        if self._media_button.isEnabled():
            self._media_button.setVisible(any(read_profile_media_urls(record.profile_json)))

    def _request_media_images(self) -> None:
        self._media_button.show_media_fetching()
        self._fetcher.fetched.connect(self._show_media_images)
        self._fetcher.request_media_images(self._pubkey, read_profile_media_urls(self._profile_json))

    def _show_media_images(self, key: str, results: object) -> None:
        if key != self._pubkey:
            return
        self._fetcher.fetched.disconnect(self._show_media_images)
        self._show_stored_media_images()
        picture, banner = cast(MediaImageResults, results)
        worst = pick_worst_media_result([result for result in (picture, banner) if result is not None])
        self._media_button.show_media_fetch_status(worst.status, worst.detail)

    def _show_stored_media_images(self) -> None:
        images = current_image_store()
        picture = images.find_image(build_media_image_key(self._pubkey, MEDIA_PICTURE_INDEX))
        banner = images.find_image(build_media_image_key(self._pubkey, MEDIA_BANNER_INDEX))
        if picture is not None:
            show_avatar_image(self._avatar, picture)
        if banner is not None:
            self.show_banner_image(banner)
        elif picture is not None and (dominant := pick_dominant_color(read_image_pixels(picture))) is not None:
            self.show_banner_color(QColor.fromHsvF(dominant.hue, dominant.saturation, dominant.value))
