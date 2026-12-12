from typing import Final

COLLECT_BUTTON_TEXT: Final = "Collect"
CLEAR_BUTTON_TEXT: Final = "Clear"
CARD_OBJECT_NAME: Final = "eventCard"
CARD_HEADER_LENGTH: Final = 8
CARD_BORDER_WIDTH: Final = 2
CARD_BORDER_RADIUS: Final = 8
CARD_BORDER_COLOR: Final = "#d0d0d0"
CARD_PADDING: Final = 8
CARD_SPACING: Final = 12
JSON_INDENT: Final = 2
RELAY_SEPARATOR: Final = ", "
EVENT_CARD_STYLE_SHEET: Final = (
    f"QFrame#{CARD_OBJECT_NAME} {{ border: {CARD_BORDER_WIDTH}px solid {CARD_BORDER_COLOR}; border-radius: {CARD_BORDER_RADIUS}px; }}"
)
