from typing import Final

from forenzo.core.directory.model import FetchStatus, RelayTrait

DEFAULT_CAN_AUTHENTICATE: Final = True
DEFAULT_ACCEPTS_PAID_RELAYS: Final = False
DEFAULT_MAX_POW_DIFFICULTY: Final = 20

STATUS_TRAITS: Final = {
    FetchStatus.PARTIAL: RelayTrait.PARTIAL,
    FetchStatus.GAVE_UP: RelayTrait.GAVE_UP,
    FetchStatus.REFUSED: RelayTrait.REFUSED,
    FetchStatus.STOPPED: RelayTrait.STOPPED,
}
UNUSABLE_TRAITS: Final = frozenset(
    {RelayTrait.PARTIAL, RelayTrait.GAVE_UP, RelayTrait.REFUSED, RelayTrait.NO_RELAY_INFO, RelayTrait.WRITES_RESTRICTED}
)
AUTH_TRAITS: Final = frozenset({RelayTrait.AUTH_REQUIRED, RelayTrait.AUTH_CHALLENGED})
KNOWN_INDEXER_URLS: Final = frozenset({"wss://purplepag.es", "wss://user.kindpag.es", "wss://relay.nos.social", "wss://indexer.coracle.social"})
RELAY_NAME_MAX_LENGTH: Final = 64
SUMMARY_TIME_FORMAT: Final = "%Y-%m-%d %H:%M"
SUMMARY_LIST_SEPARATOR: Final = ", "
SEED_ORIGIN_TEXT: Final = "seed"
GLYPH_SKIPPED_LABELS: Final = frozenset({"relay", "nostr", "nos", "wss"})
GLYPH_CATEGORY_PREFIXES: Final = ("L", "N")
COMBINING_CATEGORY_PREFIX: Final = "M"
