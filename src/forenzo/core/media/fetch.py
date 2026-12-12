import hashlib
import http.client
import ipaddress
import logging
import socket
import ssl
import time
from typing import override
from urllib.parse import urljoin, urlsplit

from forenzo.core.media.constants import (
    BLOSSOM_HASH_PATTERN,
    CONTENT_LENGTH_HEADER,
    JPEG_SIGNATURE,
    LOCATION_HEADER,
    MAX_MEDIA_BYTES,
    MAX_MEDIA_REDIRECTS,
    MEDIA_DEADLINE_S,
    MEDIA_HEADERS,
    MEDIA_METHOD,
    MEDIA_PORT,
    MEDIA_READ_CHUNK,
    MEDIA_SNIFF_PREVIEW,
    MEDIA_SOCKET_TIMEOUT_S,
    OK_STATUS,
    PNG_SIGNATURE,
    REDIRECT_STATUSES,
    RIFF_SIGNATURE,
    WEBP_SIGNATURE,
    WEBP_SIGNATURE_SLICE,
)
from forenzo.core.media.model import ImageFormat, MediaFetchResult, MediaFetchStatus
from forenzo.core.media.url import is_fetchable_media_url

_log = logging.getLogger(__name__)


class _BadContentError(Exception):
    pass


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str) -> None:
        self._tls_context = ssl.create_default_context()
        super().__init__(host, MEDIA_PORT, timeout=MEDIA_SOCKET_TIMEOUT_S, context=self._tls_context)
        self._address = address

    @override
    def connect(self) -> None:
        raw_socket = socket.create_connection((self._address, MEDIA_PORT), MEDIA_SOCKET_TIMEOUT_S)
        try:
            self.sock = self._tls_context.wrap_socket(raw_socket, server_hostname=self.host)
        except OSError:
            raw_socket.close()
            raise


def fetch_media_bytes(url: str) -> MediaFetchResult:
    deadline = time.monotonic() + MEDIA_DEADLINE_S
    try:
        content, image_format = _fetch_verified_media(url, deadline)
    except _BadContentError as error:
        _log.warning("media %s: bad content: %s", url, error)
        return MediaFetchResult(MediaFetchStatus.BAD_CONTENT, b"", None, str(error))
    except (OSError, http.client.HTTPException) as error:
        _log.warning("media %s: no response: %s", url, str(error) or type(error).__name__)
        return MediaFetchResult(MediaFetchStatus.NO_RESPONSE, b"", None, str(error) or type(error).__name__)
    _log.info("media %s: %s, %d bytes", url, image_format.value, len(content))
    return MediaFetchResult(MediaFetchStatus.OK, content, image_format, "")


def sniff_image_format(content: bytes) -> ImageFormat | None:
    if content.startswith(PNG_SIGNATURE):
        return ImageFormat.PNG
    if content.startswith(JPEG_SIGNATURE):
        return ImageFormat.JPEG
    if content.startswith(RIFF_SIGNATURE) and content[WEBP_SIGNATURE_SLICE] == WEBP_SIGNATURE:
        return ImageFormat.WEBP
    return None


def _fetch_verified_media(url: str, deadline: float) -> tuple[bytes, ImageFormat]:
    content = _fetch_following_redirects(url, deadline)
    image_format = sniff_image_format(content)
    if image_format is None:
        raise _BadContentError(f"not a PNG, JPEG or WebP image (starts with {content[:MEDIA_SNIFF_PREVIEW]!r})")
    match = BLOSSOM_HASH_PATTERN.search(urlsplit(url).path)
    if match and hashlib.sha256(content).hexdigest() != match.group(1):
        raise _BadContentError(f"sha256 does not match the URL ({image_format.value}, {len(content)} bytes)")
    return content, image_format


def _fetch_following_redirects(url: str, deadline: float) -> bytes:
    current = url
    for _ in range(MAX_MEDIA_REDIRECTS + 1):
        if not is_fetchable_media_url(current):
            raise _BadContentError("not an https URL")
        if time.monotonic() > deadline:
            raise TimeoutError("fetch took too long")
        parts = urlsplit(current)
        path = f"{parts.path or '/'}?{parts.query}" if parts.query else parts.path or "/"
        status, location, content = _fetch_single_media_response(parts.hostname or "", path, deadline)
        if status == OK_STATUS:
            return content
        if status not in REDIRECT_STATUSES or location is None:
            raise http.client.HTTPException(f"HTTP {status}")
        current = urljoin(current, location)
    raise _BadContentError("too many redirects")


def _fetch_single_media_response(host: str, path: str, deadline: float) -> tuple[int, str | None, bytes]:
    connection = _PinnedHTTPSConnection(host, _resolve_global_address(host))
    try:
        connection.request(MEDIA_METHOD, path, headers=MEDIA_HEADERS)
        response = connection.getresponse()
        if response.status != OK_STATUS:
            return response.status, response.getheader(LOCATION_HEADER), b""
        return response.status, None, _read_capped_media_body(response, deadline)
    finally:
        connection.close()


def _resolve_global_address(host: str) -> str:
    addresses = [str(info[4][0]) for info in socket.getaddrinfo(host, MEDIA_PORT, type=socket.SOCK_STREAM)]
    if not addresses or not all(ipaddress.ip_address(address).is_global for address in addresses):
        raise _BadContentError(f"{host} resolves to a non-public address ({', '.join(addresses)})")
    return addresses[0]


def _read_capped_media_body(response: http.client.HTTPResponse, deadline: float) -> bytes:
    length = response.getheader(CONTENT_LENGTH_HEADER)
    if length is not None and length.isdigit() and int(length) > MAX_MEDIA_BYTES:
        raise _BadContentError(f"larger than {MAX_MEDIA_BYTES} bytes")
    chunks: list[bytes] = []
    total = 0
    while chunk := response.read(MEDIA_READ_CHUNK):
        total += len(chunk)
        if total > MAX_MEDIA_BYTES:
            raise _BadContentError(f"larger than {MAX_MEDIA_BYTES} bytes")
        if time.monotonic() > deadline:
            raise TimeoutError("download took too long")
        chunks.append(chunk)
    return b"".join(chunks)
