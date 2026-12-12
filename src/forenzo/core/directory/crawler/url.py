import ipaddress
from urllib.parse import unquote, urlsplit, urlunsplit

from forenzo.core.directory.crawler.constants import BLOCKED_HOST_SUFFIXES, DEFAULT_PORTS, EMBEDDED_SCHEME_PATTERN, HOST_LABEL_PATTERN
from forenzo.core.directory.crawler.tlds import IANA_TLDS
from forenzo.core.directory.model import RelayUrl


def normalize_relay_url(raw: str) -> RelayUrl | None:
    try:
        parts = urlsplit(raw.strip())
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    host = (parts.hostname or "").rstrip(".")
    if scheme not in DEFAULT_PORTS or not _is_public_host(host) or not _is_clean_relay_path(parts.path, parts.query):
        return None
    netloc = f"[{host}]" if ":" in host else host
    if port is not None and port != DEFAULT_PORTS[scheme]:
        netloc = f"{netloc}:{port}"
    path = parts.path.rstrip("/")
    return RelayUrl(urlunsplit((scheme, netloc, path, parts.query, "")))


def extract_host(url: RelayUrl) -> str:
    return urlsplit(url).hostname or url


def _is_public_host(host: str) -> bool:
    if f".{host}".endswith(BLOCKED_HOST_SUFFIXES):
        return False
    try:
        return ipaddress.ip_address(host).is_global
    except ValueError:
        labels = host.split(".")
        return len(labels) >= 2 and labels[-1] in IANA_TLDS and all(HOST_LABEL_PATTERN.fullmatch(label) for label in labels)


def _is_clean_relay_path(path: str, query: str) -> bool:
    if EMBEDDED_SCHEME_PATTERN.search(path):
        return False
    return not any(char.isspace() or not char.isprintable() for char in unquote(path + query))
