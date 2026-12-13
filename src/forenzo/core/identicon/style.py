from typing import Protocol

from forenzo.core.identicon.model import IdenticonDrawing


class IdenticonStyle(Protocol):
    def derive_identicon_drawing(self, seed: bytes) -> IdenticonDrawing: ...
