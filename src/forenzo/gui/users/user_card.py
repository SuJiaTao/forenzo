import time
from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.core.content.format import format_event_age, format_event_json, format_npub, format_short_npub
from forenzo.core.content.parse import parse_event_view
from forenzo.core.identicon.contrast import pick_contrast_text_color
from forenzo.core.identicon.model import HsvColor
from forenzo.core.identicon.truchet import TRUCHET_IDENTICON_STYLE
from forenzo.core.media.palette import pick_dominant_color
from forenzo.core.users.model import UserRecord
from forenzo.core.users.profile import is_bridged_profile, read_display_name, read_profile_media_urls, read_profile_summary
from forenzo.core.users.relays import read_relay_list_rows
from forenzo.gui.identicon.label import build_identicon_label, show_avatar_image
from forenzo.gui.media.fetch_button import MediaFetchButton
from forenzo.gui.media.fetcher import MediaFetcher, MediaImageResults
from forenzo.gui.media.image import pick_worst_media_result, read_image_pixels
from forenzo.gui.shared.constants import (
    CONTENT_ICON_NAME,
    JSON_ICON_NAME,
    JSON_TOGGLE_SIZE,
    LAYOUT_GAP,
    RELAY_SEPARATOR,
    TITLE_SEPARATOR,
)
from forenzo.gui.shared.icon_switch import IconSwitch
from forenzo.gui.shared.wrapping_text_view import WrappingTextView
from forenzo.gui.users.banner_frame import BannerFrame
from forenzo.gui.users.constants import BRIDGED_LABEL, JSON_BLOCK_SEPARATOR, NAME_COLOR_STYLE, USER_AVATAR_SIZE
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
        self._name_label = QLabel()
        self._meta_label = QLabel()
        title = QWidget()
        title.setToolTip(format_npub(pubkey))
        title_layout = QVBoxLayout(title)
        title_layout.setContentsMargins(0, 0, 0, LAYOUT_GAP)
        title_layout.setSpacing(0)
        title_layout.addStretch(1)
        for label in (self._name_label, self._meta_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            title_layout.addWidget(label)
        self._show_title_color(base)
        self._profile_json = record.profile_json
        self._json_toggle = IconSwitch(load_bootstrap_icon(CONTENT_ICON_NAME), load_bootstrap_icon(JSON_ICON_NAME), JSON_TOGGLE_SIZE)
        self._json_toggle.toggled.connect(self._show_profile_page)
        self._fields_view = ProfileFieldsView()
        self._json_view = WrappingTextView()
        self._json_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.addWidget(self._fields_view)
        body_layout.addWidget(self._json_view)
        self._relay_view = WrappingTextView(Qt.AlignmentFlag.AlignRight)
        banner_color = QColor.fromHsvF(base.hue, base.saturation, base.value)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        self._banner = BannerFrame(body, self._avatar, title, self._media_button, self._json_toggle, banner_color)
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
        self._name_label.setText(read_display_name(record.profile_json))
        self._meta_label.setText(TITLE_SEPARATOR.join(parts))
        self._profile_json = record.profile_json
        self._fields_view.show_profile_summary(read_profile_summary(record.profile_json), read_relay_list_rows(record.relay_list_jsons))
        self._json_view.setPlainText(
            JSON_BLOCK_SEPARATOR.join(format_event_json(raw) for raw in (record.profile_json, *record.relay_list_jsons.values()))
        )
        self._show_profile_page()
        self._relay_view.setPlainText(RELAY_SEPARATOR.join(record.relay_urls))
        if self._media_button.isEnabled():
            self._media_button.setVisible(any(read_profile_media_urls(record.profile_json)))

    def _show_profile_page(self) -> None:
        json_shown = self._json_toggle.isChecked()
        self._json_view.setVisible(json_shown)
        self._fields_view.setVisible(not json_shown)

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
            self._show_title_color(dominant)
        worst = pick_worst_media_result([result for result in (picture, banner) if result is not None])
        self._media_button.show_media_fetch_status(worst.status, worst.detail)

    def _show_title_color(self, color: HsvColor) -> None:
        style = NAME_COLOR_STYLE.format(color=pick_contrast_text_color(color))
        for label in (self._name_label, self._meta_label):
            label.setStyleSheet(style)
