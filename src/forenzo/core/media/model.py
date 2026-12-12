from dataclasses import dataclass
from enum import Enum


class MediaFetchStatus(Enum):
    OK = "ok"
    NO_RESPONSE = "no response"
    BAD_CONTENT = "bad content"


class ImageFormat(Enum):
    PNG = "png"
    JPEG = "jpeg"
    WEBP = "webp"
    GIF = "gif"


@dataclass(frozen=True, slots=True)
class MediaFetchResult:
    status: MediaFetchStatus
    content: bytes
    image_format: ImageFormat | None
    detail: str
