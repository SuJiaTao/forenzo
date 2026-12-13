import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from forenzo.core.logs.configure import configure_logging
from forenzo.core.network.host import shutdown_network_host, start_network_host
from forenzo.gui.host.host_window import DirectoryHostWindow
from forenzo.gui.theme.current import install_theme
from forenzo.gui.theme.style_sheet import build_app_style_sheet
from forenzo.gui.theme.themes import LIGHT_THEME


def run_app() -> int:
    configure_logging()
    start_network_host()
    theme = LIGHT_THEME
    install_theme(theme)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(QPalette(QColor(theme.control), QColor(theme.window)))
    app.setStyleSheet(build_app_style_sheet(theme))
    window = DirectoryHostWindow()
    window.show()
    try:
        return app.exec()
    finally:
        shutdown_network_host()
