import colorsys
from collections import defaultdict

from forenzo.core.identicon.model import HsvColor
from forenzo.core.media.constants import DOMINANT_HUE_BUCKETS, MIN_CHROMA_SATURATION, MIN_CHROMA_VALUE

type RgbPixel = tuple[float, float, float]


def pick_dominant_color(pixels: list[RgbPixel]) -> HsvColor | None:
    if not pixels:
        return None
    buckets: defaultdict[int, list[RgbPixel]] = defaultdict(list)
    for pixel in pixels:
        hue, saturation, value = colorsys.rgb_to_hsv(*pixel)
        if saturation >= MIN_CHROMA_SATURATION and value >= MIN_CHROMA_VALUE:
            buckets[int(hue * DOMINANT_HUE_BUCKETS) % DOMINANT_HUE_BUCKETS].append(pixel)
    chosen = max(buckets.values(), key=len) if buckets else pixels
    red, green, blue = (sum(pixel[channel] for pixel in chosen) / len(chosen) for channel in range(3))
    return HsvColor(*colorsys.rgb_to_hsv(red, green, blue))
