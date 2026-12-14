import argparse
import colorsys
import hashlib
import math
import random
import string
import sys
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Final, override

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath, QPainterPathStroker, QPaintEvent, QPen, QPolygonF
from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from forenzo.core.identicon.constants import SATURATION_MAX, SATURATION_MIN, VALUE_MAX, VALUE_MIN

type Point = tuple[float, float]
type Loop = list[Point]


class _BoxKind(Enum):
    SQUARE = (0.45, 0.45)
    RECT = (0.62, 0.31)


@dataclass(frozen=True, slots=True)
class _PlacedBox:
    kind: _BoxKind
    x: float
    y: float
    angle: float
    size: float


@dataclass(frozen=True, slots=True)
class _BoxChunk:
    kind: _BoxKind
    t: int
    theta: int


@dataclass(frozen=True, slots=True)
class _BlobSettings:
    wedge: float
    inner_radius: float
    outer_radius: float
    collapse_degrees: float


@dataclass(frozen=True, slots=True)
class _Blob:
    color: QColor
    loops: list[Loop]
    contacts: list[Point]
    description: str


_TITLE: Final = "blobinator"
_BOX_COUNT: Final = 4
_SHRINK: Final = 0.85
_THETA_STEPS: Final = 8
_THETA_SPAN: Final = math.pi / 2
_T_STEPS: Final = 16
_NIBBLE_LEVELS: Final = 15
_PATH_SCALE: Final = 100.0
_ARC_EDGE_FACTOR: Final = 0.5
_NORMAL_SPAN: Final = 3
_SEED_LENGTH: Final = 12
_DEFAULT_SETTINGS: Final = _BlobSettings(wedge=0.25, inner_radius=0.15, outer_radius=0.0, collapse_degrees=15.0)
_DARK: Final = "#1d2623"
_LIGHT: Final = "#effcf8"
_TEXT: Final = "#e8f5f1"
_CONTACT: Final = "#ffffff"
_SMALL_SIZES: Final = (16, 20, 24, 32, 48, 64)
_FIT_FRACTION: Final = 0.8
_CANVAS_WIDTH: Final = 900
_CANVAS_HEIGHT: Final = 620
_LARGE_RECT: Final = QRectF(20, 20, 360, 360)
_STAGE_CELL: Final = 120
_STAGE_LEFT: Final = 400
_SMALL_TOP: Final = 430
_SMALL_GAP: Final = 16


def main() -> int:
    parser = argparse.ArgumentParser(description="Explore client blob info icons. Space picks a new random seed.")
    parser.add_argument("--grab", type=Path, metavar="PNG", help="render the window once to PNG and exit")
    grab: Path | None = parser.parse_args().grab
    app = QApplication(sys.argv[:1])
    window = BlobinatorWindow()
    space_filter = _SpaceFilter(window)
    app.installEventFilter(space_filter)
    if grab is not None:
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        window.show()
        app.processEvents()
        return 0 if window.grab().save(str(grab)) else 1
    window.show()
    return app.exec()


def build_blob(seed: str, settings: _BlobSettings) -> _Blob:
    digest = hashlib.sha256(seed.encode()).digest()
    chunks = [_read_box_chunk(byte) for byte in digest[2 : 2 + _BOX_COUNT]]
    boxes = [_PlacedBox(chunks[0].kind, 0.0, 0.0, _read_theta(chunks[0].theta), 1.0)]
    loops: list[Loop] = []
    contacts: list[Point] = []
    for index, chunk in enumerate(chunks[1:], start=1):
        loop = _build_blob_outline(boxes, settings)
        loops.append(loop)
        contact, normal = _walk_outline(loop, chunk.t / _T_STEPS)
        boxes.append(_place_wedged_box(chunk, contact, normal, _SHRINK**index, settings.wedge))
        contacts.append(contact)
    final = _build_blob_outline(boxes, settings)
    if settings.collapse_degrees > 0:
        min_edge = max(settings.inner_radius, settings.outer_radius) * _ARC_EDGE_FACTOR
        final = _collapse_shallow_corners(final, settings.collapse_degrees, min_edge)
    loops.append(final)
    return _Blob(_derive_blob_color(digest), loops, contacts, "  ·  ".join(map(_describe_box_chunk, chunks)))


def _derive_blob_color(digest: bytes) -> QColor:
    hue = digest[0] / 256
    value = VALUE_MIN + (digest[1] >> 4) / _NIBBLE_LEVELS * (VALUE_MAX - VALUE_MIN)
    saturation = SATURATION_MIN + (digest[1] & 0xF) / _NIBBLE_LEVELS * (SATURATION_MAX - SATURATION_MIN)
    red, green, blue = colorsys.hsv_to_rgb(hue, saturation, value)
    return QColor.fromRgbF(red, green, blue)


def _read_box_chunk(byte: int) -> _BoxChunk:
    return _BoxChunk(_BoxKind.RECT if byte >> 7 else _BoxKind.SQUARE, byte >> 3 & 0xF, byte & 0b111)


def _read_theta(bits: int) -> float:
    return (bits / _THETA_STEPS - 0.5) * _THETA_SPAN


def _describe_box_chunk(chunk: _BoxChunk) -> str:
    return f"{chunk.kind.name.lower()} t{chunk.t} θ{math.degrees(_read_theta(chunk.theta)):+.0f}°"


def _place_wedged_box(chunk: _BoxChunk, contact: Point, normal: Point, size: float, wedge: float) -> _PlacedBox:
    tilt = _read_theta(chunk.theta)
    half_width, half_height = chunk.kind.value
    support = (abs(half_width * math.sin(tilt)) + abs(half_height * math.cos(tilt))) * size
    offset = support - wedge * 2 * support
    angle = math.atan2(normal[1], normal[0]) - math.pi / 2 + tilt
    return _PlacedBox(chunk.kind, contact[0] + normal[0] * offset, contact[1] + normal[1] * offset, angle, size)


def _build_blob_outline(boxes: list[_PlacedBox], settings: _BlobSettings) -> Loop:
    path = QPainterPath()
    for box in boxes:
        path = path.united(_build_box_path(box))
    if settings.inner_radius > 0:
        path = path.united(_build_stroke_band(path, settings.inner_radius)).simplified()
        path = path.subtracted(_build_stroke_band(path, settings.inner_radius)).simplified()
    if settings.outer_radius > 0:
        path = path.subtracted(_build_stroke_band(path, settings.outer_radius)).simplified()
        path = path.united(_build_stroke_band(path, settings.outer_radius)).simplified()
    polygons = [_read_polygon_points(polygon) for polygon in path.toFillPolygons()]
    loop = max(polygons, key=lambda polygon: abs(_measure_signed_area(polygon)))
    if loop[0] == loop[-1]:
        loop = loop[:-1]
    return loop if _measure_signed_area(loop) > 0 else loop[::-1]


def _read_polygon_points(polygon: QPolygonF) -> Loop:
    return [(polygon.at(index).x() / _PATH_SCALE, polygon.at(index).y() / _PATH_SCALE) for index in range(polygon.count())]


def _build_box_path(box: _PlacedBox) -> QPainterPath:
    half_width, half_height = box.kind.value
    cosine, sine = math.cos(box.angle), math.sin(box.angle)
    corners = ((-half_width, -half_height), (half_width, -half_height), (half_width, half_height), (-half_width, half_height))
    points = [
        QPointF((box.x + (x * cosine - y * sine) * box.size) * _PATH_SCALE, (box.y + (x * sine + y * cosine) * box.size) * _PATH_SCALE)
        for x, y in corners
    ]
    path = QPainterPath()
    path.addPolygon(QPolygonF(points))
    path.closeSubpath()
    return path


def _build_stroke_band(path: QPainterPath, radius: float) -> QPainterPath:
    stroker = QPainterPathStroker()
    stroker.setWidth(2 * radius * _PATH_SCALE)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    stroker.setCapStyle(Qt.PenCapStyle.RoundCap)
    return stroker.createStroke(path)


def _measure_signed_area(loop: Loop) -> float:
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(loop, loop[1:] + loop[:1], strict=True)) / 2


def _walk_outline(loop: Loop, fraction: float) -> tuple[Point, Point]:
    start = max(range(len(loop)), key=lambda index: (loop[index][0], -loop[index][1]))
    loop = loop[start:] + loop[:start]
    lengths = [math.dist(a, b) for a, b in zip(loop, loop[1:] + loop[:1], strict=True)]
    remaining = fraction * sum(lengths)
    index = 0
    while index < len(lengths) - 1 and remaining > lengths[index]:
        remaining -= lengths[index]
        index += 1
    a, b = loop[index], loop[(index + 1) % len(loop)]
    t = remaining / lengths[index] if lengths[index] else 0.0
    before, after = loop[(index - _NORMAL_SPAN) % len(loop)], loop[(index + 1 + _NORMAL_SPAN) % len(loop)]
    tangent_x, tangent_y = after[0] - before[0], after[1] - before[1]
    norm = math.hypot(tangent_x, tangent_y) or 1.0
    return (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), (tangent_y / norm, -tangent_x / norm)


def _collapse_shallow_corners(loop: Loop, max_turn_degrees: float, min_edge: float) -> Loop:
    limit = math.radians(max_turn_degrees)
    points = list(loop)
    while len(points) > 3 and (index := _find_shallow_corner(points, limit, min_edge)) is not None:
        del points[index]
    return points


def _find_shallow_corner(points: Loop, limit: float, min_edge: float) -> int | None:
    for index in range(len(points)):
        a, b, c = points[index - 1], points[index], points[(index + 1) % len(points)]
        ux, uy, vx, vy = b[0] - a[0], b[1] - a[1], c[0] - b[0], c[1] - b[1]
        is_long = math.hypot(ux, uy) >= min_edge and math.hypot(vx, vy) >= min_edge
        if is_long and abs(math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)) < limit:
            return index
    return None


def _fit_loop(loop: Loop, rect: QRectF, frame: Loop) -> tuple[QPolygonF, QPointF, float]:
    xs, ys = [point[0] for point in frame], [point[1] for point in frame]
    scale = rect.width() * _FIT_FRACTION / max(max(xs) - min(xs), max(ys) - min(ys))
    origin = QPointF(rect.center().x() - (max(xs) + min(xs)) / 2 * scale, rect.center().y() + (max(ys) + min(ys)) / 2 * scale)
    return QPolygonF([QPointF(origin.x() + x * scale, origin.y() - y * scale) for x, y in loop]), origin, scale


def _fill_polygon(painter: QPainter, polygon: QPolygonF, color: QColor) -> None:
    path = QPainterPath()
    path.addPolygon(polygon)
    path.closeSubpath()
    painter.fillPath(path, color)


class _BlobCanvas(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.blob: _Blob | None = None
        self.setMinimumSize(_CANVAS_WIDTH, _CANVAS_HEIGHT)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(_DARK))
        if self.blob is not None:
            self._paint_large_blob(painter, self.blob)
            self._paint_blob_stages(painter, self.blob)
            self._paint_small_blobs(painter, self.blob)
        painter.end()

    def _paint_large_blob(self, painter: QPainter, blob: _Blob) -> None:
        final = blob.loops[-1]
        _fill_polygon(painter, _fit_loop(final, _LARGE_RECT, final)[0], blob.color)
        painter.setPen(QColor(_TEXT))
        painter.drawText(QRectF(_LARGE_RECT.left(), _LARGE_RECT.bottom() + 5, _CANVAS_WIDTH, 24), Qt.AlignmentFlag.AlignLeft, blob.description)

    def _paint_blob_stages(self, painter: QPainter, blob: _Blob) -> None:
        for index, loop in enumerate(blob.loops):
            rect = QRectF(_STAGE_LEFT + index * _STAGE_CELL, _LARGE_RECT.top(), _STAGE_CELL, _STAGE_CELL)
            polygon, origin, scale = _fit_loop(loop, rect, blob.loops[-1])
            _fill_polygon(painter, polygon, blob.color)
            if index < len(blob.contacts):
                x, y = blob.contacts[index]
                painter.setPen(QPen(QColor(_CONTACT), 2))
                painter.drawEllipse(QPointF(origin.x() + x * scale, origin.y() - y * scale), 3, 3)

    def _paint_small_blobs(self, painter: QPainter, blob: _Blob) -> None:
        left = _LARGE_RECT.left()
        height = max(_SMALL_SIZES) + 2 * _SMALL_GAP
        width = sum(size + _SMALL_GAP for size in _SMALL_SIZES) + _SMALL_GAP
        for background in (_DARK, _LIGHT):
            painter.fillRect(QRectF(left, _SMALL_TOP, width, height), QColor(background))
            x = left + _SMALL_GAP
            for size in _SMALL_SIZES:
                rect = QRectF(x, _SMALL_TOP + (height - size) / 2, size, size)
                _fill_polygon(painter, _fit_loop(blob.loops[-1], rect, blob.loops[-1])[0], blob.color)
                x += size + _SMALL_GAP
            left += width + 2 * _SMALL_GAP


class BlobinatorWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(_TITLE)
        self._seed = QLineEdit()
        self._wedge = _build_spin_box(_DEFAULT_SETTINGS.wedge * 100, 0, 100, 5, " %")
        self._inner = _build_spin_box(_DEFAULT_SETTINGS.inner_radius, 0, 0.6, 0.02, "")
        self._outer = _build_spin_box(_DEFAULT_SETTINGS.outer_radius, 0, 0.6, 0.02, "")
        self._collapse = _build_spin_box(_DEFAULT_SETTINGS.collapse_degrees, 0, 45, 1, " °")
        self._canvas = _BlobCanvas()
        controls = QHBoxLayout()
        inputs = (
            ("seed", self._seed),
            ("wedge", self._wedge),
            ("inner radius", self._inner),
            ("outer radius", self._outer),
            ("collapse turns <", self._collapse),
        )
        for label, widget in inputs:
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)
        controls.addStretch(1)
        controls.addWidget(QLabel("space: new seed"))
        layout = QVBoxLayout(self)
        layout.addLayout(controls)
        layout.addWidget(self._canvas, 1)
        self._seed.editingFinished.connect(self.show_blob)
        for spin_box in (self._wedge, self._inner, self._outer, self._collapse):
            spin_box.valueChanged.connect(self.show_blob)
        self.randomize_blob_seed()

    def randomize_blob_seed(self) -> None:
        self._seed.setText("".join(random.choices(string.ascii_letters, k=_SEED_LENGTH)))  # noqa: S311
        self.show_blob()

    def show_blob(self) -> None:
        settings = _BlobSettings(self._wedge.value() / 100, self._inner.value(), self._outer.value(), self._collapse.value())
        self._canvas.blob = build_blob(self._seed.text(), settings)
        self._canvas.update()


def _build_spin_box(value: float, minimum: float, maximum: float, step: float, suffix: str) -> QDoubleSpinBox:
    spin_box = QDoubleSpinBox()
    spin_box.setDecimals(2)
    spin_box.setRange(minimum, maximum)
    spin_box.setSingleStep(step)
    spin_box.setSuffix(suffix)
    spin_box.setValue(value)
    return spin_box


class _SpaceFilter(QObject):
    def __init__(self, window: BlobinatorWindow) -> None:
        super().__init__()
        self._window = window

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if isinstance(event, QKeyEvent) and event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_Space and not event.isAutoRepeat():
            self._window.randomize_blob_seed()
            return True
        return False


if __name__ == "__main__":
    sys.exit(main())
