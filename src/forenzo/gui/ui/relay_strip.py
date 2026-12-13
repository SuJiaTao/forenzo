from collections.abc import Callable

from forenzo.core.directory.model import RelayUrl
from forenzo.core.identicon.lattice import LATTICE_IDENTICON_STYLE
from forenzo.gui.identicon.paint import render_identicon_image
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS
from forenzo.gui.ui.constants import RELAY_STRIP_ICON_SIZE
from forenzo.gui.ui.identicon_grid import IdenticonGrid

type RelayDescriber = Callable[[RelayUrl], str]


class RelayStrip(IdenticonGrid):
    def __init__(self, describe_relay: RelayDescriber) -> None:
        super().__init__(RELAY_STRIP_ICON_SIZE, self._describe_relay_at)
        self._describe_relay = describe_relay
        self._urls: list[RelayUrl] = []

    def show_relay_urls(self, urls: list[RelayUrl]) -> None:
        self._urls = list(urls)
        ratio = self.devicePixelRatioF()
        self.show_grid_images(
            [render_identicon_image(LATTICE_IDENTICON_STYLE, url.encode(), RELAY_STRIP_ICON_SIZE, CARD_BORDER_RADIUS, ratio) for url in urls]
        )

    def _describe_relay_at(self, index: int) -> str:
        return self._describe_relay(self._urls[index])
