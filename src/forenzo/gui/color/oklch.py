import math
from dataclasses import replace

from forenzo.gui.color.constants import GAMUT_EPSILON, GAMUT_STEPS, LAB_TO_LMS, LINEAR_TO_LMS, LMS_TO_LAB, LMS_TO_LINEAR
from forenzo.gui.color.model import Matrix, Oklch, Rgb
from forenzo.gui.color.srgb import encode_srgb_channel, linearize_srgb_channel


def convert_srgb_to_oklch(rgb: Rgb) -> Oklch:
    linear = (linearize_srgb_channel(rgb[0]), linearize_srgb_channel(rgb[1]), linearize_srgb_channel(rgb[2]))
    lms = _multiply_matrix(LINEAR_TO_LMS, linear)
    lightness, a, b = _multiply_matrix(LMS_TO_LAB, (math.cbrt(lms[0]), math.cbrt(lms[1]), math.cbrt(lms[2])))
    return Oklch(lightness, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360)


def clamp_oklch_to_srgb(color: Oklch) -> Rgb:
    if not _is_in_srgb_gamut(linear := _convert_oklch_to_linear(color)):
        low, high = 0.0, color.chroma
        for _ in range(GAMUT_STEPS):
            middle = (low + high) / 2
            low, high = (middle, high) if _is_in_srgb_gamut(_convert_oklch_to_linear(replace(color, chroma=middle))) else (low, middle)
        linear = _convert_oklch_to_linear(replace(color, chroma=low))
    return (encode_srgb_channel(linear[0]), encode_srgb_channel(linear[1]), encode_srgb_channel(linear[2]))


def _convert_oklch_to_linear(color: Oklch) -> Rgb:
    hue = math.radians(color.hue)
    lms = _multiply_matrix(LAB_TO_LMS, (color.lightness, color.chroma * math.cos(hue), color.chroma * math.sin(hue)))
    return _multiply_matrix(LMS_TO_LINEAR, (lms[0] ** 3, lms[1] ** 3, lms[2] ** 3))


def _is_in_srgb_gamut(linear: Rgb) -> bool:
    return all(-GAMUT_EPSILON <= channel <= 1 + GAMUT_EPSILON for channel in linear)


def _multiply_matrix(matrix: Matrix, vector: Rgb) -> Rgb:
    x, y, z = (sum(weight * value for weight, value in zip(row, vector, strict=True)) for row in matrix)
    return x, y, z
