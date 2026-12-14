from collections.abc import Callable
from dataclasses import dataclass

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
        super().__init__(RELAY_STRIP_ICON_SIZE, self._describe_relay_at)
        self._describe_relay = describe_relay
        self._urls: list[RelayUrl] = []

    def show_relay_urls(self, urls: list[RelayUrl]) -> None:
        self._urls = list(urls)
        ratio = self.devicePixelRatioF()
        self.show_grid_images(
            [
                render_glyph_identicon_image(
                    LATTICE_IDENTICON_STYLE, url.encode(), self._describe_relay(url).glyph, RELAY_STRIP_ICON_SIZE, CARD_BORDER_RADIUS, ratio, None
                )
                for url in urls
            ]
        )

    def _describe_relay_at(self, index: int) -> str:
        return self._describe_relay(self._urls[index]).tooltip
