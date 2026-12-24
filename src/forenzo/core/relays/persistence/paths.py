from pathlib import Path

from forenzo.core.relays.persistence.constants import DATABASE_FILE_NAME
from forenzo.core.shared.paths import resolve_data_dir


def resolve_relay_database_path() -> Path:
    return resolve_data_dir() / DATABASE_FILE_NAME
