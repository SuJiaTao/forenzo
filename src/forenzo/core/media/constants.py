from typing import Final

MEDIA_SCHEME: Final = "https"
MEDIA_PORT: Final = 443
MEDIA_METHOD: Final = "GET"
MEDIA_HEADERS: Final = {"User-Agent": "forenzo", "Accept": "image/png, image/jpeg, image/webp, image/gif"}
MAX_MEDIA_BYTES: Final = 5 * 1024 * 1024
MAX_MEDIA_REDIRECTS: Final = 3
MEDIA_SOCKET_TIMEOUT_S: Final = 2.0
MEDIA_DEADLINE_S: Final = 10.0
MEDIA_READ_CHUNK: Final = 64 * 1024
OK_STATUS: Final = 200
REDIRECT_STATUSES: Final = frozenset({301, 302, 303, 307, 308})
LOCATION_HEADER: Final = "Location"
CONTENT_LENGTH_HEADER: Final = "Content-Length"
PNG_SIGNATURE: Final = b"\x89PNG\r\n\x1a\n"
JPEG_SIGNATURE: Final = b"\xff\xd8\xff"
GIF_SIGNATURES: Final = (b"GIF87a", b"GIF89a")
RIFF_SIGNATURE: Final = b"RIFF"
WEBP_SIGNATURE: Final = b"WEBP"
WEBP_SIGNATURE_SLICE: Final = slice(8, 12)
MEDIA_SNIFF_PREVIEW: Final = 16
DOMINANT_HUE_BUCKETS: Final = 12
MIN_CHROMA_SATURATION: Final = 0.2
MIN_CHROMA_VALUE: Final = 0.15
