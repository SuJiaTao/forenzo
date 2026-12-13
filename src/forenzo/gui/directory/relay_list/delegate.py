import time
from typing import override

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem

from forenzo.gui.directory.relay_list.constants import RELAY_ICON_SIZE, RELAY_ITEM_PADDING, RELAY_PROCESSING_ROLE, SWEEP_BAND_FRACTION, SWEEP_PERIOD_S
from forenzo.gui.theme.constants import CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, LAYOUT_GAP
from forenzo.gui.theme.current import current_theme

_INSET = CARD_BORDER_WIDTH + RELAY_ITEM_PADDING


class RelayItemDelegate(QStyledItemDelegate):
    @override
    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex) -> QSize:
        text_width = option.fontMetrics.horizontalAdvance(str(index.data(Qt.ItemDataRole.DisplayRole)))
        return QSize(2 * _INSET + RELAY_ICON_SIZE + LAYOUT_GAP + text_width, 2 * _INSET + RELAY_ICON_SIZE)

    @override
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex) -> None:
        rect = option.rect
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(_pick_outline_color(option.state)), CARD_BORDER_WIDTH))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        half = CARD_BORDER_WIDTH / 2
        painter.drawRoundedRect(QRectF(rect).adjusted(half, half, -half, -half), CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        icon_top = rect.top() + (rect.height() - RELAY_ICON_SIZE) // 2
        if isinstance(icon, QImage):
            icon_rect = QRect(rect.left() + _INSET, icon_top, RELAY_ICON_SIZE, RELAY_ICON_SIZE)
            painter.drawImage(icon_rect, icon)
            if index.data(RELAY_PROCESSING_ROLE):
                _paint_relay_sweep(painter, icon_rect)
        text_left = rect.left() + _INSET + RELAY_ICON_SIZE + LAYOUT_GAP
        text_rect = QRect(text_left, rect.top(), rect.right() - _INSET - text_left, rect.height())
        text = option.fontMetrics.elidedText(str(index.data(Qt.ItemDataRole.DisplayRole)), Qt.TextElideMode.ElideRight, text_rect.width())
        painter.setPen(option.palette.text().color())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        painter.restore()


def _pick_outline_color(state: QStyle.StateFlag) -> str:
    theme = current_theme()
    if state & QStyle.StateFlag.State_Selected:
        return theme.outline_hover
    if state & QStyle.StateFlag.State_MouseOver:
        return theme.outline
    return theme.card_border


def _paint_relay_sweep(painter: QPainter, icon_rect: QRect) -> None:
    band = icon_rect.width() * SWEEP_BAND_FRACTION
    offset = (time.monotonic() % SWEEP_PERIOD_S) / SWEEP_PERIOD_S * (icon_rect.width() + band) - band
    start = QPointF(icon_rect.left() + offset, icon_rect.top() + offset)
    sweep = QColor(current_theme().relay_sweep)
    clear = QColor(sweep)
    clear.setAlpha(0)
    gradient = QLinearGradient(start, start + QPointF(band, band))
    gradient.setColorAt(0.0, clear)
    gradient.setColorAt(0.5, sweep)
    gradient.setColorAt(1.0, clear)
    path = QPainterPath()
    path.addRoundedRect(QRectF(icon_rect), CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
    painter.fillPath(path, gradient)
