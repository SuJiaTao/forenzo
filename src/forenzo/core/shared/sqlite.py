import sqlite3
from collections.abc import Mapping


def migrate_sqlite_schema(connection: sqlite3.Connection, migrations: Mapping[int, str], label: str) -> None:
    version: int = connection.execute("PRAGMA user_version").fetchone()[0]
    if version > max(migrations):
        raise RuntimeError(f"{label} database version {version} is newer than supported ({max(migrations)})")
    for number in sorted(number for number in migrations if number > version):
        connection.executescript(f"BEGIN; {migrations[number]} PRAGMA user_version = {number}; COMMIT;")
