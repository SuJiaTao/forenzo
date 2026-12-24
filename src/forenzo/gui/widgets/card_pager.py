from collections.abc import Callable, Iterable
from functools import partial
from typing import override

from PySide6.QtCore import QCoreApplication, QEvent, Qt, QTimer, Signal
from PySide6.QtGui import QFontDatabase, QResizeEvent
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from forenzo.assets.icons import load_bootstrap_icon
from forenzo.gui.theme.constants import CARD_SPACING, HEADER_HEIGHT, LAYOUT_GAP, PAGE_BAR_OBJECT_NAME, PAGE_BUTTON_OBJECT_NAME
from forenzo.gui.widgets.card import Card
from forenzo.gui.widgets.constants import (
    CARD_BUILD_BATCH,
    CARD_PAGE_SIZE,
    NEXT_PAGE_ICON_NAME,
    PAGE_BAR_MARGIN,
    PAGE_GAP_TEXT,
    PAGE_RADIUS,
    PAGER_LAYOUT_DELAY_MS,
    PREVIOUS_PAGE_ICON_NAME,
)


class CardPager[K](QWidget):
    end_reached = Signal()
    page_changed = Signal(int)

    def __init__(
        self,
        build_card: Callable[[K], Card],
        min_card_width: int,
        *,
        max_columns: int | None = None,
        card_alignment: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignTop,
        extendable: bool = False,
    ) -> None:
        super().__init__()
        self._build_card = build_card
        self._min_card_width = min_card_width
        self._max_columns = max_columns
        self._card_alignment = card_alignment
        self._extendable = extendable
        self._extending = False
        self._keys: list[K] = []
        self._page = 0
        self._cards: dict[K, Card] = {}
        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(PAGER_LAYOUT_DELAY_MS)
        self._layout_timer.timeout.connect(self._lay_out_page_cards)
        self._build_timer = QTimer(self)
        self._build_timer.setSingleShot(True)
        self._build_timer.timeout.connect(self._lay_out_page_cards)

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
        if self._extending and self._page < self._count_pages() - 1:
            self._extending = False
            self._show_page(self._page + 1)
            return
        self._layout_timer.start()

    def find_page_card(self, key: K) -> Card | None:
        return self._cards.get(key)

    def forget_page_cards(self, keys: Iterable[K]) -> None:
        for key in keys:
            if (card := self._cards.pop(key, None)) is not None:
                card.hide()
                card.deleteLater()
        self._layout_timer.start()

    @override
    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._layout_timer.start()
        self._place_page_bar()

    def _show_page(self, page: int) -> None:
        self._page = page
        self.page_changed.emit(page)
        self._scroll.verticalScrollBar().setValue(0)
        self._lay_out_page_cards()

    def _show_next_page(self) -> None:
        if self._page < self._count_pages() - 1:
            self._show_page(self._page + 1)
        else:
            self._extending = True
            self.end_reached.emit()

    def _count_pages(self) -> int:
        return max(1, -(-len(self._keys) // CARD_PAGE_SIZE))

    def _lay_out_page_cards(self) -> None:
        columns = max(1, (self._scroll.viewport().width() + CARD_SPACING) // (self._min_card_width + CARD_SPACING))
        if self._max_columns is not None:
            columns = min(columns, self._max_columns)
        start = self._page * CARD_PAGE_SIZE
        page_keys = self._keys[start : start + CARD_PAGE_SIZE]
        for key in set(self._cards) - set(page_keys):
            card = self._cards.pop(key)
            card.hide()
            card.deleteLater()
        for card in self._cards.values():
            self._grid.removeWidget(card)
        built = 0
        for index, key in enumerate(page_keys):
            if (card := self._cards.get(key)) is None:
                if built == CARD_BUILD_BATCH:
                    self._build_timer.start()
                    continue
                card = self._cards[key] = self._build_card(key)
                built += 1
            self._grid.addWidget(card, index // columns, index % columns, self._card_alignment)
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretch(column, 1 if column < columns else 0)
        # NOTE: settle nested layout requests now, so new cards are never painted half laid out.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.LayoutRequest)
        self._show_page_buttons()

    def _show_page_buttons(self) -> None:
        while (item := self._page_buttons.takeAt(0)) is not None:
            if (widget := item.widget()) is not None:
                widget.hide()
                widget.deleteLater()
        pages = self._count_pages()
        start, end = self._page - PAGE_RADIUS, self._page + PAGE_RADIUS + 1
        previous_button = self._add_page_button(partial(self._show_page, self._page - 1), enabled=self._page > 0)
        previous_button.setIcon(load_bootstrap_icon(PREVIOUS_PAGE_ICON_NAME))
        self._add_page_gap(visible=start > 0)
        for page in range(start, end):
            if 0 <= page < pages:
                self._add_page_button(partial(self._show_page, page), enabled=page != self._page).setText(str(page + 1))
            else:
                self._add_page_gap(visible=False)
        self._add_page_gap(visible=end < pages)
        next_button = self._add_page_button(self._show_next_page, enabled=self._page < pages - 1 or self._extendable)
        next_button.setIcon(load_bootstrap_icon(NEXT_PAGE_ICON_NAME))
        self._page_bar.setVisible(pages > 1 or self._extendable)
        self._place_page_bar()

    def _add_page_button(self, on_click: Callable[[], None], *, enabled: bool) -> QPushButton:
        button = QPushButton()
        button.setObjectName(PAGE_BUTTON_OBJECT_NAME)
        button.setEnabled(enabled)
        button.clicked.connect(lambda: on_click())
        self._add_page_widget(button)
        return button

    def _add_page_gap(self, *, visible: bool) -> None:
        label = QLabel(PAGE_GAP_TEXT if visible else "")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._add_page_widget(label)

    def _add_page_widget(self, widget: QWidget) -> None:
        widget.setFixedSize(HEADER_HEIGHT, HEADER_HEIGHT)
        widget.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self._page_buttons.addWidget(widget)
        widget.show()

    def _place_page_bar(self) -> None:
        self._page_bar.adjustSize()
        self._page_bar.move((self.width() - self._page_bar.width()) // 2, self.height() - self._page_bar.height() - PAGE_BAR_MARGIN)
        self._page_bar.raise_()
