import hashlib
import math
from dataclasses import dataclass
from typing import Final, override

from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainter, QPolygonF

from forenzo.core.shared.model import HsvColor
from forenzo.gui.identicon.constants import (
    HSV_CHANNELS,
    LATTICE_ANGLE_BITS,
    LATTICE_BASE_SATURATION,
    LATTICE_BASE_VALUE,
    LATTICE_FLOW_AMPLITUDES,
    LATTICE_FREQUENCY_BITS,
    LATTICE_HUE_BITS,
    LATTICE_JITTER_COLUMN_STRIDE,
    LATTICE_JITTER_ROW_STRIDE,
    LATTICE_JITTER_SALT,
    LATTICE_JITTER_SCALE,
    LATTICE_PHASE_BITS,
    LATTICE_ROWS,
    LATTICE_SATURATION_BITS,
    LATTICE_SATURATION_CLAMP,
    LATTICE_VALUE_BITS,
    LATTICE_VALUE_CLAMP,
    LATTICE_WARP_AMPLITUDE,
    LATTICE_WARP_FREQUENCY,
    LATTICE_WAVE_COUNT,
    LATTICE_WAVE_FREQUENCIES,
    NIBBLE_LEVELS,
)
from forenzo.gui.identicon.paint import convert_hsv_color
from forenzo.gui.identicon.style import IdenticonStyle

type _Point = tuple[float, float]
type _Triangle = tuple[_Point, _Point, _Point]

_ROW_HEIGHT: Final = 1 / LATTICE_ROWS
_COLUMN_WIDTH: Final = _ROW_HEIGHT * 2 / math.sqrt(3)
_COLUMN_COUNT: Final = int(1 / _COLUMN_WIDTH) + 3


@dataclass(frozen=True, slots=True)
class _FlowWave:
    direction: _Point
    frequency: float
    phase: float
    weight: float


@dataclass(frozen=True, slots=True)
class _FlowField:
    channels: tuple[tuple[_FlowWave, ...], ...]
    warp_phases: tuple[float, float]


class _HashBits:
    def __init__(self, digest: bytes) -> None:
        self._value = int.from_bytes(digest)
        self._remaining = len(digest) * 8

    def take_bits(self, count: int) -> int:
        self._remaining -= count
        return (self._value >> self._remaining) & ((1 << count) - 1)

    def take_level(self, count: int, bounds: tuple[float, float]) -> float:
        return bounds[0] + self.take_bits(count) / ((1 << count) - 1) * (bounds[1] - bounds[0])

    def take_turn(self, count: int) -> float:
        return self.take_bits(count) / (1 << count) * math.tau


class LatticeIdenticonStyle(IdenticonStyle):
    @override
    def derive_identicon_base(self, seed: bytes) -> HsvColor:
        return _derive_lattice_base(_HashBits(hashlib.sha256(seed).digest()))

    @override
    def paint_identicon(self, painter: QPainter, seed: bytes) -> None:
        digest = hashlib.sha256(seed).digest()
        bits = _HashBits(digest)
        base = _derive_lattice_base(bits)
        field = _derive_flow_field(bits)
        points = _derive_lattice_points(hashlib.sha256(digest + LATTICE_JITTER_SALT).digest())
        for triangle in _build_lattice_triangles(points):
            painter.setBrush(convert_hsv_color(_sample_flow_color(base, field, triangle)))
            painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in triangle]))


def _derive_lattice_base(bits: _HashBits) -> HsvColor:
    return HsvColor(
        hue=bits.take_bits(LATTICE_HUE_BITS) / (1 << LATTICE_HUE_BITS),
        saturation=bits.take_level(LATTICE_SATURATION_BITS, LATTICE_BASE_SATURATION),
        value=bits.take_level(LATTICE_VALUE_BITS, LATTICE_BASE_VALUE),
    )


def _derive_flow_field(bits: _HashBits) -> _FlowField:
    raw_waves = [
        (bits.take_turn(LATTICE_ANGLE_BITS), LATTICE_WAVE_FREQUENCIES[bits.take_bits(LATTICE_FREQUENCY_BITS)], bits.take_turn(LATTICE_PHASE_BITS))
        for _ in range(LATTICE_WAVE_COUNT)
    ]
    mean_weight = sum(1 / frequency for _, frequency, _ in raw_waves) / len(raw_waves)
    waves = [_FlowWave((math.cos(angle), math.sin(angle)), frequency, phase, 1 / frequency / mean_weight) for angle, frequency, phase in raw_waves]
    warp_phases = (bits.take_turn(LATTICE_PHASE_BITS), bits.take_turn(LATTICE_PHASE_BITS))
    return _FlowField(tuple(tuple(waves[channel::HSV_CHANNELS]) for channel in range(HSV_CHANNELS)), warp_phases)


def _derive_lattice_points(jitter: bytes) -> dict[tuple[int, int], _Point]:
    points: dict[tuple[int, int], _Point] = {}
    for row in range(LATTICE_ROWS + 1):
        for column in range(-1, _COLUMN_COUNT + 1):
            x, y = (column + 0.5 * (row % 2)) * _COLUMN_WIDTH, row * _ROW_HEIGHT
            if 0 < row < LATTICE_ROWS:
                high, low = divmod(jitter[(row * LATTICE_JITTER_ROW_STRIDE + column * LATTICE_JITTER_COLUMN_STRIDE) % len(jitter)], NIBBLE_LEVELS)
                x += (low / (NIBBLE_LEVELS - 1) - 0.5) * _COLUMN_WIDTH * LATTICE_JITTER_SCALE
                y += (high / (NIBBLE_LEVELS - 1) - 0.5) * _ROW_HEIGHT * LATTICE_JITTER_SCALE
            points[row, column] = (x, y)
    return points


def _build_lattice_triangles(points: dict[tuple[int, int], _Point]) -> list[_Triangle]:
    triangles: list[_Triangle] = []
    for row in range(LATTICE_ROWS):
        for column in range(-1, _COLUMN_COUNT):
            top_left, top_right = points[row, column], points[row, column + 1]
            bottom_left, bottom_right = points[row + 1, column], points[row + 1, column + 1]
            if row % 2 == 0:
                triangles += [(top_left, top_right, bottom_left), (top_right, bottom_right, bottom_left)]
            else:
                triangles += [(top_left, bottom_right, bottom_left), (top_left, top_right, bottom_right)]
    return triangles


def _sample_flow_color(base: HsvColor, field: _FlowField, triangle: _Triangle) -> HsvColor:
    x, y = sum(point[0] for point in triangle) / 3, sum(point[1] for point in triangle) / 3
    warped_x = x + LATTICE_WARP_AMPLITUDE * math.sin(math.tau * LATTICE_WARP_FREQUENCY * y + field.warp_phases[0])
    warped_y = y + LATTICE_WARP_AMPLITUDE * math.sin(math.tau * LATTICE_WARP_FREQUENCY * x + field.warp_phases[1])
    hue_offset, saturation_offset, value_offset = (
        amplitude
        * sum(
            wave.weight * math.sin(math.tau * wave.frequency * (wave.direction[0] * warped_x + wave.direction[1] * warped_y) + wave.phase)
            for wave in waves
        )
        for amplitude, waves in zip(LATTICE_FLOW_AMPLITUDES, field.channels, strict=True)
    )
    return HsvColor(
        hue=(base.hue + hue_offset) % 1.0,
        saturation=min(LATTICE_SATURATION_CLAMP[1], max(LATTICE_SATURATION_CLAMP[0], base.saturation + saturation_offset)),
        value=min(LATTICE_VALUE_CLAMP[1], max(LATTICE_VALUE_CLAMP[0], base.value + value_offset)),
    )


LATTICE_IDENTICON_STYLE: Final = LatticeIdenticonStyle()
