import unicodedata

from forenzo.core.shared.constants import BIDI_CONTROLS, CONTROL_CATEGORY, INLINE_STRIPPED_CATEGORIES, KEPT_CONTROLS


def sanitize_display_text(text: str) -> str:
    return "".join(
        char for char in text if char in KEPT_CONTROLS or (unicodedata.category(char) != CONTROL_CATEGORY and char not in BIDI_CONTROLS)
    ).strip()


def sanitize_inline_text(text: str) -> str:
    return "".join(char for char in text if unicodedata.category(char) not in INLINE_STRIPPED_CATEGORIES).strip()


def escape_control_text(text: str, kept: frozenset[str] = frozenset()) -> str:
    return "".join(
        char if char in kept or unicodedata.category(char) not in INLINE_STRIPPED_CATEGORIES else char.encode("unicode_escape").decode("ascii")
        for char in text
    )
