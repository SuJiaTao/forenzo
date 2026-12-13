from typing import Final

TIMEOUT_REASON: Final = "timeout"
RELAY_RECONNECT: Final = False
FILTER_LOG_MAX_CHARS: Final = 200
SDK_USER_AGENT: Final = "nostr-sdk/0.45.6"
HTTP_METHOD: Final = "GET"
HTTPS_SCHEME: Final = "https"
DEFAULT_PORTS: Final = {"http": 80, "https": 443}
HTTP_READ_CHUNK: Final = 64 * 1024
OK_STATUS: Final = 200
REDIRECT_STATUSES: Final = frozenset({301, 302, 303, 307, 308})
LOCATION_HEADER: Final = "Location"
CONTENT_LENGTH_HEADER: Final = "Content-Length"
