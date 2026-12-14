import re
from typing import Final

CLIENT_NAME_MAX_LENGTH: Final = 32
QUOTE_URI_PREFIXES: Final = ("nostr:nevent1", "nostr:note1", "nostr:naddr1")
MEDIA_URL_PATTERN: Final = re.compile(r"https?://\S+\.(?:jpe?g|png|webp|gif|mp4|mov|webm)\b", re.IGNORECASE)
NPUB_HEAD_LENGTH: Final = 9
NPUB_TAIL_LENGTH: Final = 4
ELLIPSIS: Final = "…"
AGE_UNITS: Final = ((86400, "d"), (3600, "h"), (60, "m"))
JSON_INDENT: Final = 2
OUTBOX_RELAYS_PER_AUTHOR: Final = 2
OUTBOX_AUTHOR_CHUNK: Final = 100
SAMPLE_KINDS: Final = (1,)
EVENTS_PER_RELAY: Final = 10
FEED_AUTHOR_BATCH: Final = 16
FEED_NOTES_PER_AUTHOR: Final = 3
FEED_WINDOW_S: Final = 86400
