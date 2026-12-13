import hashlib

from forenzo.core.identicon.model import HsvColor


def jitter_hsv_color(
    base: HsvColor, seed: bytes, hue_shift: tuple[float, float], saturation_scale: tuple[float, float], value_scale: tuple[float, float]
) -> HsvColor:
    hue_byte, saturation_byte, value_byte = hashlib.sha256(seed).digest()[:3]
    return HsvColor(
        (base.hue + _lerp_jitter_byte(hue_byte, hue_shift)) % 1.0,
        base.saturation * _lerp_jitter_byte(saturation_byte, saturation_scale),
        min(1.0, base.value * _lerp_jitter_byte(value_byte, value_scale)),
    )


def _lerp_jitter_byte(byte: int, bounds: tuple[float, float]) -> float:
    low, high = bounds
    return low + (high - low) * byte / 255
