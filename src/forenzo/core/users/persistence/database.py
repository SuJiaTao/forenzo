import json
import sqlite3
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

from forenzo.core.relays.model import ListKind, RelayUrl
from forenzo.core.shared.keys import parse_pubkey_hex
from forenzo.core.shared.sqlite import migrate_sqlite_schema
from forenzo.core.users.model import UserRecord
from forenzo.core.users.persistence.constants import (
    DELETE_USERS_SQL,
    EVICT_USERS_SQL,
    MAX_STORED_USERS,
    MIGRATIONS,
    REPLACE_USER_SQL,
    SELECT_USERS_SQL,
    USER_DATABASE_LABEL,
)


class UserDatabase:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def save_user_records(self, records: Iterable[UserRecord]) -> None:
        with self._connection:
            self._connection.executemany(REPLACE_USER_SQL, map(_build_user_row, records))
            self._connection.execute(EVICT_USERS_SQL, (MAX_STORED_USERS,))

    def load_user_records(self) -> list[UserRecord]:
        rows = self._connection.execute(SELECT_USERS_SQL, (MAX_STORED_USERS,)).fetchall()
        return [record for row in rows if (record := _build_user_record(row)) is not None]

    def delete_user_records(self) -> None:
        with self._connection:
            self._connection.execute(DELETE_USERS_SQL)


@contextmanager
def open_user_database(path: Path) -> Generator[UserDatabase]:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        migrate_sqlite_schema(connection, MIGRATIONS, USER_DATABASE_LABEL)
        yield UserDatabase(connection)
    finally:
        connection.close()


def _build_user_row(record: UserRecord) -> tuple[object, ...]:
    return (
        record.pubkey,
        record.profile_json,
        record.profile_created_at,
        record.relay_list_jsons.get(ListKind.RELAY_LIST),
        record.relay_list_jsons.get(ListKind.DM_RELAY_LIST),
        json.dumps(record.relay_urls),
        record.first_seen,
        record.last_seen,
        record.sighting_count,
    )


def _build_user_record(row: sqlite3.Row) -> UserRecord | None:
    if (pubkey := parse_pubkey_hex(row["pubkey"])) is None:
        return None
    relay_lists: dict[int, str] = {
        kind: raw_json
        for kind, raw_json in ((ListKind.RELAY_LIST, row["relay_list_json"]), (ListKind.DM_RELAY_LIST, row["dm_relay_list_json"]))
        if raw_json is not None
    }
    relay_urls = [RelayUrl(url) for url in json.loads(row["relay_urls"])]
    return UserRecord(
        pubkey, row["profile_json"], row["profile_created_at"], relay_urls, row["first_seen"], row["last_seen"], row["sighting_count"], relay_lists
    )
