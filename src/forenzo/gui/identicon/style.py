from typing import Protocol

from PySide6.QtGui import QPainter

from forenzo.core.shared.model import HsvColor


class IdenticonStyle(Protocol):
    def derive_identicon_base(self, seed: bytes) -> HsvColor: ...

    def paint_identicon(self, painter: QPainter, seed: bytes) -> None: ...
