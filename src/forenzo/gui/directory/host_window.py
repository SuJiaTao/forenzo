from typing import override

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMainWindow

from forenzo.gui.directory.constants import WINDOW_SCREEN_FRACTION, WINDOW_TITLE
from forenzo.gui.directory.panel import DirectoryPanel


class DirectoryHostWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        available = self.screen().availableGeometry()
        self.resize(int(available.width() * WINDOW_SCREEN_FRACTION), int(available.height() * WINDOW_SCREEN_FRACTION))
        self.move(available.center() - self.rect().center())
        self._panel = DirectoryPanel()
        self.setCentralWidget(self._panel)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        self._panel.shutdown_directory_panel()
        super().closeEvent(event)
