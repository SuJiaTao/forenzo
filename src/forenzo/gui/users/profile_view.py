from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.core.relays.model import RelayUrl
from forenzo.core.users.model import ProfileSummary
from forenzo.gui.relays.relay_strip import RelayDescriber, RelayStrip
from forenzo.gui.theme.constants import LAYOUT_GAP
from forenzo.gui.widgets.field_table import FieldTable
from forenzo.gui.widgets.wrapping_text_view import WrappingTextView


class ProfileFieldsView(QWidget):
    def __init__(self, describe_relay: RelayDescriber) -> None:
        super().__init__()
        self._describe_relay = describe_relay
        self._about_view = WrappingTextView()
        self._field_table = FieldTable()
        self._relay_table = FieldTable()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(self._about_view)
        layout.addWidget(self._field_table)
        layout.addWidget(self._relay_table)

    def show_profile_summary(self, summary: ProfileSummary, relay_rows: tuple[tuple[str, list[RelayUrl]], ...]) -> None:
        self._about_view.setPlainText(summary.about)
        self._about_view.setVisible(bool(summary.about))
        self._field_table.show_field_rows(summary.fields)
        strips = [RelayStrip(self._describe_relay) for _ in relay_rows]
        self._relay_table.show_field_rows(tuple((label, strip) for (label, _), strip in zip(relay_rows, strips, strict=True)))
        for (_, urls), strip in zip(relay_rows, strips, strict=True):
            strip.show_relay_urls(urls)
