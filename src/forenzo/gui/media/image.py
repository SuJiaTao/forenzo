import logging
from dataclasses import dataclass

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF, QSizeF, Qt
from PySide6.QtGui import QImage, QImageReader, QPainter, QPainterPath

from forenzo.core.media.fetch import fetch_media_bytes
from forenzo.core.media.model import MediaFetchStatus
from forenzo.core.media.palette import RgbPixel
from forenzo.gui.media.constants import (
    DOMINANT_SAMPLE_SIZE,
    IMAGE_ALLOCATION_LIMIT_MB,
    MAX_IMAGE_DIMENSION,
    MAX_SCALED_IMAGE_DIMENSION,
    MEDIA_STATUS_SEVERITY,
    MIN_PIXEL_ALPHA,
    SCALABLE_IMAGE_FORMATS,
    SCALED_IMAGE_DIMENSION,
)

_log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class MediaImageResult:
    status: MediaFetchStatus
    image: QImage | None
    detail: str


def fetch_media_image(url: str) -> MediaImageResult:
    result = fetch_media_bytes(url)
    if result.status is not MediaFetchStatus.OK or result.image_format is None:
        return MediaImageResult(result.status, None, result.detail)
    buffer = QBuffer()
    buffer.setData(QByteArray(result.content))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer, QByteArray(result.image_format.value.encode()))
    reader.setAllocationLimit(IMAGE_ALLOCATION_LIMIT_MB)
    size = reader.size()
    limit = MAX_SCALED_IMAGE_DIMENSION if result.image_format in SCALABLE_IMAGE_FORMATS else MAX_IMAGE_DIMENSION
    if not size.isValid() or max(size.width(), size.height()) > limit:
        _log.warning("media %s: image size %dx%d rejected", url, size.width(), size.height())
        return MediaImageResult(MediaFetchStatus.BAD_CONTENT, None, f"image size unknown or above {limit} px")
    if max(size.width(), size.height()) > MAX_IMAGE_DIMENSION:
        reader.setScaledSize(size.scaled(SCALED_IMAGE_DIMENSION, SCALED_IMAGE_DIMENSION, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        _log.warning("media %s: decode failed: %s", url, reader.errorString())
        return MediaImageResult(MediaFetchStatus.BAD_CONTENT, None, reader.errorString())
    return MediaImageResult(MediaFetchStatus.OK, image, "")


def pick_worst_media_result(results: list[MediaImageResult]) -> MediaImageResult:
    return max(results, key=lambda result: MEDIA_STATUS_SEVERITY.index(result.status))


def read_image_pixels(image: QImage) -> list[RgbPixel]:
    sample = image.scaled(
        DOMINANT_SAMPLE_SIZE, DOMINANT_SAMPLE_SIZE, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
    ).convertToFormat(QImage.Format.Format_ARGB32)
    colors = (sample.pixelColor(x, y) for y in range(sample.height()) for x in range(sample.width()))
    return [(color.redF(), color.greenF(), color.blueF()) for color in colors if color.alphaF() >= MIN_PIXEL_ALPHA]


def find_cover_source_rect(image_size: QSizeF, target_size: QSizeF) -> QRectF:
    scale = max(target_size.width() / image_size.width(), target_size.height() / image_size.height())
    width = target_size.width() / scale
    height = target_size.height() / scale
    return QRectF((image_size.width() - width) / 2, (image_size.height() - height) / 2, width, height)


def render_avatar_image(image: QImage, size: int, radius: float, pixel_ratio: float) -> QImage:
    avatar = QImage(round(size * pixel_ratio), round(size * pixel_ratio), QImage.Format.Format_ARGB32_Premultiplied)
    avatar.setDevicePixelRatio(pixel_ratio)
    avatar.fill(Qt.GlobalColor.transparent)
    outline = QPainterPath()
    outline.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    painter = QPainter(avatar)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setClipPath(outline)
    painter.drawImage(QRectF(0, 0, size, size), image, find_cover_source_rect(QSizeF(image.size()), QSizeF(size, size)))
    painter.end()
    return avatar
