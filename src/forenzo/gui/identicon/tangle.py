import cmath
import colorsys
import hashlib
import math
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Final, override

import numpy as np
import numpy.typing as npt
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
type FloatArray = npt.NDArray[np.floating[Any]]
type ComplexArray = npt.NDArray[np.complexfloating[Any, Any]]


@dataclass(frozen=True, slots=True)
class TangleFields:
    triple: Triple
    hue_steps: tuple[int, int]
    weight_steps: tuple[int, int]
    phase_step: int


@dataclass(frozen=True, slots=True)
class _CurveTerms:
    frequencies: FloatArray
    amplitudes: FloatArray
    phases: FloatArray


@dataclass(frozen=True, slots=True)
class _TangleCurve:
    terms: _CurveTerms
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
    ramp = _build_color_ramp(_read_hue(fields.hue_steps[0]), _read_hue(fields.hue_steps[1]), shade)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    # NOTE: painter's algorithm by depth; the ramp index rises with depth, so one merged path per ramp colour drawn in ramp order
    # still puts deeper strands underneath, and strands within one path share a colour so their order can't show.
    for color, path in zip(ramp, _build_depth_paths(_build_tangle_curve(fields), len(ramp)), strict=True):
        pen = QPen(color, stroke)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawPath(path)


def measure_triple_symmetry(triple: Triple) -> int:
    return math.gcd(triple[1] - triple[0], triple[2] - triple[0])


def _read_hue(step: int) -> float:
    return step / TANGLE_HUE_LEVELS * 360


def _build_tangle_curve(fields: TangleFields) -> _TangleCurve:
    terms = _build_curve_terms(fields.triple, fields.weight_steps, fields.phase_step)
    raw = _evaluate_curve_points(terms, np.arange(TANGLE_SAMPLES) / TANGLE_SAMPLES * math.tau)
    center = complex(raw.mean())
    rotation = _measure_principal_rotation(raw - center)
    points = (raw - center) * rotation
    middle = complex((points.real.min() + points.real.max()) / 2, (points.imag.min() + points.imag.max()) / 2)
    return _TangleCurve(terms, center, rotation, middle, TANGLE_FIT_FRACTION / float(max(np.ptp(points.real), np.ptp(points.imag))))


def _build_curve_terms(triple: Triple, weight_steps: tuple[int, int], phase_step: int) -> _CurveTerms:
    first, second, third = sorted(triple, key=lambda frequency: (abs(frequency), frequency))
    frequencies = np.array((first, second, third), dtype=np.float64)
    weights = np.array((1.0, _read_weight(weight_steps[0]), _read_weight(weight_steps[1])))
    invariant = (phase_step + 0.5) / TANGLE_PHASE_STEPS * math.pi * measure_triple_symmetry(triple)
    return _CurveTerms(frequencies, weights / np.abs(frequencies), np.array((0.0, 0.0, invariant / (first - second))))


def _read_weight(step: int) -> float:
    low, high = TANGLE_WEIGHT_RANGE
    return low * (high / low) ** (step / (TANGLE_WEIGHT_LEVELS - 1))


def _evaluate_curve_points(terms: _CurveTerms, t: FloatArray) -> ComplexArray:
    return np.asarray((terms.amplitudes * np.exp(1j * (np.outer(t, terms.frequencies) + terms.phases))).sum(axis=1), dtype=np.complex128)


def _evaluate_curve_velocities(terms: _CurveTerms, t: FloatArray) -> ComplexArray:
    return (1j * terms.frequencies * terms.amplitudes * np.exp(1j * (np.outer(t, terms.frequencies) + terms.phases))).sum(axis=1)


def _measure_principal_rotation(points: ComplexArray) -> complex:
    moment = complex((points * points).sum())
    return cmath.exp(-0.5j * cmath.phase(moment)) if abs(moment) > TANGLE_MOMENT_EPSILON else 1 + 0j


def _build_color_ramp(first_hue: float, second_hue: float, shade: float) -> tuple[QColor, ...]:
    delta = (second_hue - first_hue + 180) % 360 - 180
    depths = [step / (TANGLE_RAMP_STEPS - 1) for step in range(TANGLE_RAMP_STEPS)]
    return tuple(_build_ramp_color(first_hue + delta * depth, TANGLE_LIGHTNESS + shade * (depth - 0.5)) for depth in depths)


def _build_ramp_color(hue: float, lightness: float) -> QColor:
    red, green, blue = clamp_oklch_to_srgb(Oklch(lightness, TANGLE_CHROMA, hue % 360))
    return QColor.fromRgbF(red, green, blue)


def _build_depth_paths(curve: _TangleCurve, count: int) -> list[QPainterPath]:
    step = math.tau / TANGLE_PIECES
    bounds = np.arange(TANGLE_PIECES + 1) * step
    points = (_evaluate_curve_points(curve.terms, bounds) - curve.center) * curve.rotation
    reaches = _evaluate_curve_velocities(curve.terms, bounds) * curve.rotation * (step / 3)
    starts, ends = _map_curve_points(curve, points[:-1]), _map_curve_points(curve, points[1:])
    start_handles = _map_curve_points(curve, points[:-1] + reaches[:-1])
    end_handles = _map_curve_points(curve, points[1:] - reaches[1:])
    indexes: list[int] = np.rint((1 - np.cos(bounds[:-1] + step / 2)) / 2 * (count - 1)).astype(np.int64).tolist()
    paths = [QPainterPath() for _ in range(count)]
    for index, start, start_handle, end_handle, end in zip(indexes, starts, start_handles, end_handles, ends, strict=True):
        paths[index].moveTo(start)
        paths[index].cubicTo(start_handle, end_handle, end)
    return paths


def _map_curve_points(curve: _TangleCurve, points: ComplexArray) -> list[QPointF]:
    offsets = (points - curve.middle) * curve.scale
    xs: list[float] = (0.5 + offsets.real).tolist()
    ys: list[float] = (0.5 - offsets.imag).tolist()
    return [QPointF(x, y) for x, y in zip(xs, ys, strict=True)]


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
