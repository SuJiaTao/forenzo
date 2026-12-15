from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import QLabel

from forenzo.gui.stores.images import ImageKey, ImageRequest, current_image_store
from forenzo.gui.stores.model import StoreChange
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, IDENTICON_OBJECT_NAME


class IconLabel(QLabel):
    def __init__(self, size: int, build_request: Callable[[int, float, float], ImageRequest]) -> None:
        super().__init__()
        self.setObjectName(IDENTICON_OBJECT_NAME)
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        images = current_image_store()
        self._request = build_request(size - 2 * CARD_BORDER_WIDTH, CARD_BORDER_RADIUS - CARD_BORDER_WIDTH, self.devicePixelRatioF())
        self.setPixmap(QPixmap.fromImage(images.request_image(self._request)))
        self._waiting = images.find_image(self._request.key) is None
        images.changed.connect(self._apply_image_change)

    def show_icon_image(self, image: QImage) -> None:
        self._waiting = False
        self.setPixmap(QPixmap.fromImage(image))

    def _apply_image_change(self, change: StoreChange[ImageKey]) -> None:
        if not self._waiting or self._request.key not in change.upserted:
            return
        if (image := current_image_store().find_image(self._request.key)) is not None:
            self.show_icon_image(image)
