import logging
import sys
import threading
from types import TracebackType

from forenzo.core.logs.constants import ROOT_LOGGER_LEVEL, ROOT_LOGGER_NAME

_log = logging.getLogger(__name__)


def configure_logging() -> logging.Logger:
    logger = logging.getLogger(ROOT_LOGGER_NAME)
    logger.setLevel(ROOT_LOGGER_LEVEL)
    sys.unraisablehook = _log_unraisable_exception
    sys.excepthook = _log_uncaught_exception
    threading.excepthook = _log_thread_exception
    return logger


def _log_unraisable_exception(unraisable: "sys.UnraisableHookArgs") -> None:
    _log.error(
        "%s: %r",
        unraisable.err_msg or "exception ignored",
        unraisable.object,
        exc_info=unraisable.exc_value,
    )


def _log_uncaught_exception(exc_type: type[BaseException], exc_value: BaseException, exc_traceback: TracebackType | None) -> None:
    _log.error("uncaught exception", exc_info=(exc_type, exc_value, exc_traceback))


def _log_thread_exception(args: threading.ExceptHookArgs) -> None:
    thread_name = args.thread.name if args.thread is not None else "unknown"
    _log.error("uncaught exception in thread %s", thread_name, exc_info=args.exc_value)
