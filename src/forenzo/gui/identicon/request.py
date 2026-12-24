from functools import partial

from forenzo.gui.color.model import HsvColor
from forenzo.gui.identicon.constants import GLYPH_TILE_IMAGE_KIND, IDENTICON_IMAGE_KIND
from forenzo.gui.identicon.paint import render_glyph_identicon_image, render_glyph_tile_image, render_placeholder_image
from forenzo.gui.identicon.style import IdenticonStyle
from forenzo.gui.stores.images import ImageRequest


def build_identicon_request(style: IdenticonStyle, seed: bytes, glyph: str | None, size: int, radius: float, pixel_ratio: float) -> ImageRequest:
    return ImageRequest(
        (IDENTICON_IMAGE_KIND, style, seed, glyph, size, radius, pixel_ratio),
        partial(render_glyph_identicon_image, style, seed, glyph, size, radius, pixel_ratio),
        render_placeholder_image(size, radius, pixel_ratio),
    )


def build_glyph_tile_request(color: HsvColor, glyph: str | None, size: int, radius: float, pixel_ratio: float) -> ImageRequest:
    return ImageRequest(
        (GLYPH_TILE_IMAGE_KIND, color, glyph, size, radius, pixel_ratio),
        partial(render_glyph_tile_image, color, glyph, size, radius, pixel_ratio),
        render_placeholder_image(size, radius, pixel_ratio),
    )
