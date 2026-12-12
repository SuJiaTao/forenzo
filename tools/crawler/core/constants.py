from typing import Final

from tools.crawler.shared.model import ListKind

SEEDS: Final = (
    "wss://purplepag.es",
    "wss://relay.damus.io",
    "wss://nos.lol",
)
NODE_CAP: Final = 100
LIST_TRUNCATE: Final = 20
FETCH_TIMEOUT_S: Final = 5.0
MIN_INTERVAL_S: Final = 1.0
BASE_BACKOFF_S: Final = 1.0
MAX_RETRIES: Final = 5
WORKERS: Final = 10

DEFAULT_PORTS: Final = {"ws": 80, "wss": 443}
BLOCKED_HOST_SUFFIXES: Final = (".localhost", ".local", ".onion")

LIST_TAG_NAMES: Final = {ListKind.RELAY_LIST: "r", ListKind.DM_RELAY_LIST: "relay"}
TIMEOUT_REASON: Final = "timeout"
TRANSIENT_MARKERS: Final = ("rate-limited", "timeout", "timed out", "too many", "429", "502", "503", "504")
NIP11_ACCEPT: Final = "application/nostr+json"
NIP11_MAX_BYTES: Final = 65536
