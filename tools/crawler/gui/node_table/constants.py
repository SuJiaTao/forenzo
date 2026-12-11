from enum import IntEnum
from typing import Final


class Column(IntEnum):
    URL = 0
    DEPTH = 1
    VIA = 2
    STATUS = 3
    EVENTS = 4
    ATTEMPTS = 5
    SOFTWARE = 6
    REASON = 7


COLUMN_HEADERS: Final = ("URL", "Depth", "Via", "Status", "Events", "Attempts", "Software", "Reason")
COLUMN_WIDTHS: Final = (220, 50, 55, 70, 55, 65, 110)
