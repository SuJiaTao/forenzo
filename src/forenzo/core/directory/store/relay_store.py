import json
import sqlite3
from collections.abc import Generator, Iterable
from contextlib import contextmanager
from pathlib import Path

from forenzo.core.directory.model import FetchStatus, ListKind, RelayCheck, RelayInfo, RelayRecord, RelayUrl
from forenzo.core.directory.store.constants import (
    DELETE_RECORDS_SQL,
    DELETE_URL_SQL,
    INSERT_RELAY_SQL,
    MIGRATIONS,
    REPLACE_CHECK_SQL,
    REPLACE_INFO_SQL,
    SELECT_RECORDS_SQL,
    SELF_SOURCE,
)


class RelayStore:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def save_relay_records(self, records: Iterable[RelayRecord]) -> None:
        with self._connection:
            for record in records:
                self._connection.execute(INSERT_RELAY_SQL, (record.url, record.first_seen_at, record.depth, record.parent, record.via))
                if (check := record.check) is not None:
                    self._connection.execute(
                        REPLACE_CHECK_SQL,
                        (
                            record.url,
                            SELF_SOURCE,
                            check.checked_at,
                            check.status.name,
                            check.event_count,
                            check.attempts,
                            check.reason,
                            check.auth_challenged,
                        ),
                    )
                if (info := record.info) is not None:
                    self._connection.execute(
                        REPLACE_INFO_SQL,
                        (
                            record.url,
                            info.name,
                            info.software,
                            json.dumps(info.supported_nips),
                            info.auth_required,
                            info.payment_required,
                            info.restricted_writes,
                            info.min_pow_difficulty,
                            info.raw_json,
                        ),
                    )

    def load_relay_records(self) -> dict[RelayUrl, RelayRecord]:
        rows = self._connection.execute(SELECT_RECORDS_SQL, (SELF_SOURCE,)).fetchall()
        return {record.url: record for record in map(_build_relay_record, rows)}

    def delete_relay_records(self) -> None:
        with self._connection:
            for statement in DELETE_RECORDS_SQL:
                self._connection.execute(statement)

    def delete_relay_urls(self, urls: Iterable[RelayUrl]) -> None:
        rows = [(url,) for url in urls]
        with self._connection:
            for statement in DELETE_URL_SQL:
                self._connection.executemany(statement, rows)


@contextmanager
def open_relay_store(path: Path) -> Generator[RelayStore]:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    try:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA foreign_keys = ON")
        _migrate_relay_store(connection)
        yield RelayStore(connection)
    finally:
        connection.close()


def _migrate_relay_store(connection: sqlite3.Connection) -> None:
    version: int = connection.execute("PRAGMA user_version").fetchone()[0]
    if version > max(MIGRATIONS):
        raise RuntimeError(f"directory database version {version} is newer than supported ({max(MIGRATIONS)})")
    for number in sorted(number for number in MIGRATIONS if number > version):
        connection.executescript(f"BEGIN; {MIGRATIONS[number]} PRAGMA user_version = {number}; COMMIT;")


def _build_relay_record(row: sqlite3.Row) -> RelayRecord:
    check = None
    if row["checked_at"] is not None:
        check = RelayCheck(
            row["checked_at"], FetchStatus[row["status"]], row["event_count"], row["attempts"], row["reason"], bool(row["auth_challenged"])
        )
    info = None
    if row["raw_json"] is not None:
        info = RelayInfo(
            row["name"],
            row["software"],
            tuple(json.loads(row["supported_nips"])),
            bool(row["auth_required"]),
            bool(row["payment_required"]),
            bool(row["restricted_writes"]),
            row["min_pow_difficulty"],
            row["raw_json"],
        )
    via = None if row["via"] is None else ListKind(row["via"])
    return RelayRecord(row["url"], row["first_seen_at"], row["depth"], row["parent"], via, check, info)
