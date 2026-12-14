from typing import Final

DATA_DIR_ENV: Final = "FORENZO_DATA_DIR"
APP_DIR_NAME: Final = "forenzo"
DATABASE_FILE_NAME: Final = "directory.sqlite3"
SELF_SOURCE: Final = "self"

MIGRATIONS: Final = {
    1: """
    CREATE TABLE relays (
        url TEXT PRIMARY KEY,
        first_seen_at INTEGER NOT NULL,
        depth INTEGER NOT NULL,
        parent TEXT,
        via INTEGER
    );
    CREATE TABLE relay_checks (
        url TEXT NOT NULL REFERENCES relays (url),
        source TEXT NOT NULL,
        checked_at INTEGER NOT NULL,
        status TEXT NOT NULL,
        event_count INTEGER NOT NULL,
        attempts INTEGER NOT NULL,
        reason TEXT,
        auth_challenged INTEGER NOT NULL,
        PRIMARY KEY (url, source)
    );
    CREATE TABLE relay_info (
        url TEXT PRIMARY KEY REFERENCES relays (url),
        name TEXT,
        software TEXT,
        supported_nips TEXT NOT NULL,
        auth_required INTEGER NOT NULL,
        payment_required INTEGER NOT NULL,
        restricted_writes INTEGER NOT NULL,
        min_pow_difficulty INTEGER NOT NULL,
        raw_json TEXT NOT NULL
    );
    """,
    2: "ALTER TABLE relays ADD COLUMN explored_at INTEGER;",
}

UPSERT_RELAY_SQL: Final = """
    INSERT INTO relays VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT (url) DO UPDATE SET depth = excluded.depth, parent = excluded.parent, via = excluded.via, explored_at = excluded.explored_at
"""
REPLACE_CHECK_SQL: Final = "INSERT OR REPLACE INTO relay_checks VALUES (?, ?, ?, ?, ?, ?, ?, ?)"
REPLACE_INFO_SQL: Final = "INSERT OR REPLACE INTO relay_info VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
SELECT_RECORDS_SQL: Final = """
    SELECT r.url, r.first_seen_at, r.depth, r.parent, r.via, r.explored_at,
           c.checked_at, c.status, c.event_count, c.attempts, c.reason, c.auth_challenged,
           i.name, i.software, i.supported_nips, i.auth_required, i.payment_required,
           i.restricted_writes, i.min_pow_difficulty, i.raw_json
    FROM relays r
    LEFT JOIN relay_checks c ON c.url = r.url AND c.source = ?
    LEFT JOIN relay_info i ON i.url = r.url
"""
DELETE_RECORDS_SQL: Final = ("DELETE FROM relay_info", "DELETE FROM relay_checks", "DELETE FROM relays")
DELETE_URL_SQL: Final = ("DELETE FROM relay_info WHERE url = ?", "DELETE FROM relay_checks WHERE url = ?", "DELETE FROM relays WHERE url = ?")
