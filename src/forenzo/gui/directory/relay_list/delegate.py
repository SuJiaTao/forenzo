from typing import override

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPen
from PySide6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem

from forenzo.gui.directory.relay_list.constants import RELAY_ICON_SIZE, RELAY_ITEM_PADDING
from forenzo.gui.shared.constants import CARD_BORDER_COLOR, CARD_BORDER_RADIUS, CARD_BORDER_WIDTH, HOVER_OUTLINE_COLOR, LAYOUT_GAP, OUTLINE_COLOR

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
        painter.setBrush(QBrush(index.data(Qt.ItemDataRole.BackgroundRole)))
        half = CARD_BORDER_WIDTH / 2
        painter.drawRoundedRect(QRectF(rect).adjusted(half, half, -half, -half), CARD_BORDER_RADIUS, CARD_BORDER_RADIUS)
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        icon_top = rect.top() + (rect.height() - RELAY_ICON_SIZE) // 2
        if isinstance(icon, QImage):
            painter.drawImage(QRect(rect.left() + _INSET, icon_top, RELAY_ICON_SIZE, RELAY_ICON_SIZE), icon)
        text_left = rect.left() + _INSET + RELAY_ICON_SIZE + LAYOUT_GAP
        text_rect = QRect(text_left, rect.top(), rect.right() - _INSET - text_left, rect.height())
        text = option.fontMetrics.elidedText(str(index.data(Qt.ItemDataRole.DisplayRole)), Qt.TextElideMode.ElideRight, text_rect.width())
        painter.setPen(option.palette.text().color())
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, text)
        painter.restore()


def _pick_outline_color(state: QStyle.StateFlag) -> str:
    if state & QStyle.StateFlag.State_Selected:
        return HOVER_OUTLINE_COLOR
    if state & QStyle.StateFlag.State_MouseOver:
        return OUTLINE_COLOR
    return CARD_BORDER_COLOR
