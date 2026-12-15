import time
from collections import OrderedDict
from collections.abc import Callable, Hashable

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QImage

from forenzo.gui.stores.constants import IMAGE_CACHE_SIZE, IMAGE_RENDER_BUDGET_S
from forenzo.gui.stores.model import StoreChange

type ImageKey = tuple[Hashable, ...]
type ImageRenderer = Callable[[], QImage]


class ImageStore(QObject):
    changed = Signal(object)

    def __init__(self) -> None:
        super().__init__()
        self._pinned: dict[ImageKey, QImage] = {}
        self._evictable: OrderedDict[ImageKey, QImage] = OrderedDict()
        self._pending: dict[ImageKey, tuple[ImageRenderer, bool]] = {}
        self._render_timer = QTimer(self)
        self._render_timer.timeout.connect(self._render_pending_images)

    def find_image(self, key: ImageKey) -> QImage | None:
        if (image := self._pinned.get(key)) is not None:
            return image
        if (image := self._evictable.get(key)) is not None:
            self._evictable.move_to_end(key)
        return image

    def request_image(self, key: ImageKey, render: ImageRenderer, placeholder: QImage | None = None, *, evictable: bool = True) -> QImage:
        if (image := self.find_image(key)) is not None:
            return image
        self._pending.setdefault(key, (render, evictable))
        if not self._render_timer.isActive():
            self._render_timer.start(0)
        return placeholder if placeholder is not None else QImage()

    def store_image(self, key: ImageKey, image: QImage, *, evictable: bool = True) -> None:
        self._pending.pop(key, None)
        self._keep_image(key, image, evictable=evictable)
        self.changed.emit(StoreChange(upserted=frozenset({key})))

    def _render_pending_images(self) -> None:
        deadline = time.perf_counter() + IMAGE_RENDER_BUDGET_S
        done: set[ImageKey] = set()
        while self._pending and time.perf_counter() < deadline:
            key, (render, evictable) = next(iter(self._pending.items()))
            del self._pending[key]
            self._keep_image(key, render(), evictable=evictable)
            done.add(key)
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
