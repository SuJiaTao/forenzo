from PySide6.QtWidgets import QVBoxLayout, QWidget

from forenzo.core.users.model import ProfileSummary
from forenzo.gui.shared.constants import LAYOUT_GAP
from forenzo.gui.shared.field_table import FieldTable
from forenzo.gui.shared.wrapping_text_view import WrappingTextView


class ProfileFieldsView(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._about_view = WrappingTextView()
        self._field_table = FieldTable()
        self._relay_table = FieldTable()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(LAYOUT_GAP)
        layout.addWidget(self._about_view)
        layout.addWidget(self._field_table)
        layout.addWidget(self._relay_table)

    def show_profile_summary(self, summary: ProfileSummary, relay_rows: tuple[tuple[str, str], ...]) -> None:
        self._about_view.setPlainText(summary.about)
        self._about_view.setVisible(bool(summary.about))
        self._field_table.show_field_rows(summary.fields)
        self._relay_table.show_field_rows(relay_rows)
