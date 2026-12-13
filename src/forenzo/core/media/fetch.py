import http.client
import logging

from forenzo.core.media.constants import (
    GIF_SIGNATURES,
    JPEG_SIGNATURE,
    MEDIA_FETCH_LIMITS,
    MEDIA_HEADERS,
    MEDIA_SNIFF_PREVIEW,
    PNG_SIGNATURE,
    RIFF_SIGNATURE,
    WEBP_SIGNATURE,
    WEBP_SIGNATURE_SLICE,
)
from forenzo.core.media.model import ImageFormat, MediaFetchResult, MediaFetchStatus
from forenzo.core.media.url import is_fetchable_media_url
from forenzo.core.network.http import RefusedFetchError, fetch_http_body

_log = logging.getLogger(__name__)


class _BadContentError(Exception):
    pass


def fetch_media_bytes(url: str) -> MediaFetchResult:
    try:
        content, image_format = _fetch_verified_media(url)
    except (_BadContentError, RefusedFetchError) as error:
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
    if content.startswith(GIF_SIGNATURES):
        return ImageFormat.GIF
    return None


def _fetch_verified_media(url: str) -> tuple[bytes, ImageFormat]:
    content = fetch_http_body(url, MEDIA_HEADERS, MEDIA_FETCH_LIMITS, is_fetchable_media_url)
    image_format = sniff_image_format(content)
    if image_format is None:
        raise _BadContentError(f"not a PNG, JPEG, WebP or GIF image (starts with {content[:MEDIA_SNIFF_PREVIEW]!r})")
    return content, image_format
