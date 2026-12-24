from forenzo.gui.theme.constants import (
    BORDER_RADIUS,
    BUTTON_PADDING,
    CARD_BORDER_RADIUS,
    CARD_BORDER_WIDTH,
    CARD_OBJECT_NAME,
    COMBO_DROP_DOWN_WIDTH,
    FIELD_TABLE_OBJECT_NAME,
    IDENTICON_OBJECT_NAME,
    LIST_ITEM_PADDING,
    PAGE_BAR_OBJECT_NAME,
    PAGE_BUTTON_OBJECT_NAME,
    SCROLL_BAR_GAP,
    SCROLL_BAR_WIDTH,
    SCROLL_HANDLE_MIN_LENGTH,
    TEXT_VIEW_OBJECT_NAME,
)
from forenzo.gui.theme.model import Theme


def build_app_style_sheet(theme: Theme) -> str:
    return f"""
QPushButton, QComboBox, QHeaderView::section {{
    background: {theme.control}; border: 1px solid {theme.outline}; border-radius: {BORDER_RADIUS}px; padding: {BUTTON_PADDING};
}}
QHeaderView::section {{ border-width: 0 1px 1px 0; border-radius: 0; padding: {LIST_ITEM_PADDING}px; }}
QPushButton:hover, QComboBox:hover {{ background: {theme.control_hover}; border-color: {theme.outline_hover}; }}
QPushButton:pressed {{ background: {theme.control_pressed}; }}
QPushButton:disabled, QComboBox:disabled {{ color: {theme.outline}; }}
QComboBox {{ combobox-popup: 0; }}
QComboBox::drop-down {{ border: none; width: {COMBO_DROP_DOWN_WIDTH}px; }}
QComboBox::down-arrow {{ image: none; }}
QComboBox QAbstractItemView {{
    background: {theme.window}; border: 1px solid {theme.outline}; border-radius: {BORDER_RADIUS}px; outline: none;
    selection-background-color: {theme.control_pressed}; selection-color: palette(text);
}}
QProgressBar {{
    background: {theme.control}; border: 1px solid {theme.outline}; border-radius: {BORDER_RADIUS}px; text-align: center;
}}
QProgressBar::chunk {{ background: {theme.progress}; border-radius: {BORDER_RADIUS - 1}px; }}
QListView {{
    border: 1px solid {theme.outline}; border-radius: {BORDER_RADIUS}px; padding: {LIST_ITEM_PADDING}px; gridline-color: {theme.control};
    selection-background-color: {theme.control_pressed}; selection-color: palette(text);
}}
QPlainTextEdit {{ background: {theme.window}; border: 1px solid {theme.outline}; border-radius: {BORDER_RADIUS}px; }}
QTextEdit#{TEXT_VIEW_OBJECT_NAME} {{ background: transparent; }}
QLabel#{IDENTICON_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {theme.card_border}; border-radius: {CARD_BORDER_RADIUS}px; }}
QFrame#{FIELD_TABLE_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {theme.card_border}; border-radius: {CARD_BORDER_RADIUS}px; }}
QFrame#{CARD_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {theme.card_border}; border-radius: {CARD_BORDER_RADIUS}px; }}
QFrame#{PAGE_BAR_OBJECT_NAME} {{
    background: {theme.window}; border: {CARD_BORDER_WIDTH}px solid {theme.card_border}; border-radius: {CARD_BORDER_RADIUS}px;
}}
QPushButton#{PAGE_BUTTON_OBJECT_NAME} {{ padding: 0; }}
QSplitter::handle {{ background: {theme.window}; }}
QTabWidget::pane {{ border: none; }}
QTabBar::tab {{
    background: {theme.control}; border: 1px solid {theme.outline}; border-bottom: none; padding: {BUTTON_PADDING};
    border-top-left-radius: {BORDER_RADIUS}px; border-top-right-radius: {BORDER_RADIUS}px; margin-right: {SCROLL_BAR_GAP}px;
}}
QTabBar::tab:selected {{ background: {theme.window}; }}
QTabBar::tab:hover {{ background: {theme.control_hover}; border-color: {theme.outline_hover}; }}
QScrollBar {{ background: {theme.window}; border: none; margin: 0; }}
QScrollBar:vertical {{ width: {SCROLL_BAR_WIDTH}px; margin-left: {SCROLL_BAR_GAP}px; }}
QScrollBar:horizontal {{ height: {SCROLL_BAR_WIDTH}px; margin-top: {SCROLL_BAR_GAP}px; }}
QScrollBar::handle {{ background: {theme.control}; border: 1px solid {theme.outline}; border-radius: {BORDER_RADIUS}px; }}
QScrollBar::handle:vertical {{ min-height: {SCROLL_HANDLE_MIN_LENGTH}px; }}
QScrollBar::handle:horizontal {{ min-width: {SCROLL_HANDLE_MIN_LENGTH}px; }}
QScrollBar::handle:hover {{ background: {theme.control_hover}; border-color: {theme.outline_hover}; }}
QScrollBar::handle:pressed {{ background: {theme.control_pressed}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; border: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
"""
