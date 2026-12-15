import argparse
import cmath
import hashlib
import math
import random
import string
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from typing import Final, override

from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPainterPath, QPaintEvent, QPen
from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from forenzo.gui.color.model import Oklch
from forenzo.gui.color.oklch import clamp_oklch_to_srgb

type Triple = tuple[int, int, int]
type Bounds = tuple[float, float, float, float]


@dataclass(frozen=True, slots=True)
class _Term:
    frequency: int
    amplitude: float
    phase: float


@dataclass(frozen=True, slots=True)
class _TangleSettings:
    stroke: float
    shade: float


@dataclass(frozen=True, slots=True)
class _TangleFields:
    triple: Triple
    hue_steps: tuple[int, int]
    weight_steps: tuple[int, int]
    phase_step: int


@dataclass(frozen=True, slots=True)
class _Tangle:
    terms: tuple[_Term, ...]
    center: complex
    rotation: complex
    bounds: Bounds
    ramp: tuple[QColor, ...]
    seed: str
    description: str


@dataclass(frozen=True, slots=True)
class _Frame:
    origin: complex
    middle: complex
    scale: float


_TITLE: Final = "tangler"
_MAX_FREQUENCY: Final = 7
_FIELD_BYTES: Final = 4
_FIELD_WIDTHS: Final = (7, 5, 5, 3, 3, 3)
_TRIPLE_COUNT: Final = 128
_HUE_LEVELS: Final = 32
_WEIGHT_LEVELS: Final = 8
_PHASE_STEPS: Final = 8
_WEIGHT_MIN: Final = 0.4
_WEIGHT_MAX: Final = 2.5
_SAMPLES: Final = 240
_MOMENT_EPSILON: Final = 1e-12
_PIECES: Final = 96
_RAMP_STEPS: Final = 64
_LIGHTNESS: Final = 0.7
_CHROMA: Final = 0.15
_FIT_FRACTION: Final = 0.8
_MIN_STROKE: Final = 1.0
_DEFAULT_SETTINGS: Final = _TangleSettings(stroke=0.07, shade=0.16)
_DARK: Final = "#1d2623"
_LIGHT: Final = "#effcf8"
_TEXT: Final = "#e8f5f1"
_SMALL_SIZES: Final = (16, 20, 24, 32, 48, 64)
_CANVAS_WIDTH: Final = 900
_CANVAS_HEIGHT: Final = 660
_LARGE_RECT: Final = QRectF(20, 20, 360, 360)
_TEXT_HEIGHT: Final = 24
_GALLERY_LEFT: Final = 400
_GALLERY_CELL: Final = 120
_GALLERY_ROW: Final = 140
_GALLERY_COLUMNS: Final = 4
_GALLERY_COUNT: Final = 12
_GALLERY_PADDING: Final = 15
_SMALL_TOP: Final = 470
_SMALL_GAP: Final = 16
_SEED_LENGTH: Final = 12
_HELP: Final = "space: new seed"


def main() -> int:
    parser = argparse.ArgumentParser(description="Explore three-term Fourier tangle icons. Space picks a new random seed.")
    parser.add_argument("--grab", type=Path, metavar="PNG", help="render the window once to PNG and exit")
    grab: Path | None = parser.parse_args().grab
    app = QApplication(sys.argv[:1])
    window = TanglerWindow()
    key_filter = _KeyFilter(window)
    app.installEventFilter(key_filter)
    if grab is not None:
        window.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        window.show()
        app.processEvents()
        return 0 if window.grab().save(str(grab)) else 1
    window.show()
    return app.exec()


def _read_tangle_fields(seed: str) -> _TangleFields:
    bits = int.from_bytes(hashlib.sha256(seed.encode()).digest()[:_FIELD_BYTES])
    remaining = _FIELD_BYTES * 8
    values: list[int] = []
    for width in _FIELD_WIDTHS:
        remaining -= width
        values.append(bits >> remaining & (1 << width) - 1)
    triple, first_hue, second_hue, second_weight, third_weight, phase = values
    return _TangleFields(_TRIPLES[triple], (first_hue, second_hue), (second_weight, third_weight), phase)


def build_tangle(seed: str, settings: _TangleSettings) -> _Tangle:
    fields = _read_tangle_fields(seed)
    terms = _build_curve_terms(fields.triple, fields.weight_steps, fields.phase_step)
    raw = [_evaluate_curve_point(terms, index / _SAMPLES * math.tau) for index in range(_SAMPLES)]
    center = sum(raw, 0j) / _SAMPLES
    rotation = _measure_principal_rotation([point - center for point in raw])
    points = [(point - center) * rotation for point in raw]
    bounds = (min(p.real for p in points), min(p.imag for p in points), max(p.real for p in points), max(p.imag for p in points))
    hues = [step / _HUE_LEVELS * 360 for step in fields.hue_steps]
    weights = " ".join(f"{_read_weight(step):.2f}" for step in fields.weight_steps)
    return _Tangle(
        terms=terms,
        center=center,
        rotation=rotation,
        bounds=bounds,
        ramp=_build_color_ramp(hues[0], hues[1], settings.shade),
        seed=seed,
        description=f"k {_format_triple(fields.triple)}  hues {fields.hue_steps}  w {weights}  Φ{fields.phase_step}",
    )


def _build_curve_terms(triple: Triple, weight_steps: tuple[int, int], phase_step: int) -> tuple[_Term, ...]:
    first, second, third = sorted(triple, key=lambda frequency: (abs(frequency), frequency))
    weights = (1.0, _read_weight(weight_steps[0]), _read_weight(weight_steps[1]))
    invariant = (phase_step + 0.5) / _PHASE_STEPS * math.pi * _measure_triple_symmetry(triple)
    phases = (0.0, 0.0, invariant / (first - second))
    frequencies = (first, second, third)
    return tuple(_Term(k, weight / abs(k), phase) for k, weight, phase in zip(frequencies, weights, phases, strict=True))


def _read_weight(step: int) -> float:
    return _WEIGHT_MIN * (_WEIGHT_MAX / _WEIGHT_MIN) ** (step / (_WEIGHT_LEVELS - 1))


def _evaluate_curve_point(terms: tuple[_Term, ...], t: float) -> complex:
    return sum((term.amplitude * cmath.exp(1j * (term.frequency * t + term.phase)) for term in terms), 0j)


def _evaluate_curve_velocity(terms: tuple[_Term, ...], t: float) -> complex:
    return sum((1j * term.frequency * term.amplitude * cmath.exp(1j * (term.frequency * t + term.phase)) for term in terms), 0j)


def _measure_principal_rotation(points: list[complex]) -> complex:
    moment = sum((point * point for point in points), 0j)
    return cmath.exp(-0.5j * cmath.phase(moment)) if abs(moment) > _MOMENT_EPSILON else 1 + 0j


def _build_color_ramp(first_hue: float, second_hue: float, shade: float) -> tuple[QColor, ...]:
    delta = (second_hue - first_hue + 180) % 360 - 180
    return tuple(_build_ramp_color(first_hue + delta * depth, _LIGHTNESS + shade * (depth - 0.5)) for depth in _list_ramp_depths())


def _list_ramp_depths() -> list[float]:
    return [step / (_RAMP_STEPS - 1) for step in range(_RAMP_STEPS)]


def _build_ramp_color(hue: float, lightness: float) -> QColor:
    red, green, blue = clamp_oklch_to_srgb(Oklch(lightness, _CHROMA, hue % 360))
    return QColor.fromRgbF(red, green, blue)


def _read_curve_depth(t: float) -> float:
    return (1 - math.cos(t)) / 2


def _measure_triple_symmetry(triple: Triple) -> int:
    return math.gcd(triple[1] - triple[0], triple[2] - triple[0])


def _format_triple(triple: Triple) -> str:
    return f"{triple}  m{_measure_triple_symmetry(triple)}"


def _build_triple_table() -> tuple[Triple, ...]:
    frequencies = [k for k in range(-_MAX_FREQUENCY, _MAX_FREQUENCY + 1) if k != 0]
    candidates: list[Triple] = [
        triple
        for triple in combinations(frequencies, 3)
        if math.gcd(*triple) == 1 and triple <= tuple(sorted(-k for k in triple)) and not any(-k in triple for k in triple)
    ]
    candidates.sort(key=lambda triple: (max(map(abs, triple)), sum(map(abs, triple)), triple))
    return tuple(candidates[:_TRIPLE_COUNT])


# NOTE: derived by rule (|k| <= 7, gcd 1, one of each ± mirror, no k / -k pair, simplest 128); never change the rule once icons ship.
_TRIPLES: Final = _build_triple_table()


def _paint_tangle(painter: QPainter, tangle: _Tangle, rect: QRectF, settings: _TangleSettings) -> None:
    left, top, right, bottom = tangle.bounds
    frame = _Frame(
        complex(rect.center().x(), rect.center().y()),
        complex((left + right) / 2, (top + bottom) / 2),
        rect.width() * _FIT_FRACTION / max(right - left, bottom - top),
    )
    stroke = max(settings.stroke * rect.width(), _MIN_STROKE)
    step = math.tau / _PIECES
    # NOTE: painter's algorithm on short pieces sorted by depth; deeper pieces draw first, so at a crossing the shallower strand wins.
    for first in sorted((index * step for index in range(_PIECES)), key=lambda t: _read_curve_depth(t + step / 2)):
        depth = _read_curve_depth(first + step / 2)
        pen = QPen(tangle.ramp[round(depth * (len(tangle.ramp) - 1))], stroke)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawPath(_build_curve_piece(tangle, frame, first, first + step))


def _build_curve_piece(tangle: _Tangle, frame: _Frame, first: float, second: float) -> QPainterPath:
    start = (_evaluate_curve_point(tangle.terms, first) - tangle.center) * tangle.rotation
    end = (_evaluate_curve_point(tangle.terms, second) - tangle.center) * tangle.rotation
    reach = (second - first) / 3
    start_handle = start + _evaluate_curve_velocity(tangle.terms, first) * tangle.rotation * reach
    end_handle = end - _evaluate_curve_velocity(tangle.terms, second) * tangle.rotation * reach
    path = QPainterPath(_map_frame_point(frame, start))
    path.cubicTo(_map_frame_point(frame, start_handle), _map_frame_point(frame, end_handle), _map_frame_point(frame, end))
    return path


def _map_frame_point(frame: _Frame, point: complex) -> QPointF:
    offset = (point - frame.middle) * frame.scale
    return QPointF(frame.origin.real + offset.real, frame.origin.imag - offset.imag)


class _TangleCanvas(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.tangles: list[_Tangle] = []
        self.settings = _DEFAULT_SETTINGS
        self.setMinimumSize(_CANVAS_WIDTH, _CANVAS_HEIGHT)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(_DARK))
        if self.tangles:
            self._paint_large_tangle(painter, self.tangles[0])
            self._paint_tangle_gallery(painter, self.tangles[1:])
            self._paint_small_tangles(painter, self.tangles[0])
        painter.end()

    def _paint_large_tangle(self, painter: QPainter, tangle: _Tangle) -> None:
        _paint_tangle(painter, tangle, _LARGE_RECT, self.settings)
        painter.setPen(QColor(_TEXT))
        painter.drawText(
            QRectF(_LARGE_RECT.left(), _LARGE_RECT.bottom() + 5, _CANVAS_WIDTH, _TEXT_HEIGHT), Qt.AlignmentFlag.AlignLeft, tangle.description
        )

    def _paint_tangle_gallery(self, painter: QPainter, tangles: list[_Tangle]) -> None:
        size = _GALLERY_CELL - 2 * _GALLERY_PADDING
        for index, tangle in enumerate(tangles):
            row, column = divmod(index, _GALLERY_COLUMNS)
            left = _GALLERY_LEFT + column * _GALLERY_CELL
            top = _LARGE_RECT.top() + row * _GALLERY_ROW
            _paint_tangle(painter, tangle, QRectF(left + _GALLERY_PADDING, top + _GALLERY_PADDING, size, size), self.settings)
            painter.setPen(QColor(_TEXT))
            painter.drawText(QRectF(left, top + _GALLERY_CELL, _GALLERY_CELL, _TEXT_HEIGHT), Qt.AlignmentFlag.AlignCenter, tangle.seed)

    def _paint_small_tangles(self, painter: QPainter, tangle: _Tangle) -> None:
        left = _LARGE_RECT.left()
        height = max(_SMALL_SIZES) + 2 * _SMALL_GAP
        width = sum(size + _SMALL_GAP for size in _SMALL_SIZES) + _SMALL_GAP
        for background in (_DARK, _LIGHT):
            painter.fillRect(QRectF(left, _SMALL_TOP, width, height), QColor(background))
            x = left + _SMALL_GAP
            for size in _SMALL_SIZES:
                _paint_tangle(painter, tangle, QRectF(x, _SMALL_TOP + (height - size) / 2, size, size), self.settings)
                x += size + _SMALL_GAP
            left += width + 2 * _SMALL_GAP


class TanglerWindow(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(_TITLE)
        self._seed = QLineEdit()
        self._stroke = _build_spin_box(_DEFAULT_SETTINGS.stroke * 100, 2, 20, 0.5, " %")
        self._shade = _build_spin_box(_DEFAULT_SETTINGS.shade, 0, 0.4, 0.02, "")
        self._canvas = _TangleCanvas()
        controls = QHBoxLayout()
        inputs = (
            ("seed", self._seed),
            ("stroke", self._stroke),
            ("depth shade", self._shade),
        )
        for label, widget in inputs:
            controls.addWidget(QLabel(label))
            controls.addWidget(widget)
        controls.addStretch(1)
        controls.addWidget(QLabel(_HELP))
        layout = QVBoxLayout(self)
        layout.addLayout(controls)
        layout.addWidget(self._canvas, 1)
        self._seed.editingFinished.connect(self.show_tangles)
        for spin_box in (self._stroke, self._shade):
            spin_box.valueChanged.connect(self.show_tangles)
        self.randomize_tangle_seed()

    def randomize_tangle_seed(self) -> None:
        self._seed.setText("".join(random.choices(string.ascii_letters, k=_SEED_LENGTH)))  # noqa: S311
        self.show_tangles()

    def show_tangles(self) -> None:
        settings = _TangleSettings(self._stroke.value() / 100, self._shade.value())
        seed = self._seed.text()
        self._canvas.settings = settings
        self._canvas.tangles = [build_tangle(seed, settings), *(build_tangle(f"{seed}-{index}", settings) for index in range(1, _GALLERY_COUNT + 1))]
        self._canvas.update()


def _build_spin_box(value: float, minimum: float, maximum: float, step: float, suffix: str) -> QDoubleSpinBox:
    spin_box = QDoubleSpinBox()
    spin_box.setDecimals(2)
    spin_box.setRange(minimum, maximum)
    spin_box.setSingleStep(step)
    spin_box.setSuffix(suffix)
    spin_box.setValue(value)
    return spin_box


class _KeyFilter(QObject):
    def __init__(self, window: TanglerWindow) -> None:
        super().__init__()
        self._window = window
        self._actions: Final = {Qt.Key.Key_Space: window.randomize_tangle_seed}

    @override
    def eventFilter(self, watched: QObject, event: QEvent) -> bool:
        if not isinstance(event, QKeyEvent) or event.type() != QEvent.Type.KeyPress or event.isAutoRepeat():
            return False
        action = self._actions.get(Qt.Key(event.key()))
        if action is None:
            return False
        action()
        return True


if __name__ == "__main__":
    sys.exit(main())
