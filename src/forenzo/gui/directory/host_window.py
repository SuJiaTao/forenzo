from typing import override

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QMainWindow

from forenzo.gui.directory.constants import WINDOW_SIZE, WINDOW_TITLE
from forenzo.gui.directory.panel import DirectoryPanel


class DirectoryHostWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(WINDOW_TITLE)
        self.resize(*WINDOW_SIZE)
        self._panel = DirectoryPanel()
        self.setCentralWidget(self._panel)

    @override
    def closeEvent(self, event: QCloseEvent) -> None:
        self._panel.shutdown_directory_panel()
        super().closeEvent(event)
