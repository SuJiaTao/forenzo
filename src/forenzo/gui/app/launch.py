import cProfile
import logging
import sys
from pathlib import Path

from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from forenzo.core.logs.configure import configure_logging
from forenzo.core.network.host import shutdown_network_host, start_network_host
from forenzo.gui.app.main_window import MainWindow
from forenzo.gui.stores.images import ImageStore, install_image_store
from forenzo.gui.theme.current import install_theme
from forenzo.gui.theme.style_sheet import build_app_style_sheet
from forenzo.gui.theme.themes import LIGHT_THEME

_log = logging.getLogger(__name__)


def run_app(profile_path: Path | None = None) -> int:
    configure_logging()
    start_network_host()
    theme = LIGHT_THEME
    install_theme(theme)
    app = QApplication(sys.argv)
    install_image_store(ImageStore())
    app.setStyle("Fusion")
    app.setPalette(QPalette(QColor(theme.control), QColor(theme.window)))
    app.setStyleSheet(build_app_style_sheet(theme))
    window = MainWindow()
    window.show()
    try:
        return _run_event_loop(app, profile_path)
    finally:
        shutdown_network_host()


def _run_event_loop(app: QApplication, profile_path: Path | None) -> int:
    if profile_path is None:
        return app.exec()
    profiler = cProfile.Profile()
    try:
        return profiler.runcall(app.exec)
    finally:
        profiler.dump_stats(profile_path)
        _log.info("gui thread profile written to %s", profile_path)
