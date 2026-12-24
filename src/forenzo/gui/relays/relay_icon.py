from forenzo.core.relays.model import RelayUrl, RelayVerdict
from forenzo.gui.color.hsv import parse_hsv_color
from forenzo.gui.identicon.jitter import jitter_hsv_color
from forenzo.gui.identicon.request import build_glyph_tile_request, build_identicon_request
from forenzo.gui.identicon.tangle import TANGLE_IDENTICON_STYLE
from forenzo.gui.stores.images import ImageRequest
from forenzo.gui.theme.constants import UNUSABLE_HUE_SHIFT, UNUSABLE_SATURATION_SCALE, UNUSABLE_VALUE_SCALE
from forenzo.gui.theme.current import current_theme


def build_relay_icon_request(
    verdict: RelayVerdict, url: RelayUrl, glyph: str | None, size: int, radius: float, pixel_ratio: float, *, processing: bool
) -> ImageRequest:
    theme = current_theme()
    if processing:
        color = parse_hsv_color(theme.relay_processing)
    elif verdict is RelayVerdict.AVAILABLE:
        return build_identicon_request(TANGLE_IDENTICON_STYLE, url.encode(), None, size, radius, pixel_ratio)
    elif verdict is RelayVerdict.UNUSABLE:
        base = parse_hsv_color(theme.relay_unusable)
        color = jitter_hsv_color(base, url.encode(), UNUSABLE_HUE_SHIFT, UNUSABLE_SATURATION_SCALE, UNUSABLE_VALUE_SCALE)
    else:
        color = parse_hsv_color(theme.relay_pending)
    return build_glyph_tile_request(color, glyph, size, radius, pixel_ratio)
