import argparse
import json
import logging
import math
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, replace
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Final

type Rgb = tuple[float, float, float]
type Matrix = tuple[Rgb, Rgb, Rgb]


class _Tint(Enum):
    NEUTRAL = auto()
    ACCENT = auto()


@dataclass(frozen=True, slots=True)
class _Oklch:
    lightness: float
    chroma: float
    hue: float


@dataclass(frozen=True, slots=True)
class _Tuning:
    dark_lift: float
    neutral_chroma: float
    base_offset: float


type _Role = tuple[str, float, float, _Tint | tuple[float, float]]

_HEX_PATTERN: Final = re.compile(r"#?[0-9a-fA-F]{6}")
_DEFAULT_NEUTRAL_CHROMA: Final = 0.015
_DEFAULT_DARK_LIFT: Final = 0.06
_DEFAULT_BASE_OFFSET: Final = -0.03
_BASE_ROLE: Final = "base"
_SURFACE_ROLES: Final = frozenset(
    {"window", "control", "control_hover", "control_pressed", "card_border", "identicon_background", "media_disc", "relay_pending"}
)
_ACCENT_CHROMA_MAX: Final = 0.12
_GAMUT_STEPS: Final = 24
_GAMUT_EPSILON: Final = 1e-6
_SWATCH_WIDTH: Final = 6
_PREVIEW_MODULE: Final = "tools.theme_preview"
_PREVIEW_STAMP_FORMAT: Final = "%Y%m%d-%H%M%S"
_TEXT_ROLE: Final = "text"
_ROLES: Final[tuple[_Role, ...]] = (
    ("window", 0.20, 0.98, _Tint.NEUTRAL),
    ("control", 0.27, 0.92, _Tint.NEUTRAL),
    ("control_hover", 0.31, 0.88, _Tint.NEUTRAL),
    ("control_pressed", 0.35, 0.84, _Tint.NEUTRAL),
    ("outline", 0.58, 0.62, _Tint.NEUTRAL),
    ("outline_hover", 0.85, 0.25, _Tint.NEUTRAL),
    ("progress", 0.62, 0.80, _Tint.ACCENT),
    ("card_border", 0.36, 0.84, _Tint.NEUTRAL),
    ("identicon_background", 0.24, 0.95, _Tint.NEUTRAL),
    ("media_disc", 0.30, 1.00, _Tint.NEUTRAL),
    ("text_dark", 0.18, 0.18, _Tint.NEUTRAL),
    ("text_light", 0.96, 0.99, _Tint.NEUTRAL),
    ("log_error", 0.70, 0.52, (0.13, 25.0)),
    ("log_warning", 0.78, 0.60, (0.13, 70.0)),
    ("relay_pending", 0.45, 0.84, _Tint.NEUTRAL),
    ("relay_processing", 0.66, 0.82, _Tint.ACCENT),
    ("relay_unusable", 0.45, 0.45, (0.10, 28.0)),
)
_RELAY_SWEEP: Final = {True: "#33ffffff", False: "#b3ffffff"}
_CONTRAST_CHECKS: Final = (
    (_TEXT_ROLE, "window", 4.5),
    (_TEXT_ROLE, "control", 4.5),
    ("outline", "window", 3.0),
    ("progress", "window", 3.0),
    ("log_error", "window", 4.5),
    ("log_warning", "window", 4.5),
)
_LUMINANCE_WEIGHTS: Final = (0.2126, 0.7152, 0.0722)
_LINEAR_TO_LMS: Final[Matrix] = (
    (0.4122214708, 0.5363325363, 0.0514459929),
    (0.2119034982, 0.6806995451, 0.1073969566),
    (0.0883024619, 0.2817188376, 0.6299787005),
)
_LMS_TO_LAB: Final[Matrix] = (
    (0.2104542553, 0.7936177850, -0.0040720468),
    (1.9779984951, -2.4285922050, 0.4505937099),
    (0.0259040371, 0.7827717662, -0.8086757660),
)
_LAB_TO_LMS: Final[Matrix] = (
    (1.0, 0.3963377774, 0.2158037573),
    (1.0, -0.1055613458, -0.0638541728),
    (1.0, -0.0894841775, -1.2914855480),
)
_LMS_TO_LINEAR: Final[Matrix] = (
    (4.0767416621, -3.3077115913, 0.2309699292),
    (-1.2684380046, 2.6097574011, -0.3413193965),
    (-0.0041960863, -0.7034186147, 1.7076147010),
)

_log = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(description="Preview dark and light palettes tinted by an accent colour.")
    parser.add_argument("accents", type=_parse_accent_hex, nargs="+", help="accent colours as #RRGGBB")
    parser.add_argument("--and-preview", type=Path, metavar="DIR", help="render a preview PNG per accent into DIR")
    parser.add_argument("--dark-lift", type=float, default=_DEFAULT_DARK_LIFT, help="lightness added to dark-mode surfaces")
    parser.add_argument("--neutral-chroma", type=float, default=_DEFAULT_NEUTRAL_CHROMA, help="chroma of the accent-tinted neutrals")
    parser.add_argument("--base-offset", type=float, default=_DEFAULT_BASE_OFFSET, help="dark-mode input base lightness relative to the window")
    arguments = parser.parse_args()
    tuning = _Tuning(arguments.dark_lift, arguments.neutral_chroma, arguments.base_offset)
    accents: list[Rgb] = arguments.accents
    preview_dir: Path | None = arguments.and_preview
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    stamp = datetime.now().strftime(_PREVIEW_STAMP_FORMAT)  # noqa: DTZ005
    failed = False
    for accent in accents:
        base = _convert_srgb_to_oklch(accent)
        _log.info("%s accent %s  L=%.2f C=%.3f H=%.0f", _format_swatch(accent), _format_hex(accent), base.lightness, base.chroma, base.hue)
        palettes = {dark: _build_palette(base, tuning, dark=dark) for dark in (True, False)}
        for dark, palette in palettes.items():
            _show_palette(palette, dark=dark)
        if preview_dir is not None:
            output = preview_dir / f"preview_{_format_hex(accent).removeprefix('#')}_{stamp}.png"
            failed |= not _render_palette_preview(palettes, output)
    return 1 if failed else 0


def _render_palette_preview(palettes: dict[bool, dict[str, tuple[_Oklch, Rgb]]], output: Path) -> bool:
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        images: list[str] = []
        for dark, palette in palettes.items():
            image = str(Path(temporary) / f"{'dark' if dark else 'light'}.png")
            theme = {name: _format_hex(rgb) for name, (_, rgb) in palette.items()} | {"relay_sweep": _RELAY_SWEEP[dark]}
            if not _run_preview_command(("render", json.dumps(theme), image)):
                return False
            images.append(image)
        if not _run_preview_command(("stitch", str(output), *images)):
            return False
    _log.info("preview: %s", output)
    return True


def _run_preview_command(arguments: tuple[str, ...]) -> bool:
    result = subprocess.run([sys.executable, "-m", _PREVIEW_MODULE, *arguments], check=False)  # noqa: S603
    if result.returncode != 0:
        _log.error("preview failed: %s", arguments[0])
    return result.returncode == 0


def _parse_accent_hex(text: str) -> Rgb:
    if _HEX_PATTERN.fullmatch(text) is None:
        raise argparse.ArgumentTypeError(f"not a #RRGGBB colour: {text}")
    digits = text.removeprefix("#")
    return (int(digits[0:2], 16) / 255, int(digits[2:4], 16) / 255, int(digits[4:6], 16) / 255)


def _build_palette(accent: _Oklch, tuning: _Tuning, *, dark: bool) -> dict[str, tuple[_Oklch, Rgb]]:
    palette: dict[str, tuple[_Oklch, Rgb]] = {}
    for name, dark_lightness, light_lightness, tint in _ROLES:
        chroma, hue = _pick_role_chroma_hue(tint, accent, tuning.neutral_chroma)
        lift = tuning.dark_lift if dark and name in _SURFACE_ROLES else 0.0
        color = _Oklch((dark_lightness if dark else light_lightness) + lift, chroma, hue)
        palette[name] = (color, _clamp_oklch_to_srgb(color))
    if dark:
        window = palette["window"][0]
        base = replace(window, lightness=window.lightness + tuning.base_offset)
        palette[_BASE_ROLE] = (base, _clamp_oklch_to_srgb(base))
    return palette


def _pick_role_chroma_hue(tint: _Tint | tuple[float, float], accent: _Oklch, neutral_chroma: float) -> tuple[float, float]:
    if tint is _Tint.NEUTRAL:
        return neutral_chroma, accent.hue
    if tint is _Tint.ACCENT:
        return min(accent.chroma, _ACCENT_CHROMA_MAX), accent.hue
    return tint


def _show_palette(palette: dict[str, tuple[_Oklch, Rgb]], *, dark: bool) -> None:
    _log.info("\n%s", "dark" if dark else "light")
    for name, (color, rgb) in palette.items():
        _log.info("%s %-22s %s  L=%.2f C=%.3f H=%.0f", _format_swatch(rgb), name, _format_hex(rgb), color.lightness, color.chroma, color.hue)
    text = "text_light" if dark else "text_dark"
    for foreground, background, minimum in _CONTRAST_CHECKS:
        role = text if foreground == _TEXT_ROLE else foreground
        ratio = _measure_contrast(palette[role][1], palette[background][1])
        _log.info("%-12s on %-8s %5.2f:1  %s", role, background, ratio, "ok" if ratio >= minimum else f"below {minimum}:1")
    _log.info("Theme(")
    for name, (_, rgb) in palette.items():
        if name != _BASE_ROLE:
            _log.info('    %s="%s",', name, _format_hex(rgb))
    _log.info('    relay_sweep="%s",', _RELAY_SWEEP[dark])
    _log.info(")")


def _convert_srgb_to_oklch(rgb: Rgb) -> _Oklch:
    linear = (_linearize_channel(rgb[0]), _linearize_channel(rgb[1]), _linearize_channel(rgb[2]))
    lms = _multiply_matrix(_LINEAR_TO_LMS, linear)
    lightness, a, b = _multiply_matrix(_LMS_TO_LAB, (math.cbrt(lms[0]), math.cbrt(lms[1]), math.cbrt(lms[2])))
    return _Oklch(lightness, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360)


def _convert_oklch_to_linear(color: _Oklch) -> Rgb:
    hue = math.radians(color.hue)
    lms = _multiply_matrix(_LAB_TO_LMS, (color.lightness, color.chroma * math.cos(hue), color.chroma * math.sin(hue)))
    return _multiply_matrix(_LMS_TO_LINEAR, (lms[0] ** 3, lms[1] ** 3, lms[2] ** 3))


def _clamp_oklch_to_srgb(color: _Oklch) -> Rgb:
    if not _is_in_srgb_gamut(linear := _convert_oklch_to_linear(color)):
        low, high = 0.0, color.chroma
        for _ in range(_GAMUT_STEPS):
            middle = (low + high) / 2
            low, high = (middle, high) if _is_in_srgb_gamut(_convert_oklch_to_linear(replace(color, chroma=middle))) else (low, middle)
        linear = _convert_oklch_to_linear(replace(color, chroma=low))
    return (_encode_channel(linear[0]), _encode_channel(linear[1]), _encode_channel(linear[2]))


def _is_in_srgb_gamut(linear: Rgb) -> bool:
    return all(-_GAMUT_EPSILON <= channel <= 1 + _GAMUT_EPSILON for channel in linear)


def _multiply_matrix(matrix: Matrix, vector: Rgb) -> Rgb:
    x, y, z = (sum(weight * value for weight, value in zip(row, vector, strict=True)) for row in matrix)
    return x, y, z


def _linearize_channel(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def _encode_channel(channel: float) -> float:
    channel = min(max(channel, 0.0), 1.0)
    return channel * 12.92 if channel <= 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055


def _measure_contrast(first: Rgb, second: Rgb) -> float:
    luminances = sorted(
        sum(weight * _linearize_channel(channel) for weight, channel in zip(_LUMINANCE_WEIGHTS, rgb, strict=True)) for rgb in (first, second)
    )
    return (luminances[1] + 0.05) / (luminances[0] + 0.05)


def _format_hex(rgb: Rgb) -> str:
    return "#" + "".join(f"{round(channel * 255):02x}" for channel in rgb)


def _format_swatch(rgb: Rgb) -> str:
    red, green, blue = (round(channel * 255) for channel in rgb)
    return f"\x1b[48;2;{red};{green};{blue}m{' ' * _SWATCH_WIDTH}\x1b[0m"


if __name__ == "__main__":
    sys.exit(main())
