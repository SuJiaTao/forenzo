import time
from collections import OrderedDict
from collections.abc import Callable, Hashable
from dataclasses import dataclass

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QImage

from forenzo.gui.stores.constants import IMAGE_CACHE_SIZE, IMAGE_RENDER_BUDGET_S
from forenzo.gui.stores.model import StoreChange

type ImageKey = tuple[Hashable, ...]
type ImageRenderer = Callable[[], QImage]


@dataclass(frozen=True, slots=True)
class ImageRequest:
    key: ImageKey
    render: ImageRenderer
    placeholder: QImage | None = None
    evictable: bool = True


class ImageStore(QObject):
    changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._pinned: dict[ImageKey, QImage] = {}
        self._evictable: OrderedDict[ImageKey, QImage] = OrderedDict()
        self._pending: dict[ImageKey, ImageRequest] = {}
        self._render_timer = QTimer(self)
        self._render_timer.timeout.connect(self._render_pending_images)

    def find_image(self, key: ImageKey) -> QImage | None:
        if (image := self._pinned.get(key)) is not None:
            return image
        if (image := self._evictable.get(key)) is not None:
            self._evictable.move_to_end(key)
        return image

    def request_image(self, request: ImageRequest) -> QImage:
        if (image := self.find_image(request.key)) is not None:
            return image
        self._pending.setdefault(request.key, request)
        if not self._render_timer.isActive():
            self._render_timer.start(0)
        return request.placeholder if request.placeholder is not None else QImage()

    def store_image(self, key: ImageKey, image: QImage, *, evictable: bool = True) -> None:
        self._pending.pop(key, None)
        self._keep_image(key, image, evictable=evictable)
        self.changed.emit(StoreChange(upserted=frozenset({key})))

    def _render_pending_images(self) -> None:
        deadline = time.perf_counter() + IMAGE_RENDER_BUDGET_S
        done: set[ImageKey] = set()
        while self._pending and time.perf_counter() < deadline:
            request = self._pending.pop(next(iter(self._pending)))
            self._keep_image(request.key, request.render(), evictable=request.evictable)
            done.add(request.key)
        if not self._pending:
            self._render_timer.stop()
        if done:
            self.changed.emit(StoreChange(upserted=frozenset(done)))

    def _keep_image(self, key: ImageKey, image: QImage, *, evictable: bool) -> None:
        if not evictable:
            self._evictable.pop(key, None)
            self._pinned[key] = image
            return
        self._pinned.pop(key, None)
        self._evictable[key] = image
        self._evictable.move_to_end(key)
        while len(self._evictable) > IMAGE_CACHE_SIZE:
            self._evictable.popitem(last=False)


_image_store: ImageStore | None = None


def install_image_store(store: ImageStore) -> None:
    global _image_store
    if _image_store is not None:
        raise RuntimeError("image store already installed")
    _image_store = store


def current_image_store() -> ImageStore:
    if _image_store is None:
        raise RuntimeError("image store not installed")
    return _image_store
