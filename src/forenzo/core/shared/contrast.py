import colorsys

from forenzo.core.identicon.model import HsvColor
from forenzo.core.shared.constants import CONTRAST_LUMINANCE_THRESHOLD, LUMINANCE_WEIGHTS
from forenzo.core.shared.model import TextTone


def pick_contrast_text_tone(color: HsvColor) -> TextTone:
    channels = colorsys.hsv_to_rgb(color.hue, color.saturation, color.value)
    luminance = sum(weight * _linearize_channel(channel) for weight, channel in zip(LUMINANCE_WEIGHTS, channels, strict=True))
    return TextTone.DARK if luminance > CONTRAST_LUMINANCE_THRESHOLD else TextTone.LIGHT


def _linearize_channel(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4
