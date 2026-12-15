from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtGui import QImage

from forenzo.core.relays.model import RelayUrl
from forenzo.core.relays.summary import read_relay_name
from forenzo.gui.identicon.grid import IdenticonGrid
from forenzo.gui.identicon.request import build_identicon_request
from forenzo.gui.identicon.tangle import TANGLE_IDENTICON_STYLE
from forenzo.gui.relays.constants import RELAY_STRIP_ICON_SIZE
from forenzo.gui.relays.relay_list.format import format_relay_label
from forenzo.gui.stores.images import current_image_store
from forenzo.gui.stores.relays import RelayStore
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS


@dataclass(frozen=True, slots=True)
class RelayLabel:
    tooltip: str


type RelayDescriber = Callable[[RelayUrl], RelayLabel]


def describe_relay_url(relays: RelayStore, url: RelayUrl) -> RelayLabel:
    record = relays.find_relay_record(url)
    name = read_relay_name(record) if record is not None else None
    label = format_relay_label(url)
    return RelayLabel(f"{name}\n{label}" if name else label)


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
        request = build_identicon_request(
            TANGLE_IDENTICON_STYLE, self._urls[index].encode(), None, RELAY_STRIP_ICON_SIZE, CARD_BORDER_RADIUS, self.devicePixelRatioF()
        )
        return current_image_store().request_image(request)
