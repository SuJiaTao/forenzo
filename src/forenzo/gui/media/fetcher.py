import asyncio
import logging
from concurrent.futures import Future
from functools import partial

from PySide6.QtCore import QObject, Signal

from forenzo.core.network.host import run_blocking_network_call, submit_network_work
from forenzo.gui.media.constants import MEDIA_FETCH_LIMIT
from forenzo.gui.media.image import MediaImageResult, fetch_media_image

_log = logging.getLogger(__name__)

type MediaImageResults = tuple[MediaImageResult | None, ...]


class MediaFetcher(QObject):
    fetched = Signal(str, object)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._gate = asyncio.Semaphore(MEDIA_FETCH_LIMIT)

    def request_media_images(self, key: str, urls: tuple[str | None, ...]) -> None:
        future = submit_network_work(partial(run_blocking_network_call, partial(_fetch_media_images, urls), self._gate))
        future.add_done_callback(lambda done: self._emit_media_images(key, done))

    def _emit_media_images(self, key: str, future: Future[MediaImageResults | None]) -> None:
        if future.cancelled() or (results := future.result()) is None:
            return
        try:
            self.fetched.emit(key, results)
        except RuntimeError:
            _log.debug("media fetch for %s finished after shutdown", key)


def _fetch_media_images(urls: tuple[str | None, ...]) -> MediaImageResults:
    return tuple(fetch_media_image(url) if url else None for url in urls)
