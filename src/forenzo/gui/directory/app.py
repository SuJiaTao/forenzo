import logging
import sys

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from forenzo.core.directory.model import CrawlConfig, CrawlFn
from forenzo.gui.directory.constants import APP_STYLE_SHEET, LOGGER_NAME
from forenzo.gui.directory.main_window import MainWindow
from forenzo.gui.directory.shared.constants import BUTTON_COLOR, WINDOW_COLOR


def run_app(crawl_fn: CrawlFn, config: CrawlConfig) -> int:
    logging.getLogger(LOGGER_NAME).setLevel(logging.INFO)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(QPalette(QColor(BUTTON_COLOR), QColor(WINDOW_COLOR)))
    app.setStyleSheet(APP_STYLE_SHEET)
    window = MainWindow(crawl_fn, config)
    window.show()
    return app.exec()
