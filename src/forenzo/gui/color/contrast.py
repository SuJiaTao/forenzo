import colorsys

from forenzo.gui.color.constants import CONTRAST_LUMINANCE_THRESHOLD
from forenzo.gui.color.model import HsvColor, TextTone
from forenzo.gui.color.srgb import measure_relative_luminance


def pick_contrast_text_tone(color: HsvColor) -> TextTone:
    luminance = measure_relative_luminance(colorsys.hsv_to_rgb(color.hue, color.saturation, color.value))
    return TextTone.DARK if luminance > CONTRAST_LUMINANCE_THRESHOLD else TextTone.LIGHT
