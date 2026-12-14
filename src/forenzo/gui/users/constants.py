from typing import Final

USER_CARD_MIN_WIDTH: Final = 450
LAYOUT_DELAY_MS: Final = 100
BRIDGED_LABEL: Final = "bridged"
JSON_BLOCK_SEPARATOR: Final = "\n\n"
UNRESOLVED_LABEL: Final = "unresolved"
UNRESOLVED_AUTHOR_LIMIT: Final = 64
USER_COUNT_FORMAT: Final = "{users} users · {unresolved} unresolved"
USER_FILTER_COUNT_FORMAT: Final = "{shown_users} / {users} users · {shown_unresolved} / {unresolved} unresolved"
USER_FILTER_PLACEHOLDER_TEXT: Final = "Filter · name: content: outbox: inbox: seen: tags: json: npub:"
USER_FILTER_TOOLTIP: Final = (
    "Words without a category match name, profile text or npub.\nAny word in a category can match; every category used must match."
)
