from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget

from forenzo.gui.theme.constants import CARD_BORDER_WIDTH, CARD_OBJECT_NAME, CARD_PADDING, LAYOUT_GAP


class Card(QFrame):
    def __init__(
        self, icon: QWidget, title: QWidget, corner: QWidget, body: QWidget, *, banner: QWidget | None = None, footer: QWidget | None = None
    ) -> None:
        super().__init__()
        self.setObjectName(CARD_OBJECT_NAME)
        header = QHBoxLayout()
        header.setSpacing(LAYOUT_GAP)
        header.addWidget(icon)
        header.addWidget(title, 1)
        header.addWidget(corner, 0, Qt.AlignmentFlag.AlignTop)
        inset = CARD_BORDER_WIDTH + CARD_PADDING
        layout = QVBoxLayout(self)
        layout.setContentsMargins(inset, inset, inset, inset)
        layout.setSpacing(LAYOUT_GAP)
        layout.addLayout(header)
        for section in (banner, body, footer):
            if section is not None:
                layout.addWidget(section)
