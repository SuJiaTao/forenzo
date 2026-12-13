import logging
from typing import override

from forenzo.core.logs.constants import LOG_EXCEPTION_SEPARATOR, LOG_LINE_FORMAT, LOG_TIME_FORMAT, ROOT_LOGGER_PREFIX
from forenzo.core.shared.constants import KEPT_CONTROLS
from forenzo.core.shared.text import escape_control_text


class EscapingLogFormatter(logging.Formatter):
    def __init__(self) -> None:
        super().__init__(datefmt=LOG_TIME_FORMAT)

    @override
    def format(self, record: logging.LogRecord) -> str:
        line = LOG_LINE_FORMAT.format(
            time=self.formatTime(record, self.datefmt),
            level=record.levelname,
            module=record.name.removeprefix(ROOT_LOGGER_PREFIX),
            message=escape_control_text(record.getMessage()),
        )
        if record.exc_info:
            line += LOG_EXCEPTION_SEPARATOR + escape_control_text(self.formatException(record.exc_info), KEPT_CONTROLS)
        return line
