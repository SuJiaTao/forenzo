import ipaddress
from urllib.parse import urlsplit, urlunsplit

from forenzo.core.directory.crawler.constants import BLOCKED_HOST_SUFFIXES, DEFAULT_PORTS
from forenzo.core.directory.model import RelayUrl


def normalize_relay_url(raw: str) -> RelayUrl | None:
    try:
        parts = urlsplit(raw.strip())
        port = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    host = parts.hostname
    if scheme not in DEFAULT_PORTS or not host or _is_blocked_host(host):
        return None
    netloc = f"[{host}]" if ":" in host else host
    if port is not None and port != DEFAULT_PORTS[scheme]:
        netloc = f"{netloc}:{port}"
    path = parts.path.rstrip("/")
    return RelayUrl(urlunsplit((scheme, netloc, path, parts.query, "")))


def extract_host(url: RelayUrl) -> str:
    return urlsplit(url).hostname or url


def _is_blocked_host(host: str) -> bool:
    if f".{host}".endswith(BLOCKED_HOST_SUFFIXES):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return not ip.is_global
