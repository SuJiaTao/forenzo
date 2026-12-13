import re
from typing import Final

from forenzo.core.directory.model import ListKind
from forenzo.core.network.constants import SDK_USER_AGENT

NODE_CAP: Final = 2**14
LIST_PAGE_SIZE: Final = 100
SATURATION_PAGES: Final = 3
MAX_PAGES_PER_RELAY: Final = 50
CONNECT_TIMEOUT_S: Final = 3.0
PAGE_TIMEOUT_S: Final = 3.0
NIP11_TIMEOUT_S: Final = 3.0
MIN_INTERVAL_S: Final = 1.0
BASE_BACKOFF_S: Final = 1.0
MAX_BACKOFF_S: Final = 8.0
MAX_RETRIES: Final = 2
MAX_TIMEOUT_RETRIES: Final = 1
MAX_HOST_TIMEOUTS: Final = 3
WORKERS: Final = 10

DEFAULT_PORTS: Final = {"ws": 80, "wss": 443}
BLOCKED_HOST_SUFFIXES: Final = (".localhost", ".local", ".onion", ".ts.net", ".home.arpa")
HOST_LABEL_PATTERN: Final = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?")
EMBEDDED_SCHEME_PATTERN: Final = re.compile(r"(?:wss?|https?):|https?//", re.IGNORECASE)

LIST_TAG_NAMES: Final = {ListKind.RELAY_LIST: "r", ListKind.DM_RELAY_LIST: "relay"}
HOST_UNREACHABLE_REASON: Final = "host unreachable (timeout)"
TRANSIENT_MARKERS: Final = ("rate-limited", "timeout", "timed out", "too many", "429", "502", "503", "504")
NIP11_ACCEPT: Final = "application/nostr+json"
NIP11_MAX_BYTES: Final = 65536
NIP11_MAX_REDIRECTS: Final = 3
NIP11_HEADERS: Final = {"Accept": NIP11_ACCEPT, "User-Agent": SDK_USER_AGENT}
