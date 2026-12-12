import os
import sys
from pathlib import Path

from forenzo.core.directory.store.constants import APP_DIR_NAME, DATA_DIR_ENV, DATABASE_FILE_NAME


def resolve_data_dir() -> Path:
    if override := os.environ.get(DATA_DIR_ENV):
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / APP_DIR_NAME
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / APP_DIR_NAME


def resolve_directory_database_path() -> Path:
    return resolve_data_dir() / DATABASE_FILE_NAME
