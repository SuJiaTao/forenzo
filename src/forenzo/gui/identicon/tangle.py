import cmath
import colorsys
import hashlib
import math
from dataclasses import dataclass
from itertools import combinations
from typing import Final, override

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen

from forenzo.gui.color.model import HsvColor, Oklch
from forenzo.gui.color.oklch import clamp_oklch_to_srgb
from forenzo.gui.identicon.constants import (
    TANGLE_CHROMA,
    TANGLE_FIELD_BYTES,
    TANGLE_FIELD_WIDTHS,
    TANGLE_FIT_FRACTION,
    TANGLE_HUE_LEVELS,
    TANGLE_LIGHTNESS,
    TANGLE_MAX_FREQUENCY,
    TANGLE_MOMENT_EPSILON,
    TANGLE_PHASE_STEPS,
    TANGLE_PIECES,
    TANGLE_RAMP_STEPS,
    TANGLE_SAMPLES,
    TANGLE_SHADE,
    TANGLE_STROKE,
    TANGLE_TRIPLE_COUNT,
    TANGLE_WEIGHT_LEVELS,
    TANGLE_WEIGHT_RANGE,
)
from forenzo.gui.identicon.paint import convert_hsv_color
from forenzo.gui.identicon.style import IdenticonStyle

type Triple = tuple[int, int, int]


@dataclass(frozen=True, slots=True)
class TangleFields:
    triple: Triple
    hue_steps: tuple[int, int]
    weight_steps: tuple[int, int]
    phase_step: int


@dataclass(frozen=True, slots=True)
class _Term:
    frequency: int
    amplitude: float
    phase: float


@dataclass(frozen=True, slots=True)
class _TangleCurve:
    terms: tuple[_Term, ...]
    center: complex
    rotation: complex
    middle: complex
    scale: float


class TangleIdenticonStyle(IdenticonStyle):
    @override
    def derive_identicon_base(self, seed: bytes) -> HsvColor:
        red, green, blue = clamp_oklch_to_srgb(Oklch(TANGLE_LIGHTNESS, TANGLE_CHROMA, _read_hue(read_tangle_fields(seed).hue_steps[0])))
        return HsvColor(*colorsys.rgb_to_hsv(red, green, blue))

    @override
    def paint_identicon(self, painter: QPainter, seed: bytes) -> None:
        painter.fillRect(QRectF(0, 0, 1, 1), convert_hsv_color(None))
        paint_tangle_curve(painter, seed, TANGLE_STROKE, TANGLE_SHADE)


def read_tangle_fields(seed: bytes) -> TangleFields:
    bits = int.from_bytes(hashlib.sha256(seed).digest()[:TANGLE_FIELD_BYTES])
    remaining = TANGLE_FIELD_BYTES * 8
    values: list[int] = []
    for width in TANGLE_FIELD_WIDTHS:
        remaining -= width
        values.append(bits >> remaining & (1 << width) - 1)
    triple, first_hue, second_hue, second_weight, third_weight, phase = values
    return TangleFields(_TRIPLES[triple], (first_hue, second_hue), (second_weight, third_weight), phase)


def paint_tangle_curve(painter: QPainter, seed: bytes, stroke: float, shade: float) -> None:
    fields = read_tangle_fields(seed)
    curve = _build_tangle_curve(fields)
    ramp = _build_color_ramp(_read_hue(fields.hue_steps[0]), _read_hue(fields.hue_steps[1]), shade)
    step = math.tau / TANGLE_PIECES
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # NOTE: painter's algorithm on short pieces sorted by depth; deeper pieces draw first, so at a crossing the shallower strand wins.
    for first in sorted((index * step for index in range(TANGLE_PIECES)), key=lambda t: _read_curve_depth(t + step / 2)):
        depth = _read_curve_depth(first + step / 2)
        pen = QPen(ramp[round(depth * (len(ramp) - 1))], stroke)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawPath(_build_curve_piece(curve, first, first + step))


def measure_triple_symmetry(triple: Triple) -> int:
    return math.gcd(triple[1] - triple[0], triple[2] - triple[0])


def _read_hue(step: int) -> float:
    return step / TANGLE_HUE_LEVELS * 360


def _build_tangle_curve(fields: TangleFields) -> _TangleCurve:
    terms = _build_curve_terms(fields.triple, fields.weight_steps, fields.phase_step)
    raw = [_evaluate_curve_point(terms, index / TANGLE_SAMPLES * math.tau) for index in range(TANGLE_SAMPLES)]
    center = sum(raw, 0j) / TANGLE_SAMPLES
    rotation = _measure_principal_rotation([point - center for point in raw])
    points = [(point - center) * rotation for point in raw]
    left, right = min(p.real for p in points), max(p.real for p in points)
    top, bottom = min(p.imag for p in points), max(p.imag for p in points)
    middle = complex((left + right) / 2, (top + bottom) / 2)
    return _TangleCurve(terms, center, rotation, middle, TANGLE_FIT_FRACTION / max(right - left, bottom - top))


def _build_curve_terms(triple: Triple, weight_steps: tuple[int, int], phase_step: int) -> tuple[_Term, ...]:
    first, second, third = sorted(triple, key=lambda frequency: (abs(frequency), frequency))
    weights = (1.0, _read_weight(weight_steps[0]), _read_weight(weight_steps[1]))
    invariant = (phase_step + 0.5) / TANGLE_PHASE_STEPS * math.pi * measure_triple_symmetry(triple)
    phases = (0.0, 0.0, invariant / (first - second))
    frequencies = (first, second, third)
    return tuple(_Term(k, weight / abs(k), phase) for k, weight, phase in zip(frequencies, weights, phases, strict=True))


def _read_weight(step: int) -> float:
    low, high = TANGLE_WEIGHT_RANGE
    return low * (high / low) ** (step / (TANGLE_WEIGHT_LEVELS - 1))


def _evaluate_curve_point(terms: tuple[_Term, ...], t: float) -> complex:
    return sum((term.amplitude * cmath.exp(1j * (term.frequency * t + term.phase)) for term in terms), 0j)


def _evaluate_curve_velocity(terms: tuple[_Term, ...], t: float) -> complex:
    return sum((1j * term.frequency * term.amplitude * cmath.exp(1j * (term.frequency * t + term.phase)) for term in terms), 0j)


def _measure_principal_rotation(points: list[complex]) -> complex:
    moment = sum((point * point for point in points), 0j)
    return cmath.exp(-0.5j * cmath.phase(moment)) if abs(moment) > TANGLE_MOMENT_EPSILON else 1 + 0j


def _build_color_ramp(first_hue: float, second_hue: float, shade: float) -> tuple[QColor, ...]:
    delta = (second_hue - first_hue + 180) % 360 - 180
    depths = [step / (TANGLE_RAMP_STEPS - 1) for step in range(TANGLE_RAMP_STEPS)]
    return tuple(_build_ramp_color(first_hue + delta * depth, TANGLE_LIGHTNESS + shade * (depth - 0.5)) for depth in depths)


def _build_ramp_color(hue: float, lightness: float) -> QColor:
    red, green, blue = clamp_oklch_to_srgb(Oklch(lightness, TANGLE_CHROMA, hue % 360))
    return QColor.fromRgbF(red, green, blue)


def _read_curve_depth(t: float) -> float:
    return (1 - math.cos(t)) / 2


def _build_curve_piece(curve: _TangleCurve, first: float, second: float) -> QPainterPath:
    start = (_evaluate_curve_point(curve.terms, first) - curve.center) * curve.rotation
    end = (_evaluate_curve_point(curve.terms, second) - curve.center) * curve.rotation
    reach = (second - first) / 3
    start_handle = start + _evaluate_curve_velocity(curve.terms, first) * curve.rotation * reach
    end_handle = end - _evaluate_curve_velocity(curve.terms, second) * curve.rotation * reach
    path = QPainterPath(_map_curve_point(curve, start))
    path.cubicTo(_map_curve_point(curve, start_handle), _map_curve_point(curve, end_handle), _map_curve_point(curve, end))
    return path


def _map_curve_point(curve: _TangleCurve, point: complex) -> QPointF:
    offset = (point - curve.middle) * curve.scale
    return QPointF(0.5 + offset.real, 0.5 - offset.imag)


def _build_triple_table() -> tuple[Triple, ...]:
    frequencies = [k for k in range(-TANGLE_MAX_FREQUENCY, TANGLE_MAX_FREQUENCY + 1) if k != 0]
    candidates: list[Triple] = [
        triple
        for triple in combinations(frequencies, 3)
        if math.gcd(*triple) == 1 and triple <= tuple(sorted(-k for k in triple)) and not any(-k in triple for k in triple)
    ]
    candidates.sort(key=lambda triple: (max(map(abs, triple)), sum(map(abs, triple)), triple))
    return tuple(candidates[:TANGLE_TRIPLE_COUNT])


# NOTE: derived by rule (|k| <= 7, gcd 1, one of each ± mirror, no k / -k pair, simplest 128); never change the rule once icons ship.
_TRIPLES: Final = _build_triple_table()
TANGLE_IDENTICON_STYLE: Final = TangleIdenticonStyle()
