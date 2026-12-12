import logging
from typing import override

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QFontDatabase, QTextOption
from PySide6.QtWidgets import QPlainTextEdit

from forenzo.gui.directory.log_panel.constants import DATE_FORMAT, LOG_FORMAT, MAX_LINES


class _LogEmitter(QObject):
    message = Signal(str)


class _QtLogHandler(logging.Handler):
    def __init__(self, emitter: _LogEmitter) -> None:
        super().__init__()
        self._emitter = emitter

    @override
    def emit(self, record: logging.LogRecord) -> None:
        self._emitter.message.emit(self.format(record))


class LogPanel(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setMaximumBlockCount(MAX_LINES)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        emitter = _LogEmitter(self)
        emitter.message.connect(self.appendPlainText)
        self._handler = _QtLogHandler(emitter)
        self._handler.setFormatter(logging.Formatter(LOG_FORMAT, DATE_FORMAT))

    def attach(self, logger: logging.Logger) -> None:
        logger.addHandler(self._handler)

    def detach(self, logger: logging.Logger) -> None:
        logger.removeHandler(self._handler)
