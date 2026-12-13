import argparse
import logging
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Final

_PROJECT_ROOT: Final = Path(__file__).resolve().parent.parent
_LINUX_VENV: Final = "$HOME/.venvs/forenzo"
_QT_PACKAGES: Final = (
    "fonts-noto-cjk",
    "fonts-noto-color-emoji",
    "libdbus-1-3",
    "libegl1",
    "libfontconfig1",
    "libgl1",
    "libwayland-cursor0",
    "libwayland-egl1",
    "libxcb-cursor0",
    "libxcb-icccm4",
    "libxcb-image0",
    "libxcb-keysyms1",
    "libxcb-randr0",
    "libxcb-render-util0",
    "libxcb-shape0",
    "libxcb-xinerama0",
    "libxcb-xkb1",
    "libxkbcommon-x11-0",
    "libxkbcommon0",
)
_LINUX_SCRIPT: Final = f"""set -eu
project=$(wslpath -a "$1")
export PATH="$HOME/.local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
missing=""
for package in {" ".join(_QT_PACKAGES)}; do
    dpkg -s "$package" >/dev/null 2>&1 || missing="$missing $package"
done
if [ -n "$missing" ]; then
    echo "missing Qt libraries; run inside WSL: sudo apt install$missing"
    exit 2
fi
if [ "$2" = xcb ]; then
    export QT_QPA_PLATFORM=xcb
fi
export UV_PROJECT_ENVIRONMENT="{_LINUX_VENV}"
uv sync --project "$project"
exec uv run --project "$project" python -m forenzo.gui.host
"""

_log = logging.getLogger(__name__)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the forenzo host under the default WSL distro.")
    parser.add_argument("--xcb", action="store_true", help="force the X11 (xcb) Qt platform instead of Wayland")
    xcb: bool = parser.parse_args().xcb
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    wsl = shutil.which("wsl.exe")
    if wsl is None or subprocess.run([wsl, "--status"], capture_output=True, check=False).returncode != 0:  # noqa: S603
        _log.error("WSL not found; install it from an admin terminal with: wsl --install (reboot required)")
        return 1
    platform = "xcb" if xcb else "wayland"
    return subprocess.run([wsl, "-e", "sh", "-c", _LINUX_SCRIPT, "sh", str(_PROJECT_ROOT), platform], check=False).returncode  # noqa: S603


if __name__ == "__main__":
    sys.exit(main())
