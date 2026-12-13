from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from forenzo.core.identicon.contrast import pick_contrast_text_color
from forenzo.core.identicon.model import HsvColor
from forenzo.gui.shared.constants import LAYOUT_GAP, NAME_COLOR_STYLE


class TitleBlock(QWidget):
    def __init__(self, *, bold_name: bool = False) -> None:
        super().__init__()
        self._name_label = QLabel()
        self._meta_label = QLabel()
        if bold_name:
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

    def show_title_color(self, color: HsvColor) -> None:
        style = NAME_COLOR_STYLE.format(color=pick_contrast_text_color(color))
        for label in (self._name_label, self._meta_label):
            label.setStyleSheet(style)
