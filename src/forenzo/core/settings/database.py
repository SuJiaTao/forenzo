import json
import logging
import sqlite3
from collections.abc import Generator, Iterable, Mapping
from contextlib import contextmanager
from pathlib import Path

from forenzo.core.settings.constants import (
    DELETE_SETTING_SQL,
    MIGRATIONS,
    REPLACE_SETTING_SQL,
    SELECT_SETTINGS_SQL,
    SETTINGS_DATABASE_LABEL,
    SETTINGS_FILE_NAME,
)
from forenzo.core.shared.paths import resolve_data_dir
from forenzo.core.shared.sqlite import migrate_sqlite_schema

_log = logging.getLogger(__name__)


class SettingsDatabase:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def load_setting_values(self) -> dict[str, object]:
        values: dict[str, object] = {}
        for key, raw_value in self._connection.execute(SELECT_SETTINGS_SQL).fetchall():
            try:
                values[key] = json.loads(raw_value)
            except json.JSONDecodeError:
                _log.warning("ignoring unreadable setting %s", key)
        return values

    def write_setting_values(self, changed: Mapping[str, object], reset: Iterable[str]) -> None:
        with self._connection:
            self._connection.executemany(REPLACE_SETTING_SQL, [(key, json.dumps(value)) for key, value in changed.items()])
            self._connection.executemany(DELETE_SETTING_SQL, [(key,) for key in reset])


def resolve_settings_database_path() -> Path:
    return resolve_data_dir() / SETTINGS_FILE_NAME


@contextmanager
def open_settings_database(path: Path) -> Generator[SettingsDatabase]:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        migrate_sqlite_schema(connection, MIGRATIONS, SETTINGS_DATABASE_LABEL)
        yield SettingsDatabase(connection)
    finally:
        connection.close()
