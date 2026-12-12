from typing import Final

COLLECT_BUTTON_TEXT: Final = "Collect"
CLEAR_BUTTON_TEXT: Final = "Clear"
TEXT_VIEW_OBJECT_NAME: Final = "eventText"
IDENTICON_OBJECT_NAME: Final = "eventIdenticon"
IDENTICON_SIZE: Final = 40
TITLE_SEPARATOR: Final = " \u00b7 "
CONTENT_ICON_NAME: Final = "file-earmark-text"
JSON_ICON_NAME: Final = "file-earmark-code"
JSON_TOGGLE_SIZE: Final = 22
SWITCH_ICON_SIZE: Final = 14
CARD_BORDER_WIDTH: Final = 2
CARD_BORDER_RADIUS: Final = 8
CARD_BORDER_COLOR: Final = "#d0d0d0"
CARD_PADDING: Final = 8
CARD_OVERLAY_GAP: Final = 4
CARD_SPACING: Final = 12
JSON_INDENT: Final = 2
RELAY_SEPARATOR: Final = ", "
EVENT_CARD_STYLE_SHEET: Final = (
    f"QTextEdit#{TEXT_VIEW_OBJECT_NAME} {{ background: transparent; }} "
    f"QLabel#{IDENTICON_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {CARD_BORDER_COLOR}; border-radius: {CARD_BORDER_RADIUS}px; }}"
)
