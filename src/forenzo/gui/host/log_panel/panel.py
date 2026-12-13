import logging
from typing import override

from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QColor, QFontDatabase, QTextCharFormat, QTextCursor, QTextOption
from PySide6.QtWidgets import QPlainTextEdit

from forenzo.core.logs.format import EscapingLogFormatter
from forenzo.gui.host.log_panel.constants import MAX_LINES
from forenzo.gui.theme.current import current_theme


class _LogEmitter(QObject):
    message = Signal(int, str)


class _QtLogHandler(logging.Handler):
    def __init__(self, emitter: _LogEmitter) -> None:
        super().__init__()
        self._emitter = emitter

    @override
    def emit(self, record: logging.LogRecord) -> None:
        self._emitter.message.emit(record.levelno, self.format(record))


class LogPanel(QPlainTextEdit):
    def __init__(self) -> None:
        super().__init__()
        self.setReadOnly(True)
        self.setMaximumBlockCount(MAX_LINES)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        theme = current_theme()
        self._error_format = QTextCharFormat()
        self._error_format.setForeground(QColor(theme.log_error))
        self._warning_format = QTextCharFormat()
        self._warning_format.setForeground(QColor(theme.log_warning))
        emitter = _LogEmitter(self)
        emitter.message.connect(self._append_log_line)
        self._handler = _QtLogHandler(emitter)
        self._handler.setFormatter(EscapingLogFormatter())

    def attach(self, logger: logging.Logger) -> None:
        logger.addHandler(self._handler)

    def detach(self, logger: logging.Logger) -> None:
        logger.removeHandler(self._handler)

    def _append_log_line(self, level: int, text: str) -> None:
        scroll_bar = self.verticalScrollBar()
        at_bottom = scroll_bar.value() == scroll_bar.maximum()
        cursor = QTextCursor(self.document())
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if not self.document().isEmpty():
            cursor.insertBlock()
        cursor.insertText(text, self._pick_level_format(level))
        if at_bottom:
            scroll_bar.setValue(scroll_bar.maximum())

    def _pick_level_format(self, level: int) -> QTextCharFormat:
        if level >= logging.ERROR:
            return self._error_format
        if level >= logging.WARNING:
            return self._warning_format
        return QTextCharFormat()
