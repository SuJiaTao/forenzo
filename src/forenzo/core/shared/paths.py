import os
import sys
from pathlib import Path

from forenzo.core.shared.constants import APP_DIR_NAME, DATA_DIR_ENV


def resolve_data_dir() -> Path:
    if override := os.environ.get(DATA_DIR_ENV):
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / APP_DIR_NAME
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP_DIR_NAME
