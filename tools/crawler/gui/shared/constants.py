from typing import Final

from tools.crawler.shared.model import FetchStatus, ListKind

WINDOW_COLOR: Final = "#fbfbfb"
BUTTON_COLOR: Final = "#e8e8e8"
BUTTON_HOVER_COLOR: Final = "#dcdcdc"
BUTTON_PRESSED_COLOR: Final = "#cfcfcf"
OUTLINE_COLOR: Final = "#8c8c8c"
HOVER_OUTLINE_COLOR: Final = "black"
PROGRESS_COLOR: Final = "#a9cbf2"
INFO_COLOR: Final = "#3b7dd8"

STATUS_FILL_COLORS: Final[dict[FetchStatus | None, str]] = {
    None: "#a9cbf2",
    FetchStatus.OK: "#b4e3bd",
    FetchStatus.PARTIAL: "#f5dfa3",
    FetchStatus.REFUSED: "#f4b4b4",
    FetchStatus.GAVE_UP: "#d5d8dc",
}
STATUS_TEXT: Final[dict[FetchStatus | None, str]] = {
    None: "pending",
    FetchStatus.OK: "ok",
    FetchStatus.PARTIAL: "partial",
    FetchStatus.REFUSED: "refused",
    FetchStatus.GAVE_UP: "gave up",
}
VIA_TEXT: Final[dict[ListKind | None, str]] = {
    None: "seed",
    ListKind.RELAY_LIST: "10002",
    ListKind.DM_RELAY_LIST: "10050",
}

BORDER_RADIUS: Final = 4
LAYOUT_GAP: Final = 4
BUTTON_PADDING: Final = "4px 12px"
HEADER_HEIGHT: Final = 28
LIST_ITEM_PADDING: Final = 2
SCROLL_BAR_WIDTH: Final = 12
SCROLL_BAR_GAP: Final = 2
SCROLL_HANDLE_MIN_LENGTH: Final = 24
