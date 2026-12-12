from typing import Final

from forenzo.core.directory.model import ListKind

SEEDS: Final = (
    "wss://relay.damus.io",
    "wss://nos.lol",
)
NODE_CAP: Final = 2**14
MAX_DEPTH: Final[int | None] = None
LIST_PAGE_SIZE: Final = 100
SATURATION_PAGES: Final = 3
MAX_PAGES_PER_RELAY: Final = 50
CONNECT_TIMEOUT_S: Final = 3.0
PAGE_TIMEOUT_S: Final = 3.0
NIP11_TIMEOUT_S: Final = 3.0
MIN_INTERVAL_S: Final = 1.0
BASE_BACKOFF_S: Final = 1.0
MAX_RETRIES: Final = 4
MAX_CONNECT_RETRIES: Final = 1
WORKERS: Final = 10

DEFAULT_PORTS: Final = {"ws": 80, "wss": 443}
BLOCKED_HOST_SUFFIXES: Final = (".localhost", ".local", ".onion")

LIST_TAG_NAMES: Final = {ListKind.RELAY_LIST: "r", ListKind.DM_RELAY_LIST: "relay"}
TIMEOUT_REASON: Final = "timeout"
TRANSIENT_MARKERS: Final = ("rate-limited", "timeout", "timed out", "too many", "429", "502", "503", "504")
NIP11_ACCEPT: Final = "application/nostr+json"
NIP11_MAX_BYTES: Final = 65536
