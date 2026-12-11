import asyncio
import logging
import traceback
from collections.abc import AsyncIterator, Callable
from typing import override

from PySide6.QtCore import QThread, Signal

_log = logging.getLogger(__name__)


class BackgroundTask(QThread):
    progressed = Signal(object)
    succeeded = Signal()
    failed = Signal(str)

    def __init__(self, source: Callable[[], AsyncIterator[object]]) -> None:
        super().__init__()
        self._source = source

    def stop(self, timeout_ms: int) -> None:
        self.requestInterruption()
        if not self.wait(timeout_ms):
            self.terminate()
            self.wait()

    @override
    def run(self) -> None:
        try:
            asyncio.run(self._consume())
        except Exception:  # noqa: BLE001
            _log.exception("background task failed")
            self.failed.emit(traceback.format_exc())
        else:
            self.succeeded.emit()

    async def _consume(self) -> None:
        async for item in self._source():
            if self.isInterruptionRequested():
                return
            self.progressed.emit(item)
