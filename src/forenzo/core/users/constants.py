from typing import Final

from forenzo.core.fetch.constants import PROFILE_KIND
from forenzo.core.relays.model import ListKind

DISPLAY_NAME_FIELDS: Final = ("display_name", "name")
DISPLAY_NAME_MAX_LENGTH: Final = 64
PROXY_TAG_NAME: Final = "proxy"
ABOUT_FIELD: Final = "about"
PROFILE_FIELD_LABELS: Final = (
    ("website", "website"),
    ("nip05", "nip05"),
    ("lud16", "lightning"),
    ("lud06", "lightning"),
    ("birthday", "birthday"),
    ("fediverse", "fediverse"),
)
BIRTHDAY_DAY_KEY: Final = "day"
BIRTHDAY_MONTH_KEY: Final = "month"
BIRTHDAY_YEAR_KEY: Final = "year"
BIRTHDAY_DAY_RANGE: Final = range(1, 32)
BIRTHDAY_MONTH_RANGE: Final = range(1, 13)
BIRTHDAY_YEAR_RANGE: Final = range(1, 10000)
MONTH_NAMES: Final = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)
PICTURE_FIELD: Final = "picture"
BANNER_FIELD: Final = "banner"
OUTBOX_LABEL: Final = "outbox"
INBOX_LABEL: Final = "inbox"
DM_LABEL: Final = "DM"
READ_MARKER: Final = "read"
WRITE_MARKER: Final = "write"
BOT_FIELD: Final = "bot"
SHALLOW_RELAY_DEPTH: Final = 1
DEEP_RELAY_SHARE: Final = 0.5
HYDRATION_INDEXERS: Final = 2
HYDRATION_KINDS: Final = (PROFILE_KIND, ListKind.RELAY_LIST, ListKind.DM_RELAY_LIST)
UNRESOLVED_NOTES_PER_AUTHOR: Final = 3
NOTES_PER_RELAY: Final = 20
USER_BASE: Final = 256
NAME_FILTER_CATEGORY: Final = "name"
CONTENT_FILTER_CATEGORY: Final = "content"
OUTBOX_FILTER_CATEGORY: Final = "outbox"
INBOX_FILTER_CATEGORY: Final = "inbox"
SEEN_FILTER_CATEGORY: Final = "seen"
TAGS_FILTER_CATEGORY: Final = "tags"
JSON_FILTER_CATEGORY: Final = "json"
NPUB_FILTER_CATEGORY: Final = "npub"
USER_FILTER_CATEGORIES: Final = (
    NAME_FILTER_CATEGORY,
    CONTENT_FILTER_CATEGORY,
    OUTBOX_FILTER_CATEGORY,
    INBOX_FILTER_CATEGORY,
    SEEN_FILTER_CATEGORY,
    TAGS_FILTER_CATEGORY,
    JSON_FILTER_CATEGORY,
    NPUB_FILTER_CATEGORY,
)
