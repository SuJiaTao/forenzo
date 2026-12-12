import logging
import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from forenzo.gui.directory.constants import APP_STYLE_SHEET, LOGGER_NAME
from forenzo.gui.directory.host_window import DirectoryHostWindow
from forenzo.gui.directory.shared.constants import BUTTON_COLOR, WINDOW_COLOR
from forenzo.gui.events.constants import EVENT_CARD_STYLE_SHEET


def run_app() -> int:
    logging.getLogger(LOGGER_NAME).setLevel(logging.INFO)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(QPalette(QColor(BUTTON_COLOR), QColor(WINDOW_COLOR)))
    app.setStyleSheet(APP_STYLE_SHEET + EVENT_CARD_STYLE_SHEET)
    window = DirectoryHostWindow()
    window.show()
    return app.exec()
