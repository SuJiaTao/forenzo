import colorsys

from forenzo.core.identicon.constants import CONTRAST_LUMINANCE_THRESHOLD, DARK_TEXT_COLOR, LIGHT_TEXT_COLOR, LUMINANCE_WEIGHTS
from forenzo.core.identicon.model import HsvColor


def pick_contrast_text_color(color: HsvColor) -> str:
    channels = colorsys.hsv_to_rgb(color.hue, color.saturation, color.value)
    luminance = sum(weight * _linearize_channel(channel) for weight, channel in zip(LUMINANCE_WEIGHTS, channels, strict=True))
    return DARK_TEXT_COLOR if luminance > CONTRAST_LUMINANCE_THRESHOLD else LIGHT_TEXT_COLOR


def _linearize_channel(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
