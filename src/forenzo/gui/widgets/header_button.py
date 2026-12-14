from PySide6.QtWidgets import QPushButton

from forenzo.gui.theme.constants import HEADER_HEIGHT, START_BUTTON_WIDTH


class HeaderButton(QPushButton):
    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.setFixedSize(START_BUTTON_WIDTH, HEADER_HEIGHT)
