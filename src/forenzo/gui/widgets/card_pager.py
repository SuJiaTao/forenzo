from collections.abc import Callable, Iterable
from typing import override

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from forenzo.gui.theme.constants import CARD_SPACING, HEADER_HEIGHT, LAYOUT_GAP, PAGE_BAR_OBJECT_NAME
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.constants import (
    CARD_PAGE_SIZE,
    NEXT_PAGE_TEXT,
    PAGE_BAR_MARGIN,
    PAGE_GAP_TEXT,
    PAGE_RADIUS,
    PAGER_LAYOUT_DELAY_MS,
    PREVIOUS_PAGE_TEXT,
)


class CardPager[K](QWidget):
    end_reached = Signal()

    def __init__(self, build_card: Callable[[K], Card], min_card_width: int, *, extendable: bool = False) -> None:
        super().__init__()
        self._build_card = build_card
        self._min_card_width = min_card_width
        self._extendable = extendable
        self._keys: list[K] = []
        self._page = 0
        self._cards: dict[K, Card] = {}
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(PAGER_LAYOUT_DELAY_MS)
        self._layout_timer.timeout.connect(self._lay_out_page_cards)

        cards = QWidget()
        cards_layout = QVBoxLayout(cards)
        cards_layout.setContentsMargins(0, 0, 0, HEADER_HEIGHT + 2 * PAGE_BAR_MARGIN)
        self._grid = QGridLayout()
        self._grid.setSpacing(CARD_SPACING)
        cards_layout.addLayout(self._grid)
        cards_layout.addStretch(1)
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidget(cards)
        self._page_bar = QFrame(self)
        self._page_bar.setObjectName(PAGE_BAR_OBJECT_NAME)
        self._page_buttons = QHBoxLayout(self._page_bar)
        self._page_buttons.setContentsMargins(LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP, LAYOUT_GAP)
        self._page_buttons.setSpacing(LAYOUT_GAP)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._scroll)

    def show_page_keys(self, keys: list[K], *, reset: bool = False) -> None:
        self._keys = keys
        self._page = 0 if reset else min(self._page, self._count_pages() - 1)
        self._layout_timer.start()

    def find_page_card(self, key: K) -> Card | None:
        return self._cards.get(key)

    def forget_page_cards(self, keys: Iterable[K]) -> None:
        for key in keys:
            if (card := self._cards.pop(key, None)) is not None:
                card.deleteLater()
        self._layout_timer.start()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._layout_timer.start()
        self._place_page_bar()

    def _show_page(self, page: int) -> None:
        self._page = page
        self._scroll.verticalScrollBar().setValue(0)
        self._lay_out_page_cards()

    def _show_next_page(self) -> None:
        if self._page < self._count_pages() - 1:
            self._show_page(self._page + 1)
        else:
            self.end_reached.emit()

    def _count_pages(self) -> int:
        return max(1, -(-len(self._keys) // CARD_PAGE_SIZE))

    def _lay_out_page_cards(self) -> None:
        columns = max(1, (self._scroll.viewport().width() + CARD_SPACING) // (self._min_card_width + CARD_SPACING))
        start = self._page * CARD_PAGE_SIZE
        page_keys = self._keys[start : start + CARD_PAGE_SIZE]
        for key in set(self._cards) - set(page_keys):
            self._cards.pop(key).deleteLater()
        for card in self._cards.values():
            self._grid.removeWidget(card)
        for index, key in enumerate(page_keys):
            if (card := self._cards.get(key)) is None:
                card = self._cards[key] = self._build_card(key)
            self._grid.addWidget(card, index // columns, index % columns, Qt.AlignmentFlag.AlignTop)
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 1 if column < columns else 0)
        self._show_page_buttons()

    def _show_page_buttons(self) -> None:
        while (item := self._page_buttons.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.deleteLater()
        pages = self._count_pages()
        start, end = max(0, self._page - PAGE_RADIUS), min(pages, self._page + PAGE_RADIUS + 1)
        self._add_page_button(PREVIOUS_PAGE_TEXT, lambda: self._show_page(self._page - 1), enabled=self._page > 0)
        if start > 0:
            self._add_page_widget(QLabel(PAGE_GAP_TEXT))
        for page in range(start, end):
            self._add_page_button(str(page + 1), lambda page=page: self._show_page(page), enabled=page != self._page)
        if end < pages:
            self._add_page_widget(QLabel(PAGE_GAP_TEXT))
        self._add_page_button(NEXT_PAGE_TEXT, self._show_next_page, enabled=self._page < pages - 1 or self._extendable)
        self._page_bar.setVisible(pages > 1 or self._extendable)
        self._place_page_bar()

    def _add_page_button(self, text: str, on_click: Callable[[], None], *, enabled: bool) -> None:
        button = QPushButton(text)
        button.setFixedHeight(HEADER_HEIGHT)
        button.setEnabled(enabled)
        button.clicked.connect(on_click)
        self._add_page_widget(button)

    def _add_page_widget(self, widget: QWidget) -> None:
        self._page_buttons.addWidget(widget)
        widget.show()

    def _place_page_bar(self) -> None:
        self._page_bar.adjustSize()
        self._page_bar.move((self.width() - self._page_bar.width()) // 2, self.height() - self._page_bar.height() - PAGE_BAR_MARGIN)
        self._page_bar.raise_()
