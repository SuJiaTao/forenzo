from typing import Final

from tools.crawler.gui.shared.constants import (
    BORDER_RADIUS,
    BUTTON_COLOR,
    BUTTON_HOVER_COLOR,
    BUTTON_PADDING,
    BUTTON_PRESSED_COLOR,
    HOVER_OUTLINE_COLOR,
    LIST_ITEM_PADDING,
    OUTLINE_COLOR,
    PROGRESS_COLOR,
    SCROLL_BAR_GAP,
    SCROLL_BAR_WIDTH,
    SCROLL_HANDLE_MIN_LENGTH,
    WINDOW_COLOR,
)

LOGGER_NAME: Final = "tools.crawler"
WINDOW_TITLE: Final = "forenzo relay crawler"
WINDOW_SIZE: Final = (1600, 1000)
START_BUTTON_TEXT: Final = "Start crawl"
START_BUTTON_WIDTH: Final = 150
PROGRESS_FORMAT: Final = "%v/%m"
SUMMARY_FORMAT: Final = "{nodes} nodes · {ok} ok · {partial} partial · {refused} refused · {gave_up} gave up · {dropped} dropped"
FAILED_TEXT: Final = "crawl failed, see log"
MAIN_SPLITTER_SIZES: Final = (550, 1050)
GRAPH_SPLITTER_SIZES: Final = (700, 300)
CLOSE_TIMEOUT_MS: Final = 2000

APP_STYLE_SHEET: Final = f"""
QPushButton, QHeaderView::section {{
    background: {BUTTON_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; padding: {BUTTON_PADDING};
}}
QHeaderView::section {{ border-width: 0 1px 1px 0; border-radius: 0; padding: {LIST_ITEM_PADDING}px; }}
QPushButton:hover {{ background: {BUTTON_HOVER_COLOR}; border-color: {HOVER_OUTLINE_COLOR}; }}
QPushButton:pressed {{ background: {BUTTON_PRESSED_COLOR}; }}
QPushButton:disabled {{ color: {OUTLINE_COLOR}; }}
QProgressBar {{
    background: {BUTTON_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; text-align: center;
}}
QProgressBar::chunk {{ background: {PROGRESS_COLOR}; border-radius: {BORDER_RADIUS - 1}px; }}
QTableWidget {{
    border: 1px solid {OUTLINE_COLOR}; gridline-color: {BUTTON_COLOR};
    selection-background-color: {BUTTON_PRESSED_COLOR}; selection-color: palette(text);
}}
QPlainTextEdit, QGraphicsView {{ background: {WINDOW_COLOR}; border: 1px solid {OUTLINE_COLOR}; border-radius: {BORDER_RADIUS}px; }}
QSplitter::handle {{ background: {WINDOW_COLOR}; }}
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
