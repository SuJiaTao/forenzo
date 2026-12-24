from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGridLayout, QLabel, QWidget

from forenzo.gui.theme.constants import CARD_PADDING, FIELD_TABLE_OBJECT_NAME, LAYOUT_GAP, NAME_COLOR_STYLE
from forenzo.gui.theme.current import current_theme
from forenzo.gui.widgets.wrapping_text_view import WrappingTextView


class FieldTable(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName(FIELD_TABLE_OBJECT_NAME)
        self._field_grid = QGridLayout(self)
        self._field_grid.setContentsMargins(CARD_PADDING, CARD_PADDING, CARD_PADDING, CARD_PADDING)
        self._field_grid.setSpacing(LAYOUT_GAP)
        self._field_grid.setColumnStretch(1, 1)

    def show_field_rows(self, rows: tuple[tuple[str, str | QWidget], ...]) -> None:
        while (item := self._field_grid.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()
        for row, (label_text, value_text) in enumerate(rows):
            label = QLabel(label_text)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setStyleSheet(NAME_COLOR_STYLE.format(color=current_theme().outline))
            label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
            if isinstance(value_text, QWidget):
                value = value_text
            else:
                value = WrappingTextView()
                value.setPlainText(value_text)
            self._field_grid.addWidget(label, row, 0)
            self._field_grid.addWidget(value, row, 1)
        self.setVisible(bool(rows))
