from typing import Final

from PySide6.QtCore import Qt

SCHEME_SEPARATOR: Final = "://"
RELAY_FILTER_ROLE: Final = int(Qt.ItemDataRole.UserRole)
FILTER_TEXT_SEPARATOR: Final = "\n"
FIELD_SEPARATOR: Final = " · "
COUNT_TITLE_FORMAT: Final = "{title} {count}"
RELAY_ICON_SIZE: Final = 32
RELAY_ITEM_SPACING: Final = 2
RELAY_ITEM_PADDING: Final = 2
RELAY_PROCESSING_ROLE: Final = int(Qt.ItemDataRole.UserRole) + 1
SWEEP_PERIOD_S: Final = 1.2
SWEEP_BAND_FRACTION: Final = 0.6
SWEEP_FRAME_MS: Final = 33
TILE_SQUARE_POINTS: Final = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
