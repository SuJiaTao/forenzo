from urllib.parse import urlsplit

from forenzo.core.media.constants import MEDIA_PORT, MEDIA_SCHEME


def is_fetchable_media_url(url: str) -> bool:
    if not (url.isascii() and url.isprintable()) or " " in url:
        return False
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    return parts.scheme == MEDIA_SCHEME and bool(parts.hostname) and parts.username is None and port in (None, MEDIA_PORT)
