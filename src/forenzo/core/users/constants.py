from typing import Final

DISPLAY_NAME_FIELDS: Final = ("display_name", "name")
DISPLAY_NAME_MAX_LENGTH: Final = 64
STRIPPED_CATEGORIES: Final = frozenset({"Cc", "Cf"})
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
BIRTHDAY_PARTS: Final = ("year", "month", "day")
KEPT_CONTROLS: Final = frozenset("\n\t")
BIDI_CONTROLS: Final = frozenset("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069")
PROFILE_SECTION_SEPARATOR: Final = "\n\n"
PICTURE_FIELD: Final = "picture"
BANNER_FIELD: Final = "banner"
