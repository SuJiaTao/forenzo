import logging
import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from forenzo.gui.host.constants import LOGGER_NAME
from forenzo.gui.host.host_window import DirectoryHostWindow
from forenzo.gui.theme.current import install_theme
from forenzo.gui.theme.style_sheet import build_app_style_sheet
from forenzo.gui.theme.themes import LIGHT_THEME


def run_app() -> int:
    logging.getLogger(LOGGER_NAME).setLevel(logging.INFO)
    theme = LIGHT_THEME
    install_theme(theme)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(QPalette(QColor(theme.control), QColor(theme.window)))
    app.setStyleSheet(build_app_style_sheet(theme))
    window = DirectoryHostWindow()
    window.show()
    return app.exec()
