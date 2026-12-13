from PySide6.QtGui import QImage

from forenzo.core.directory.model import RelayUrl, RelayVerdict
from forenzo.core.identicon.jitter import jitter_hsv_color
from forenzo.core.identicon.lattice import LATTICE_IDENTICON_STYLE
from forenzo.gui.directory.relay_list.constants import TILE_SQUARE_POINTS
from forenzo.gui.identicon.paint import parse_hsv_color, render_glyph_identicon_image, render_glyph_tile_image
from forenzo.gui.theme.constants import UNUSABLE_HUE_SHIFT, UNUSABLE_SATURATION_SCALE, UNUSABLE_VALUE_SCALE
from forenzo.gui.theme.current import current_theme


def render_relay_icon_image(
    verdict: RelayVerdict, url: RelayUrl, glyph: str | None, size: int, radius: float, pixel_ratio: float, *, processing: bool
) -> QImage:
    theme = current_theme()
    if processing:
        color = parse_hsv_color(theme.relay_processing)
    elif verdict is RelayVerdict.AVAILABLE:
        return render_glyph_identicon_image(LATTICE_IDENTICON_STYLE, url.encode(), glyph, size, radius, pixel_ratio, None)
    elif verdict is RelayVerdict.UNUSABLE:
        base = parse_hsv_color(theme.relay_unusable)
        color = jitter_hsv_color(base, url.encode(), UNUSABLE_HUE_SHIFT, UNUSABLE_SATURATION_SCALE, UNUSABLE_VALUE_SCALE)
    else:
        color = parse_hsv_color(theme.relay_pending)
    return render_glyph_tile_image(color, glyph, size, radius, pixel_ratio, TILE_SQUARE_POINTS)
