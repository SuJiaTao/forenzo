import re
from typing import Final

CONTROL_CATEGORY: Final = "Cc"
INLINE_STRIPPED_CATEGORIES: Final = frozenset({"Cc", "Cf"})
KEPT_CONTROLS: Final = frozenset("\n\t")
BIDI_CONTROLS: Final = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
LUMINANCE_WEIGHTS: Final = (0.2126, 0.7152, 0.0722)
CONTRAST_LUMINANCE_THRESHOLD: Final = 0.179
WORK_QUEUE_FAILED_MESSAGE: Final = "work queue items failed"
PUBKEY_HEX_PATTERN: Final = re.compile(r"[0-9a-f]{64}")
DATA_DIR_ENV: Final = "FORENZO_DATA_DIR"
APP_DIR_NAME: Final = "forenzo"
BARE_FILTER_CATEGORY: Final = ""
FILTER_CATEGORY_SEPARATOR: Final = ":"
