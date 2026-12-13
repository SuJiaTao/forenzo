from typing import Final

from forenzo.core.network.model import HttpFetchLimits

MEDIA_SCHEME: Final = "https"
MEDIA_PORT: Final = 443
MEDIA_HEADERS: Final = {"Accept": "image/png, image/jpeg, image/webp, image/gif"}
MAX_MEDIA_BYTES: Final = 5 * 1024 * 1024
MAX_MEDIA_REDIRECTS: Final = 3
MEDIA_SOCKET_TIMEOUT_S: Final = 2.0
MEDIA_DEADLINE_S: Final = 10.0
MEDIA_FETCH_LIMITS: Final = HttpFetchLimits(MAX_MEDIA_BYTES, MAX_MEDIA_REDIRECTS, MEDIA_SOCKET_TIMEOUT_S, MEDIA_DEADLINE_S)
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
