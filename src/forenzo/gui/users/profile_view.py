from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QVBoxLayout, QWidget

from forenzo.core.users.model import ProfileSummary
from forenzo.gui.shared.constants import CARD_PADDING, FIELD_TABLE_OBJECT_NAME, LAYOUT_GAP, OUTLINE_COLOR
from forenzo.gui.shared.wrapping_text_view import WrappingTextView
from forenzo.gui.users.constants import NAME_COLOR_STYLE


class FieldTable(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName(FIELD_TABLE_OBJECT_NAME)
        self._field_grid = QGridLayout(self)
        self._field_grid.setContentsMargins(CARD_PADDING, CARD_PADDING, CARD_PADDING, CARD_PADDING)
        self._field_grid.setSpacing(LAYOUT_GAP)
        self._field_grid.setColumnStretch(1, 1)

    def show_field_rows(self, rows: tuple[tuple[str, str], ...]) -> None:
        while (item := self._field_grid.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()
        for row, (label_text, value_text) in enumerate(rows):
            label = QLabel(label_text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setStyleSheet(NAME_COLOR_STYLE.format(color=OUTLINE_COLOR))
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            value = WrappingTextView()
            value.setPlainText(value_text)
            self._field_grid.addWidget(label, row, 0)
            self._field_grid.addWidget(value, row, 1)
        self.setVisible(bool(rows))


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
