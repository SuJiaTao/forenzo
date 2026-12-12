from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFontDatabase
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.core.content.format import format_event_json, format_npub
from forenzo.core.identicon.contrast import pick_contrast_text_color
from forenzo.core.identicon.derive import derive_identicon_spec
from forenzo.core.users.model import UserRecord
from forenzo.core.users.profile import read_display_name
from forenzo.gui.identicon.label import build_identicon_label
from forenzo.gui.shared.constants import LAYOUT_GAP, RELAY_SEPARATOR
from forenzo.gui.shared.wrapping_text_view import WrappingTextView
from forenzo.gui.users.banner_frame import BannerFrame
from forenzo.gui.users.constants import NAME_COLOR_STYLE


class UserCard(QWidget):
    def __init__(self, record: UserRecord) -> None:
        super().__init__()
        pubkey = bytes.fromhex(record.pubkey)
        base = derive_identicon_spec(pubkey).base
        self._name_label = QLabel()
        self._name_label.setTextFormat(Qt.TextFormat.PlainText)
        self._name_label.setStyleSheet(NAME_COLOR_STYLE.format(color=pick_contrast_text_color(base)))
        self._name_label.setToolTip(format_npub(pubkey))
        self._json_view = WrappingTextView()
        self._json_view.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self._relay_view = WrappingTextView(Qt.AlignmentFlag.AlignRight)
        banner_color = QColor.fromHsvF(base.hue, base.saturation, base.value)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(BannerFrame(self._json_view, build_identicon_label(pubkey), self._name_label, banner_color))
        layout.addWidget(self._relay_view)
        self.show_user_record(record)

    def show_user_record(self, record: UserRecord) -> None:
        self._name_label.setText(read_display_name(record.profile_json))
        self._json_view.setPlainText(format_event_json(record.profile_json))
        self._relay_view.setPlainText(RELAY_SEPARATOR.join(record.relay_urls))
