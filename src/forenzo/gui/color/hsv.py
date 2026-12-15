from PySide6.QtGui import QColor

from forenzo.gui.color.model import HsvColor


def parse_hsv_color(text: str) -> HsvColor:
    color = QColor(text)
    return HsvColor(max(color.hsvHueF(), 0.0), color.hsvSaturationF(), color.valueF())
