import logging
from typing import Final

ROOT_LOGGER_NAME: Final = "forenzo"
ROOT_LOGGER_PREFIX: Final = "forenzo."
ASYNCIO_LOGGER_NAME: Final = "asyncio"
DISPLAYED_LOGGER_NAMES: Final = (ROOT_LOGGER_NAME, ASYNCIO_LOGGER_NAME)
ROOT_LOGGER_LEVEL: Final = logging.INFO
LOG_TIME_FORMAT: Final = "%H:%M:%S"
LOG_LINE_FORMAT: Final = "{time} [{level} {module}]: {message}"
LOG_EXCEPTION_SEPARATOR: Final = "\n"
