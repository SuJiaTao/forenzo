from forenzo.gui.color.constants import LUMINANCE_WEIGHTS
from forenzo.gui.color.model import Rgb


def measure_relative_luminance(rgb: Rgb) -> float:
    return sum(weight * linearize_srgb_channel(channel) for weight, channel in zip(LUMINANCE_WEIGHTS, rgb, strict=True))


def linearize_srgb_channel(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def encode_srgb_channel(channel: float) -> float:
    channel = min(max(channel, 0.0), 1.0)
    return channel * 12.92 if channel <= 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055
