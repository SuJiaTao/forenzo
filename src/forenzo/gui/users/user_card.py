import time
from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.core.content.format import format_event_age, format_event_json, format_npub, format_short_npub
from forenzo.core.content.parse import parse_event_view
from forenzo.core.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.core.media.palette import pick_dominant_color
from forenzo.core.users.model import UserRecord
from forenzo.core.users.profile import is_bridged_profile, read_display_name, read_profile_media_urls, read_profile_summary
from forenzo.core.users.relays import read_relay_list_rows
from forenzo.gui.identicon.label import build_identicon_label, show_avatar_image
from forenzo.gui.media.fetch_button import MediaFetchButton
from forenzo.gui.media.fetcher import MediaFetcher, MediaImageResults
from forenzo.gui.media.image import pick_worst_media_result, read_image_pixels
from forenzo.gui.shared.constants import LAYOUT_GAP, RELAY_SEPARATOR, TITLE_SEPARATOR
from forenzo.gui.shared.json_switch_view import JsonSwitchView
from forenzo.gui.shared.title_block import TitleBlock
from forenzo.gui.shared.wrapping_text_view import WrappingTextView
from forenzo.gui.users.banner_frame import BannerFrame
from forenzo.gui.users.constants import BRIDGED_LABEL, JSON_BLOCK_SEPARATOR, USER_AVATAR_SIZE
from forenzo.gui.users.profile_view import ProfileFieldsView


class UserCard(QWidget):
    def __init__(self, record: UserRecord, fetcher: MediaFetcher) -> None:
        super().__init__()
        pubkey = bytes.fromhex(record.pubkey)
        base = TRUCHET_IDENTICON_STYLE.derive_identicon_drawing(pubkey).base
        self._pubkey = record.pubkey
        self._fetcher = fetcher
        self._avatar = build_identicon_label(TRUCHET_IDENTICON_STYLE, pubkey, USER_AVATAR_SIZE)
        self._media_button = MediaFetchButton()
        self._media_button.clicked.connect(self._request_media_images)
        self._title = TitleBlock()
        self._title.setToolTip(format_npub(pubkey))
        self._title.show_title_color(base)
        self._profile_json = record.profile_json
        self._fields_view = ProfileFieldsView()
        self._body = JsonSwitchView(self._fields_view)
        self._relay_view = WrappingTextView(Qt.AlignmentFlag.AlignRight)
        banner_color = QColor.fromHsvF(base.hue, base.saturation, base.value)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        self._banner = BannerFrame(self._body, self._avatar, self._title, self._media_button, self._body.json_toggle, banner_color)
        layout.addWidget(self._banner)
        layout.addWidget(self._relay_view)
        self.show_user_record(record)

    def show_user_record(self, record: UserRecord) -> None:
        view = parse_event_view(record.profile_json)
        parts = [format_short_npub(view.author), format_event_age(view.created_at, int(time.time()))]
        if view.client:
            parts.append(view.client)
        if is_bridged_profile(view.tags):
            parts.append(BRIDGED_LABEL)
        self._title.show_title_text(read_display_name(record.profile_json), TITLE_SEPARATOR.join(parts))
        self._profile_json = record.profile_json
        self._fields_view.show_profile_summary(read_profile_summary(record.profile_json), read_relay_list_rows(record.relay_list_jsons))
        self._body.show_json_text(
            JSON_BLOCK_SEPARATOR.join(format_event_json(raw) for raw in (record.profile_json, *record.relay_list_jsons.values()))
        )
        self._relay_view.setPlainText(RELAY_SEPARATOR.join(record.relay_urls))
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
        picture, banner = cast(MediaImageResults, results)
        if picture is not None and picture.image is not None:
            show_avatar_image(self._avatar, picture.image)
        if banner is not None and banner.image is not None:
            self._banner.show_banner_image(banner.image)
        elif picture is not None and picture.image is not None and (dominant := pick_dominant_color(read_image_pixels(picture.image))) is not None:
            self._banner.show_banner_color(QColor.fromHsvF(dominant.hue, dominant.saturation, dominant.value))
            self._title.show_title_color(dominant)
        worst = pick_worst_media_result([result for result in (picture, banner) if result is not None])
        self._media_button.show_media_fetch_status(worst.status, worst.detail)
