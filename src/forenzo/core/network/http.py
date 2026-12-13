import http.client
import ipaddress
import logging
import socket
import ssl
import time
from collections.abc import Callable, Mapping
from typing import override
from urllib.parse import urljoin, urlsplit

from forenzo.core.network.constants import (
    CONTENT_LENGTH_HEADER,
    DEFAULT_PORTS,
    HTTP_METHOD,
    HTTP_READ_CHUNK,
    HTTPS_SCHEME,
    LOCATION_HEADER,
    OK_STATUS,
    REDIRECT_STATUSES,
)
from forenzo.core.network.model import HttpFetchLimits

_log = logging.getLogger(__name__)


class RefusedFetchError(Exception):
    pass


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: int, address: str, timeout_s: float) -> None:
        super().__init__(host, port, timeout=timeout_s)
        self._address = address

    @override
    def connect(self) -> None:
        self.sock = socket.create_connection((self._address, self.port), self.timeout)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, port: int, address: str, timeout_s: float) -> None:
        self._tls_context = ssl.create_default_context()
        super().__init__(host, port, timeout=timeout_s, context=self._tls_context)
        self._address = address

    @override
    def connect(self) -> None:
        raw_socket = socket.create_connection((self._address, self.port), self.timeout)
        try:
            self.sock = self._tls_context.wrap_socket(raw_socket, server_hostname=self.host)
        except OSError:
            raw_socket.close()
            raise


def is_fetchable_http_url(url: str) -> bool:
    if not (url.isascii() and url.isprintable()) or " " in url:
        return False
    try:
        parts = urlsplit(url)
        _ = parts.port
    except ValueError:
        return False
    return parts.scheme in DEFAULT_PORTS and bool(parts.hostname) and parts.username is None


def fetch_http_body(url: str, headers: Mapping[str, str], limits: HttpFetchLimits, is_allowed_url: Callable[[str], bool]) -> bytes:
    deadline = time.monotonic() + limits.deadline_s
    current = url
    for _ in range(limits.max_redirects + 1):
        if not is_allowed_url(current):
            raise RefusedFetchError(f"URL not allowed: {current}")
        if time.monotonic() > deadline:
            raise TimeoutError("fetch took too long")
        status, location, content = _fetch_single_http_response(current, headers, limits, deadline)
        if status == OK_STATUS:
            return content
        if status not in REDIRECT_STATUSES or location is None:
            raise http.client.HTTPException(f"HTTP {status}")
        current = urljoin(current, location)
    raise RefusedFetchError("too many redirects")


def _fetch_single_http_response(url: str, headers: Mapping[str, str], limits: HttpFetchLimits, deadline: float) -> tuple[int, str | None, bytes]:
    started = time.monotonic()
    parts = urlsplit(url)
    host = parts.hostname or ""
    port = parts.port or DEFAULT_PORTS[parts.scheme]
    path = f"{parts.path or '/'}?{parts.query}" if parts.query else parts.path or "/"
    connection_type = _PinnedHTTPSConnection if parts.scheme == HTTPS_SCHEME else _PinnedHTTPConnection
    connection = connection_type(host, port, _resolve_global_address(host, port), limits.socket_timeout_s)
    try:
        connection.request(HTTP_METHOD, path, headers=dict(headers))
        response = connection.getresponse()
        location = response.getheader(LOCATION_HEADER) if response.status != OK_STATUS else None
        content = _read_capped_http_body(response, limits.max_bytes, deadline) if response.status == OK_STATUS else b""
    finally:
        connection.close()
    _log.debug(
        "http %s %s://%s:%d: %d, %d bytes in %.2fs", HTTP_METHOD, parts.scheme, host, port, response.status, len(content), time.monotonic() - started
    )
    return response.status, location, content


def _resolve_global_address(host: str, port: int) -> str:
    addresses = [str(info[4][0]) for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)]
    if not addresses or not all(ipaddress.ip_address(address).is_global for address in addresses):
        raise RefusedFetchError(f"{host} resolves to a non-public address ({', '.join(addresses)})")
    return addresses[0]


def _read_capped_http_body(response: http.client.HTTPResponse, max_bytes: int, deadline: float) -> bytes:
    length = response.getheader(CONTENT_LENGTH_HEADER)
    if length is not None and length.isdigit() and int(length) > max_bytes:
        raise RefusedFetchError(f"larger than {max_bytes} bytes")
    chunks: list[bytes] = []
    total = 0
    while chunk := response.read(HTTP_READ_CHUNK):
        total += len(chunk)
        if total > max_bytes:
            raise RefusedFetchError(f"larger than {max_bytes} bytes")
        if time.monotonic() > deadline:
            raise TimeoutError("download took too long")
        chunks.append(chunk)
    return b"".join(chunks)
