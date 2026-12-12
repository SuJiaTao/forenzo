import time

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.core.content.format import format_event_age, format_event_json, format_npub, format_short_npub
from forenzo.core.content.parse import parse_event_view
from forenzo.core.identicon.contrast import pick_contrast_text_color
from forenzo.core.identicon.derive import derive_identicon_spec
from forenzo.core.users.model import UserRecord
from forenzo.core.users.profile import format_profile_summary, is_bridged_profile, read_display_name
from forenzo.gui.identicon.label import build_identicon_label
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
from forenzo.gui.users.constants import BRIDGED_LABEL, NAME_COLOR_STYLE


class UserCard(QWidget):
    def __init__(self, record: UserRecord) -> None:
        super().__init__()
        pubkey = bytes.fromhex(record.pubkey)
        base = derive_identicon_spec(pubkey).base
        self._name_label = QLabel()
        self._meta_label = QLabel()
        title = QWidget()
        title.setToolTip(format_npub(pubkey))
        title_layout = QVBoxLayout(title)
        title_layout.setContentsMargins(0, 0, 0, 0)
        title_layout.setSpacing(0)
        title_layout.addStretch(1)
        for label in (self._name_label, self._meta_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setStyleSheet(NAME_COLOR_STYLE.format(color=pick_contrast_text_color(base)))
            title_layout.addWidget(label)
        title_layout.addStretch(1)
        self._profile_json = record.profile_json
        self._json_toggle = IconSwitch(load_bootstrap_icon(CONTENT_ICON_NAME), load_bootstrap_icon(JSON_ICON_NAME), JSON_TOGGLE_SIZE)
        self._json_toggle.toggled.connect(self._swap_profile_text)
        self._text_view = WrappingTextView()
        self._relay_view = WrappingTextView(Qt.AlignmentFlag.AlignRight)
        banner_color = QColor.fromHsvF(base.hue, base.saturation, base.value)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(BannerFrame(self._text_view, build_identicon_label(pubkey), title, self._json_toggle, banner_color))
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
        self._swap_profile_text()
        self._relay_view.setPlainText(RELAY_SEPARATOR.join(record.relay_urls))

    def _swap_profile_text(self) -> None:
        if self._json_toggle.isChecked():
            self._text_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
            self._text_view.setPlainText(format_event_json(self._profile_json))
        else:
            self._text_view.setFont(QFont())
            self._text_view.setPlainText(format_profile_summary(self._profile_json))
