from typing import Final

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
RELAY_ROW_LIMIT: Final = 8
RELAY_ROW_SEPARATOR: Final = ", "
RELAY_OVERFLOW_TEXT: Final = "+{count} more"
