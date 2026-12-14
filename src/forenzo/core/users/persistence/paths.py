from pathlib import Path

from forenzo.core.shared.paths import resolve_data_dir
from forenzo.core.users.persistence.constants import USER_DATABASE_FILE_NAME


def resolve_user_database_path() -> Path:
    return resolve_data_dir() / USER_DATABASE_FILE_NAME
