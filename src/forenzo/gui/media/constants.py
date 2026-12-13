from typing import Final

from forenzo.core.media.model import ImageFormat, MediaFetchStatus

MAX_IMAGE_DIMENSION: Final = 4096
MAX_SCALED_IMAGE_DIMENSION: Final = 16384
SCALED_IMAGE_DIMENSION: Final = 2048
SCALABLE_IMAGE_FORMATS: Final = frozenset({ImageFormat.JPEG})
IMAGE_ALLOCATION_LIMIT_MB: Final = 64
DOMINANT_SAMPLE_SIZE: Final = 16
MIN_PIXEL_ALPHA: Final = 0.5
MEDIA_FETCH_WORKERS: Final = 2
MEDIA_THREAD_PREFIX: Final = "media-fetch"
MEDIA_BUTTON_SIZE: Final = 24
MEDIA_ICON_SIZE: Final = 14
MEDIA_BUTTON_COLOR: Final = "#ffffff"
FETCH_ICON_NAME: Final = "file-arrow-down"
FETCHING_ICON_NAME: Final = "hourglass-split"
MEDIA_STATUS_ICONS: Final = {
    MediaFetchStatus.NO_RESPONSE: "x-octagon",
    MediaFetchStatus.BAD_CONTENT: "exclamation-triangle-fill",
}
MEDIA_STATUS_SEVERITY: Final = (MediaFetchStatus.OK, MediaFetchStatus.NO_RESPONSE, MediaFetchStatus.BAD_CONTENT)
FETCH_TOOLTIP: Final = "Fetch picture and banner (contacts their hosts)"
FETCHING_TOOLTIP: Final = "Fetching\u2026"
MEDIA_STATUS_TOOLTIP: Final = "{status}: {detail}"
