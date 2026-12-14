from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtGui import QImage

from forenzo.core.identicon.lattice import LATTICE_IDENTICON_STYLE
from forenzo.core.relays.model import RelayUrl
from forenzo.gui.identicon.grid import IdenticonGrid
from forenzo.gui.identicon.paint import render_glyph_identicon_image
from forenzo.gui.relays.constants import RELAY_STRIP_ICON_SIZE
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS


@dataclass(frozen=True, slots=True)
class RelayLabel:
    tooltip: str
    glyph: str | None


type RelayDescriber = Callable[[RelayUrl], RelayLabel]


class RelayStrip(IdenticonGrid):
    def __init__(self, describe_relay: RelayDescriber) -> None:
        super().__init__(RELAY_STRIP_ICON_SIZE, self._describe_relay_at, self._render_relay_icon_at)
        self._describe_relay = describe_relay
        self._urls: list[RelayUrl] = []

    def show_relay_urls(self, urls: list[RelayUrl]) -> None:
        self._urls = list(urls)
        self.show_grid_cells(len(self._urls))

    def _describe_relay_at(self, index: int) -> str:
        return self._describe_relay(self._urls[index]).tooltip

    def _render_relay_icon_at(self, index: int) -> QImage:
        url = self._urls[index]
        glyph = self._describe_relay(url).glyph
        return render_glyph_identicon_image(
            LATTICE_IDENTICON_STYLE, url.encode(), glyph, RELAY_STRIP_ICON_SIZE, CARD_BORDER_RADIUS, self.devicePixelRatioF(), None
        )
