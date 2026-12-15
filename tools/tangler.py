import argparse
import random
import string
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Final, override

from PySide6.QtCore import QEvent, QObject, QRectF, Qt
from PySide6.QtGui import QColor, QKeyEvent, QPainter, QPaintEvent
from PySide6.QtWidgets import QApplication, QDoubleSpinBox, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout, QWidget

from forenzo.gui.identicon.constants import TANGLE_SHADE, TANGLE_STROKE
from forenzo.gui.identicon.tangle import measure_triple_symmetry, paint_tangle_curve, read_tangle_fields


@dataclass(frozen=True, slots=True)
class _TangleSettings:
    stroke: float
    shade: float


_TITLE: Final = "tangler"
_DEFAULT_SETTINGS: Final = _TangleSettings(stroke=TANGLE_STROKE, shade=TANGLE_SHADE)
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


def _paint_tangle(painter: QPainter, seed: str, rect: QRectF, settings: _TangleSettings) -> None:
    painter.save()
    painter.translate(rect.topLeft())
    painter.scale(rect.width(), rect.width())
    paint_tangle_curve(painter, seed.encode(), settings.stroke, settings.shade)
    painter.restore()


def _describe_tangle_seed(seed: str) -> str:
    fields = read_tangle_fields(seed.encode())
    symmetry = measure_triple_symmetry(fields.triple)
    return f"k {fields.triple}  m{symmetry}  hues {fields.hue_steps}  w {fields.weight_steps}  Φ{fields.phase_step}"


class _TangleCanvas(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.seeds: list[str] = []
        self.settings = _DEFAULT_SETTINGS
        self.setMinimumSize(_CANVAS_WIDTH, _CANVAS_HEIGHT)

    @override
    def paintEvent(self, event: QPaintEvent) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(_DARK))
        if self.seeds:
            self._paint_large_tangle(painter, self.seeds[0])
            self._paint_tangle_gallery(painter, self.seeds[1:])
            self._paint_small_tangles(painter, self.seeds[0])
        painter.end()

    def _paint_large_tangle(self, painter: QPainter, seed: str) -> None:
        _paint_tangle(painter, seed, _LARGE_RECT, self.settings)
        painter.setPen(QColor(_TEXT))
        painter.drawText(
            QRectF(_LARGE_RECT.left(), _LARGE_RECT.bottom() + 5, _CANVAS_WIDTH, _TEXT_HEIGHT), Qt.AlignmentFlag.AlignLeft, _describe_tangle_seed(seed)
        )

    def _paint_tangle_gallery(self, painter: QPainter, seeds: list[str]) -> None:
        size = _GALLERY_CELL - 2 * _GALLERY_PADDING
        for index, seed in enumerate(seeds):
            row, column = divmod(index, _GALLERY_COLUMNS)
            left = _GALLERY_LEFT + column * _GALLERY_CELL
            top = _LARGE_RECT.top() + row * _GALLERY_ROW
            _paint_tangle(painter, seed, QRectF(left + _GALLERY_PADDING, top + _GALLERY_PADDING, size, size), self.settings)
            painter.setPen(QColor(_TEXT))
            painter.drawText(QRectF(left, top + _GALLERY_CELL, _GALLERY_CELL, _TEXT_HEIGHT), Qt.AlignmentFlag.AlignCenter, seed)

    def _paint_small_tangles(self, painter: QPainter, seed: str) -> None:
        left = _LARGE_RECT.left()
        height = max(_SMALL_SIZES) + 2 * _SMALL_GAP
        width = sum(size + _SMALL_GAP for size in _SMALL_SIZES) + _SMALL_GAP
        for background in (_DARK, _LIGHT):
            painter.fillRect(QRectF(left, _SMALL_TOP, width, height), QColor(background))
            x = left + _SMALL_GAP
            for size in _SMALL_SIZES:
                _paint_tangle(painter, seed, QRectF(x, _SMALL_TOP + (height - size) / 2, size, size), self.settings)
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
        seed = self._seed.text()
        self._canvas.settings = _TangleSettings(self._stroke.value() / 100, self._shade.value())
        self._canvas.seeds = [seed, *(f"{seed}-{index}" for index in range(1, _GALLERY_COUNT + 1))]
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
