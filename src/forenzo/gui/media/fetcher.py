import logging
from concurrent.futures import Future, ThreadPoolExecutor

from PySide6.QtCore import QObject, Signal

from forenzo.gui.media.constants import MEDIA_FETCH_WORKERS, MEDIA_THREAD_PREFIX
from forenzo.gui.media.image import MediaImageResult, fetch_media_image

_log = logging.getLogger(__name__)

type MediaImageResults = tuple[MediaImageResult | None, ...]


class MediaFetcher(QObject):
    fetched = Signal(str, object)

    def __init__(self, parent: QObject) -> None:
        super().__init__(parent)
        self._executor = ThreadPoolExecutor(MEDIA_FETCH_WORKERS, thread_name_prefix=MEDIA_THREAD_PREFIX)

    def request_media_images(self, key: str, urls: tuple[str | None, ...]) -> None:
        future = self._executor.submit(_fetch_media_images, urls)
        future.add_done_callback(lambda done: self._emit_media_images(key, done))

    def shutdown_media_fetcher(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    def _emit_media_images(self, key: str, future: Future[MediaImageResults]) -> None:
        if future.cancelled():
            return
        try:
            self.fetched.emit(key, future.result())
        except RuntimeError:
            _log.debug("media fetch for %s finished after shutdown", key)


def _fetch_media_images(urls: tuple[str | None, ...]) -> MediaImageResults:
    return tuple(fetch_media_image(url) if url else None for url in urls)
