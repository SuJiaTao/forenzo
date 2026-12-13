from typing import Final

from forenzo.gui.shared.constants import (
    BORDER_RADIUS,
    BUTTON_COLOR,
    BUTTON_HOVER_COLOR,
    BUTTON_PADDING,
    BUTTON_PRESSED_COLOR,
    CARD_BORDER_COLOR,
    CARD_BORDER_RADIUS,
    CARD_BORDER_WIDTH,
    COMBO_DROP_DOWN_WIDTH,
    FIELD_TABLE_OBJECT_NAME,
    HOVER_OUTLINE_COLOR,
    IDENTICON_OBJECT_NAME,
    LIST_ITEM_PADDING,
    OUTLINE_COLOR,
    PROGRESS_COLOR,
    SCROLL_BAR_GAP,
    SCROLL_BAR_WIDTH,
    SCROLL_HANDLE_MIN_LENGTH,
    TEXT_VIEW_OBJECT_NAME,
    WINDOW_COLOR,
)

LOGGER_NAME: Final = "forenzo"
WINDOW_TITLE: Final = "forenzo relay directory"
WINDOW_SCREEN_FRACTION: Final = 0.6
RELAYS_TAB_TITLE: Final = "Relays"
EVENTS_TAB_TITLE: Final = "Events"
USERS_TAB_TITLE: Final = "Users"
MAIN_SPLITTER_SIZES: Final = (700, 300)
LOG_MAX_HEIGHT_FRACTION: Final = 1 / 3

APP_STYLE_SHEET: Final = f"""
QPushButton, QComboBox, QHeaderView::section {{
    background: {BUTTON_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; padding: {BUTTON_PADDING};
}}
QHeaderView::section {{ border-width: 0 1px 1px 0; border-radius: 0; padding: {LIST_ITEM_PADDING}px; }}
QPushButton:hover, QComboBox:hover {{ background: {BUTTON_HOVER_COLOR}; border-color: {HOVER_OUTLINE_COLOR}; }}
QPushButton:pressed {{ background: {BUTTON_PRESSED_COLOR}; }}
QPushButton:disabled, QComboBox:disabled {{ color: {OUTLINE_COLOR}; }}
QComboBox {{ combobox-popup: 0; }}
QComboBox::drop-down {{ border: none; width: {COMBO_DROP_DOWN_WIDTH}px; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{
    background: {WINDOW_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; outline: none;
    selection-background-color: {BUTTON_PRESSED_COLOR}; selection-color: palette(text);
}}
QProgressBar {{
    background: {BUTTON_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; text-align: center;
}}
QProgressBar::chunk {{ background: {PROGRESS_COLOR}; border-radius: {BORDER_RADIUS - 1}px; }}
QListView {{
    border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; padding: {LIST_ITEM_PADDING}px; gridline-color: {BUTTON_COLOR};
    selection-background-color: {BUTTON_PRESSED_COLOR}; selection-color: palette(text);
}}
QPlainTextEdit {{ background: {WINDOW_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; }}
QTextEdit#{TEXT_VIEW_OBJECT_NAME} {{ background: transparent; }}
QLabel#{IDENTICON_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {CARD_BORDER_COLOR}; border-radius: {CARD_BORDER_RADIUS}px; }}
QFrame#{FIELD_TABLE_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {CARD_BORDER_COLOR}; border-radius: {CARD_BORDER_RADIUS}px; }}
QSplitter::handle {{ background: {WINDOW_COLOR}; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{
    background: {BUTTON_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-bottom: none; padding: {BUTTON_PADDING};
    border-top-left-radius: {BORDER_RADIUS}px; border-top-right-radius: {BORDER_RADIUS}px; margin-right: {SCROLL_BAR_GAP}px;
}}
QTabBar::tab:selected {{ background: {WINDOW_COLOR}; }}
QTabBar::tab:hover {{ background: {BUTTON_HOVER_COLOR}; border-color: {HOVER_OUTLINE_COLOR}; }}
QScrollBar {{ background: {WINDOW_COLOR}; border: none; margin: 0; }}
QScrollBar:vertical {{ width: {SCROLL_BAR_WIDTH}px; margin-left: {SCROLL_BAR_GAP}px; }}
QScrollBar:horizontal {{ height: {SCROLL_BAR_WIDTH}px; margin-top: {SCROLL_BAR_GAP}px; }}
QScrollBar::handle {{ background: {BUTTON_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; }}
QScrollBar::handle:vertical {{ min-height: {SCROLL_HANDLE_MIN_LENGTH}px; }}
QScrollBar::handle:horizontal {{ min-width: {SCROLL_HANDLE_MIN_LENGTH}px; }}
QScrollBar::handle:hover {{ background: {BUTTON_HOVER_COLOR}; border-color: {HOVER_OUTLINE_COLOR}; }}
QScrollBar::handle:pressed {{ background: {BUTTON_PRESSED_COLOR}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; border: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
"""
