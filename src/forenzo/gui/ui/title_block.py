from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.gui.theme.constants import LAYOUT_GAP


class TitleBlock(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._name_label = QLabel()
        self._meta_label = QLabel()
        font = self._name_label.font()
        font.setBold(True)
        self._name_label.setFont(font)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, LAYOUT_GAP)
        layout.setSpacing(0)
        layout.addStretch(1)
        for label in (self._name_label, self._meta_label):
            label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(label)

    def show_title_text(self, name: str, meta: str) -> None:
        self._name_label.setText(name)
        self._meta_label.setText(meta)

    def measure_title_height(self) -> int:
        return self._name_label.fontMetrics().height() + self._meta_label.fontMetrics().height() + LAYOUT_GAP
